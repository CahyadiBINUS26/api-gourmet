from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction, IntegrityError
from django.db.models import Q, F
from django.conf import settings
from datetime import datetime, timezone as timezone_dt, timedelta
import uuid
import os
from decimal import Decimal

from .models import Cart, CartItem, Order, Shipment
from .helper import check_order_status, get_updated_error_status
from .serializers import AdminOrderListSerializer, CartSerializer, CartItemSerializer, OrderDetailSerializer, OrderListSerializer, OrderSerializer, ShipmentSerializer, OrderPaymentInitSerializer
from apps.products.models import Product, ProductVariant
from apps.essentials.utils import add_recommendation_action, update_recommendation
from apps.user.models import UserAddress

from utils.rajaongkir.rajaongkir_client import RajaOngkirClient
from utils.payments.doku_client import DokuClient
from utils.payments.constants import DOKU_PAYMENT_METHOD_MAP
import logging

logger = logging.getLogger(__name__)

def fulfill_order_if_needed(order: Order) -> None:
    """
    Idempotency check for order fulfillment.
    Stock deduction now happens at checkout, so this just verifies shipment exists.
    """
    logger.info("[FULFILL] Checking fulfillment for order %s (status=%s)", order.id, order.status)

    if order.status not in ("paid", "in_process"):
        logger.info("[FULFILL] Order %s not paid/in_process, skipping.", order.id)
        return

    # Idempotency check: shipment already exists?
    try:
        _ = order.shipment
        logger.info("[FULFILL] Order %s already has shipment (stock deducted at checkout).", order.id)
        return
    except Shipment.DoesNotExist:
        logger.warning("[FULFILL] Order %s has no shipment - stock should have been deducted at checkout.", order.id)
        return


def revert_order_stock(order: Order) -> None:
    """Revert stock when order is cancelled/failed/expired"""
    logger.info("[REVERT] Checking stock revert for order %s (status=%s)", order.id, order.status)
    
    # Only revert if shipment exists (stock was deducted)
    try:
        _ = order.shipment
    except Shipment.DoesNotExist:
        logger.info("[REVERT] No shipment found for order %s, no stock to revert", order.id)
        return
    
    with transaction.atomic():
        cart = order.cart
        if not cart:
            logger.warning("[REVERT] No cart found for order %s", order.id)
            return
        
        items = list(cart.items.select_related("product", "variant"))
        
        for item in items:
            if not item.variant_id:
                continue
            
            # Restore stock atomically
            ProductVariant.objects.filter(id=item.variant_id).update(
                stock_quantity=F("stock_quantity") + item.quantity
            )
            
            # Revert sold count
            Product.objects.filter(id=item.product_id).update(
                sold_count=F("sold_count") - item.quantity
            )
        
        logger.info("[REVERT] Stock reverted for order %s", order.id)

# --- Cart ---
class CartGetAllItemsViewSet(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """List all cart items for the current user's active cart"""
        cart, _ = Cart.objects.get_or_create(user=request.user, is_active=True)
        serializer = CartSerializer(cart, context={"request": request})
        return Response({'data': serializer.data}, status=status.HTTP_200_OK)
    
class CartDestroyViewSet(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk=None):
        """Remove a product from cart"""
        item = get_object_or_404(CartItem, id=pk, cart__user=request.user, cart__is_active=True)
        item.delete()
        return Response( {
                    'status': 'success',
                    'message': 'Address updated successfully',
                } ,status=status.HTTP_200_OK)

class CreateCartItemViewSet(APIView):
    def post(self, request):
        """Add a product to cart"""
        try:
            cart, _ = Cart.objects.get_or_create(user=request.user, is_active=True)
            product = get_object_or_404(Product, id=request.data.get("product_id"))
            variant_id = request.data.get("variant_id")
            variant = None

            if variant_id:
                variant = get_object_or_404(product.variants, id=variant_id)
            quantity = int(request.data.get("quantity", 1))

            if product.is_active == False:
                return Response({
                    'status': 'error',
                    'message': 'Produk ini tidak tersedia untuk saat ini.',
                }, status=status.HTTP_400_BAD_REQUEST)

            if variant and quantity > variant.stock_quantity:
                return Response({
                    'status': 'error',
                    'message': 'Jumlah tidak boleh melebihi stok yang tersedia untuk varian produk ini.',
                }, status=status.HTTP_400_BAD_REQUEST)
            
            item, created = CartItem.objects.get_or_create(
                cart=cart, product=product, variant=variant
            )
            item.quantity = item.quantity + quantity if not created else quantity
            # item.total_price = item.quantity * product.price
            item.save()

            # add_recommendation_action(request.user, product, "cart")
            update_recommendation(request.user, product, "cart")
            cartData = CartItemSerializer(item).data
            return Response({
                'status': 'success',
                'message': 'Item berhasil ditambahkan ke keranjang',
                'data': cartData
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to add item to cart: ' + str(e),
            }, status=status.HTTP_400_BAD_REQUEST)
    
class UpdateCartItemViewSet(APIView):
    def put(self, request, pk=None):
        """Update quantity of a cart item"""
        try:
            item = get_object_or_404(CartItem, id=pk, cart__user=request.user, cart__is_active=True)
            quantity = int(request.data.get("quantity", 1))

            # if item.variant and quantity > item.variant.stock_quantity:
            #     return Response({
            #         'status': 'error',
            #         'message': 'Requested quantity exceeds available stock for the selected variant.'
            #     }, status=status.HTTP_400_BAD_REQUEST)

            # item.total_price = quantity * item.product.price
            item.quantity = quantity
            item.save()

            cart_total = item.cart.total_amount
            cartData = CartItemSerializer(item).data
            item = item.cart
            isHaveError = get_updated_error_status(item)

            return Response({
                'status': 'success',
                'message': 'Cart item updated successfully',
                'data': {
                    'item': cartData,
                    'new_total_amount': cart_total,
                    'isHaveError': isHaveError
                }
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to update cart item: ' + str(e),
            }, status=status.HTTP_400_BAD_REQUEST)
    
class DeleteCartItemViewSet(APIView):
    def post(self, request, pk=None):
        """Remove a product from cart"""
        try:
            item = get_object_or_404(CartItem, id=pk, cart__user=request.user, cart__is_active=True)
            item.delete()

            cart = item.cart
            new_total = cart.total_amount
            isHaveError = get_updated_error_status(cart)

            return Response({
                'status': 'success',
                'message': 'Cart item deleted successfully',
                'new_total_amount': new_total,
                'isHaveError': isHaveError
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to delete cart item: ' + str(e),
            }, status=status.HTTP_400_BAD_REQUEST)
        
# --- Orders ---
class OrderListViewSet(APIView):
    """List all orders for the current user"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        orders = Order.objects.filter(user=request.user).order_by('-created_at')
        status_param = request.query_params.get("status", "all")

        if status_param == "all" or status_param == "waiting_payment":
            for order in orders.filter(status="waiting_payment"):
                try:
                    invoice_number = order.doku_invoice_number or order.order_number
                    new_status = check_order_status(invoice_number)
                    if new_status and new_status != order.status:
                        order.status = new_status
                        order.save(update_fields=["status"])
                        if new_status == "in_process":
                            logger.info("[FULFILLMENT] Order %s paid via DOKU notify; fulfilling...", order.id)
                            fulfill_order_if_needed(order)
                        if new_status in ["failed", "expired"]:
                            logger.info("[REVERT STOCK] Order %s marked %s via Check Status; reverting stock...", order.id, new_status)
                            revert_order_stock(order)
                except Exception as e:
                    logger.error(f"Error checking status for {invoice_number}: {e}")

        if status_param != "all":
            if status_param in ["failed", "expired", "cancelled"]:
                orders = orders.filter(status__in=["failed", "expired", "cancelled"])
            else:
                orders = orders.filter(status=status_param)

        serializer = OrderListSerializer(orders, many=True)
        return Response({'data': serializer.data}, status=status.HTTP_200_OK)

class OrderDetailViewSet(APIView):
    """Retrieve details of a specific order"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk=None):
        order = get_object_or_404(Order, id=pk, user=request.user)
        try:
            invoice_number = order.doku_invoice_number or order.order_number
            if order.status == "waiting_payment":
                new_status = check_order_status(invoice_number)
                if new_status and new_status != order.status:
                    order.status = new_status
                    order.save(update_fields=["status"])
                    if new_status == "in_process":
                        logger.info("[FULFILLMENT] Order %s paid via DOKU notify; fulfilling...", order.id)
                        fulfill_order_if_needed(order)
                    if new_status in ["failed", "expired"]:
                        logger.info("[REVERT STOCK] Order %s marked %s via Check Status; reverting stock...", order.id, new_status)
                        revert_order_stock(order)
        except Exception as e:
            logger.error(f"Error checking status for {invoice_number}: {e}")
        serializer = OrderDetailSerializer(order, context={"request": request})
        return Response({'data': serializer.data}, status=status.HTTP_200_OK)

class CheckoutCartViewSet(APIView):
    """Checkout the current user's active cart and create an order"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        
        # ✅ Wrap entire checkout process in atomic transaction
        with transaction.atomic():
            # ✅ Lock cart with select_for_update to prevent concurrent checkouts
            cart = Cart.objects.select_for_update().filter(
                user=user, 
                is_active=True
            ).first()
            
            if not cart or not cart.items.exists():
                return Response({
                    'status': 'error',
                    'message': 'Cart is empty',
                }, status=status.HTTP_400_BAD_REQUEST)

            # ✅ Lock cart items and load variants
            items = list(cart.items.select_for_update().select_related("product"))
            
            # ✅ Lock product variants separately
            variant_ids = [it.variant_id for it in items if it.variant_id]
            variants = (
                ProductVariant.objects.select_for_update()
                .filter(id__in=variant_ids)
                .in_bulk()
            )
            
            # ✅ Validate stock BEFORE creating order
            for item in items:
                if not item.variant_id:
                    continue
                    
                v = variants.get(item.variant_id)
                if v is None:
                    return Response({
                        'status': 'error',
                        'message': f'Varian untuk {item.product.name} tidak ditemukan.',
                    }, status=status.HTTP_400_BAD_REQUEST)
                
                if v.stock_quantity is None:
                    return Response({
                        'status': 'error',
                        'message': f'Stok untuk {item.product.name} tidak tersedia.',
                    }, status=status.HTTP_400_BAD_REQUEST)
                    
                if v.stock_quantity < item.quantity:
                    return Response({
                        'status': 'error',
                        'message': f'Stok tidak cukup untuk {item.product.name}. Tersedia: {v.stock_quantity}, Diminta: {item.quantity}',
                    }, status=status.HTTP_400_BAD_REQUEST)

            shipping_address = request.data.get("shipping_address", "")
            if not shipping_address:
                return Response({
                    'status': 'error',
                    'message': 'Shipping address is required',
                }, status=status.HTTP_400_BAD_REQUEST)

            # NEW: optional extra info like "dekat Alfamart"
            additional_shipping_address = request.data.get("additional_shipping_address", "")

            # --- 1) Parse shipping choice from frontend ---
            shipping_data = request.data.get("shipping") or {}

            # We no longer REQUIRE destination_id here; we can derive it from UserAddress
            required_keys = ["courier_code", "courier_name", "service", "cost"]
            missing = [k for k in required_keys if k not in shipping_data]
            if missing:
                return Response({
                    "status": "error",
                    "message": f"Missing shipping fields: {', '.join(missing)}",
                }, status=status.HTTP_400_BAD_REQUEST)

            raw_destination_id = shipping_data.get("destination_id")
            user_address_id = shipping_data.get("user_address_id")

            # --- 2) Resolve destination_id ---
            if raw_destination_id is not None:
                # Frontend explicitly set destination_id (e.g. from shipping cost API)
                try:
                    shipping_destination_id = int(raw_destination_id)
                except (TypeError, ValueError):
                    return Response({
                        "status": "error",
                        "message": "Invalid shipping destination_id.",
                    }, status=status.HTTP_400_BAD_REQUEST)
            else:
                # No explicit destination_id → use UserAddress
                addr = None

                # 2a. If user_address_id is provided, use that
                if user_address_id:
                    addr = UserAddress.objects.filter(id=user_address_id, user=user).first()
                    if not addr:
                        return Response({
                            "status": "error",
                            "message": "UserAddress not found for this user.",
                        }, status=status.HTTP_404_NOT_FOUND)
                else:
                    # 2b. Otherwise, use primary address
                    addr = UserAddress.objects.filter(user=user, is_primary=True).first()
                    if not addr:
                        return Response({
                            "status": "error",
                            "message": "No primary address found. Please create or select an address first.",
                        }, status=status.HTTP_400_BAD_REQUEST)

                # Prefer sub_district_id → district_id → city_id
                dest_str = addr.sub_district_id or addr.district_id or addr.city_id
                if not dest_str:
                    return Response({
                        "status": "error",
                        "message": "User address does not have a valid RajaOngkir ID (sub_district_id/district_id/city_id).",
                    }, status=status.HTTP_400_BAD_REQUEST)

                try:
                    shipping_destination_id = int(dest_str)
                except (TypeError, ValueError):
                    return Response({
                        "status": "error",
                        "message": "Invalid RajaOngkir destination ID on user address.",
                    }, status=status.HTTP_400_BAD_REQUEST)

            # --- 3) Normalize cost and other fields ---
            try:
                shipping_cost = Decimal(str(shipping_data["cost"]))
            except (TypeError, ValueError, ArithmeticError):
                return Response({
                    "status": "error",
                    "message": "Invalid shipping cost.",
                }, status=status.HTTP_400_BAD_REQUEST)

            shipping_courier_code = shipping_data["courier_code"]
            shipping_courier_name = shipping_data.get("courier_name") or ""
            shipping_service = shipping_data["service"]
            shipping_etd = shipping_data.get("etd") or ""

            # --- 4) Totals (all Decimal!) ---
            items_total = sum((item.total_price for item in items), Decimal("0"))
            grand_total = items_total + shipping_cost

            order_number = str(uuid.uuid4()).split("-")[0].upper()

            # ✅ Create order within the same transaction
            order = Order.objects.create(
                user=user,
                total_amount=grand_total,
                order_number=order_number,
                bank_account="1234567890",
                cart=cart,
                shipping_address=shipping_address,
                shipping_destination_id=shipping_destination_id,
                shipping_courier_code=shipping_courier_code,
                shipping_courier_name=shipping_courier_name,
                shipping_service=shipping_service,
                shipping_etd=shipping_etd,
                shipping_cost=shipping_cost,
                additional_shipping_address=additional_shipping_address,
            )

            client = DokuClient()

            try:
                doku_resp = client.create_checkout_payment(order)
            except Exception as e:
                logger.exception("Failed to create DOKU Checkout payment")
                return Response(
                    {"error": {"message": f"Failed to create DOKU payment: {e}"}},
                    status=status.HTTP_502_BAD_GATEWAY,
                )

            resp_root = doku_resp.get("response", {})
            order_info = resp_root.get("order", {})
            payment_info = resp_root.get("payment", {})

            payment_url = payment_info.get("url")
            payment_dl = resp_root.get('expired_datetime')
            if not payment_dl:
                now = datetime.now(timezone_dt.utc)
                dt = now + timedelta(days=1)
            else:
                dt = datetime.fromisoformat(payment_dl.replace("Z", "+00:00"))

            unix_ts = int(dt.timestamp())

            order.doku_invoice_number = order_info.get("invoice_number", order.order_number)
            order.doku_payment_url = payment_url
            order.doku_uuid = resp_root.get("uuid")
            order.status = "waiting_payment"
            order.payment_method = "doku_checkout"
            order.payment_due_at = unix_ts
            order.save(
                update_fields=[
                    "doku_invoice_number",
                    "doku_payment_url",
                    "doku_uuid",
                    "status",
                    "payment_method",
                    "updated_at",
                    "payment_due_at",
                ]
            )

            # ✅ DEDUCT STOCK AT CHECKOUT (not at payment)
            logger.info("[CHECKOUT] Deducting stock for order %s at checkout time", order.id)
            for item in items:
                if not item.variant_id:
                    continue

                # Atomic stock deduction (already validated above)
                updated = ProductVariant.objects.filter(
                    id=item.variant_id,
                    stock_quantity__gte=item.quantity,
                ).update(stock_quantity=F("stock_quantity") - item.quantity)

                if updated != 1:
                    raise ValidationError(
                        f"Stok tidak cukup untuk {item.product.name} (race condition)."
                    )

                # Update sold count
                Product.objects.filter(id=item.product_id).update(
                    sold_count=F("sold_count") + item.quantity
                )

            # ✅ Create Shipment marker immediately (stock deducted) - tracking_number left blank for admin to fill later
            shipment, created = Shipment.objects.get_or_create(
                order=order,
                defaults={
                    "tracking_number": None,  # Allow blank, admin will fill later
                    "carrier": order.shipping_courier_name or "PENDING",
                    "shipped_at": None,
                }
            )
            if created:
                logger.info("[CHECKOUT] Stock deducted and shipment marker created for order %s", order.id)
            else:
                logger.info("[CHECKOUT] Stock deducted, shipment already exists for order %s", order.id)

            # ✅ Mark cart as inactive within transaction
            cart.is_active = False
            cart.save()

        # Transaction committed successfully
        serializer = OrderSerializer(order)
        return Response({
            'status': 'success',
            'message': 'Order created successfully',
            'data': serializer.data
        }, status=status.HTTP_201_CREATED)

class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).order_by('-created_at')

    def perform_create(self, serializer):
        user = self.request.user
        cart = get_object_or_404(Cart, user=user, is_active=True)
        if not cart.items.exists():
            raise ValidationError("Cart is empty")
        # else :
        total_amount = sum(item.total_price for item in cart.items.all())
        order_number = str(uuid.uuid4()).split("-")[0].upper()

        order = serializer.save(
            user=user,
            total_amount=total_amount,
            order_number=order_number,
            bank_account="1234567890",
            cart=cart, 
        )
            
        for item in cart.items.all():
            # add_recommendation_action(user, item.product, "order")
            update_recommendation(user, item.product, "order")

        cart.is_active = False
        cart.save()
        return order
    
class OrderDokuPaymentInitView(APIView):
    """
    POST /api/v1/orders/<order_id>/initiate-payment/

    Creates DOKU Checkout session and returns payment_url.

    Frontend:
      1) Call this endpoint after user creates an Order.
      2) Use payment_url with DOKU JS (loadJokulCheckout) on frontend.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        try:
            order = Order.objects.get(id=order_id, user=request.user)
        except Order.DoesNotExist:
            return Response(
                {"error": {"message": "Order not found"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        if order.status in ["paid", "cancelled"]:
            return Response(
                {"error": {"message": "Order already finalized."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        client = DokuClient()

        try:
            doku_resp = client.create_checkout_payment(order)
        except Exception as e:
            logger.exception("Failed to create DOKU Checkout payment")
            return Response(
                {"error": {"message": f"Failed to create DOKU payment: {e}"}},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        # Typical structure: { "response": { "order": {...}, "payment": { "url": "..." }, "uuid": "..." } }
        resp_root = doku_resp.get("response", {})
        order_info = resp_root.get("order", {})
        payment_info = resp_root.get("payment", {})

        payment_url = payment_info.get("url")

        order.doku_invoice_number = order_info.get("invoice_number", order.order_number)
        order.doku_payment_url = payment_url
        order.doku_uuid = resp_root.get("uuid")
        order.status = "waiting_payment"
        order.payment_method = "doku_checkout"
        order.save(
            update_fields=[
                "doku_invoice_number",
                "doku_payment_url",
                "doku_uuid",
                "status",
                "payment_method",
                "updated_at",
            ]
        )

        serializer = OrderPaymentInitSerializer(order)
        return Response(serializer.data, status=status.HTTP_200_OK)

class DokuNotificationView(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        client = DokuClient()

        # 0) Verify signature first (PROD-SAFE)
        ok = client.verify_notification_signature(
            headers=request.headers,
            raw_body=request.body,
            request_target=request.path,  # must match the path DOKU used when signing
        )
        if not ok:
            logger.warning("DOKU notify: invalid signature")
            return Response({"message": "invalid signature"}, status=status.HTTP_401_UNAUTHORIZED)

        # 1) Now we can trust request.data
        data = request.data or {}
        logger.info("DOKU notification payload (signature OK): %s", data)

        order_info = data.get("order", {}) or {}
        transaction_data = data.get("transaction", {}) or {}

        invoice_number = order_info.get("invoice_number")
        trx_status = (transaction_data.get("status") or "").upper()
        status_order = ((order_info.get("order") or {}).get("status") or "").upper()

        if not invoice_number:
            logger.warning("DOKU notify: missing invoice_number in payload")
            return Response({"message": "ignored"}, status=status.HTTP_400_BAD_REQUEST)

        # 2) Find order
        order = (
            Order.objects.filter(doku_invoice_number=invoice_number).first()
            or Order.objects.filter(order_number=invoice_number).first()
        )
        if not order:
            logger.warning("Order not found for invoice %s", invoice_number)
            return Response({"message": "ignored"}, status=status.HTTP_404_NOT_FOUND)

        prev = order.status
        FINAL_OR_POSTPAY_STATUSES = {"shipment", "arrive", "done", "cancelled"}

        if prev in FINAL_OR_POSTPAY_STATUSES:
            return Response({"message": "OK"}, status=status.HTTP_200_OK)


        # 3) Map status
        new_status = prev

        if trx_status == "SUCCESS":
            new_status = "in_process"
        elif trx_status == "FAILED":
            new_status = "failed"
        elif trx_status == "EXPIRED" or status_order == "ORDER_EXPIRED":
            new_status = "expired"

        # 4) Save if changed
        if new_status != prev:
            order.status = new_status
            order.save(update_fields=["status", "updated_at"])
            logger.info("Order %s status %s → %s", order.id, prev, order.status)
        else:
            # keep existing status
            order.status = prev

        # 5) ALWAYS fulfill on SUCCESS (idempotent)
        if trx_status == "SUCCESS":
            logger.info("[FULFILLMENT] SUCCESS notify for order %s; ensuring fulfilled...", order.id)
            fulfill_order_if_needed(order)
        
        if new_status in ["failed", "expired", "cancelled"]:
            logger.info("[REVERT STOCK] Order %s marked %s; reverting stock...", order.id, new_status)
            revert_order_stock(order)

        return Response({"message": "OK"}, status=status.HTTP_200_OK)
   
class OrderPaymentStatusView(APIView):
    """
    GET /api/v1/orders/<order_id>/payment-status/
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, order_id):
        try:
            order = Order.objects.get(id=order_id, user=request.user)
        except Order.DoesNotExist:
            return Response(
                {"error": {"message": "Order not found"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        
        client = DokuClient()
        invoice_number = order.doku_invoice_number or order.order_number
        try:
            doku_status = client.check_payment_status(invoice_number)
        except Exception as e:
            logger.exception("Failed to call DOKU Check Status for %s", invoice_number)
            serializer = OrderPaymentInitSerializer(order)
            return Response(
                {
                    **serializer.data,
                    "doku_check_error": str(e),
                },
                status=status.HTTP_200_OK,
            )
        
        trx = doku_status.get("transaction", {}) or {}
        status_str = (trx.get("status") or "").upper()
        status_order = ((doku_status.get("order") or {}).get("status") or "").upper()

        previous_status = order.status

        # If already progressed beyond in_process, never downgrade from DOKU polling
        FINAL_OR_POSTPAY_STATUSES = {"shipment", "arrive", "done", "cancelled"}

        if previous_status in FINAL_OR_POSTPAY_STATUSES:
            # Still return current order info, but don't overwrite status
            serializer = OrderPaymentInitSerializer(order)
            return Response({"data": serializer.data}, status=status.HTTP_200_OK)

        new_status = previous_status

        if status_str == "SUCCESS":
            new_status = "in_process"
        elif status_str == "FAILED":
            new_status = "failed"
        elif status_str == "EXPIRED" or status_order == "ORDER_EXPIRED":
            new_status = "expired"
        elif status_str == "PENDING":
            new_status = "waiting_payment"  # optional; or keep previous

        if new_status != previous_status:
            order.status = new_status
            order.save(update_fields=["status", "updated_at"])
            logger.info(
                "Order %s status updated from %s to %s via DOKU Check Status",
                order.id,
                previous_status,
                order.status,
            )

            if new_status in ["failed", "expired"]:
                logger.info("[REVERT STOCK] Order %s marked %s via Check Status; reverting stock...", order.id, new_status)
                revert_order_stock(order)

        # ✅ ALWAYS fulfill if DOKU reports SUCCESS (idempotent anyway)
        if status_str == "SUCCESS":
            logger.info(
                "[FULFILLMENT] SUCCESS via DOKU Check Status for order %s; ensuring fulfilled...",
                order.id,
            )
            fulfill_order_if_needed(order)

        serializer = OrderPaymentInitSerializer(order)
        return Response({"data": serializer.data}, status=status.HTTP_200_OK)



class CancelOrderView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        try:
            order = Order.objects.get(id=order_id, user=request.user)
        except Order.DoesNotExist:
            return Response(
                {"error": {"message": "Order not found"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        if order.status in ["in_process", "shipment", "arrive", "done"]:
            return Response(
                {"error": {"message": "Cannot cancel a completed order."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.status = "cancelled"
        order.save(update_fields=["status", "updated_at"])
        logger.info("[REVERT STOCK] Order %s marked %s; reverting stock...", order.id, "cancelled")
        revert_order_stock(order)

        return Response(
            {"message": "Order cancelled successfully."},
            status=status.HTTP_200_OK,
        )

# --- Shipments ---
class ShipmentViewSet(viewsets.ModelViewSet):
    serializer_class = ShipmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Shipment.objects.filter(order__user=self.request.user)

class AdminMarkShipmentShippedView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)

        if not request.user.is_staff:
            return Response({"error": {"message": "Not allowed"}}, status=status.HTTP_403_FORBIDDEN)

        if order.status not in ["in_process"]:
            return Response(
                {"error": {"message": "Order harus dalam status 'Dalam proses'(in_process) untuk dikirim."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tracking_number = request.data.get("tracking_number", "").strip().upper()
        carrier = request.data.get("carrier", "").strip() 

        # ✅ Instead of blocking, update existing shipment if present
        shipment, created = Shipment.objects.get_or_create(
            order=order,
            defaults={
                "tracking_number": tracking_number or f"AUTO-{order.order_number}",
                "carrier": carrier or "DOKU / Manual",
                "shipped_at": timezone.now(),
            },
        )

        if not created:
            # update fields
            if tracking_number:
                shipment.tracking_number = tracking_number
            if carrier:
                shipment.carrier = carrier
            shipment.shipped_at = shipment.shipped_at or timezone.now()
            shipment.save(update_fields=["tracking_number", "carrier", "shipped_at", "updated_at"])

        order.status = "shipment"
        order.save(update_fields=["status", "updated_at"])

        return Response(
            {
                "message": "Shipment marked as shipped",
                "shipment_id": shipment.id,
                "tracking_number": shipment.tracking_number,
                "carrier": shipment.carrier,
                "shipped_at": shipment.shipped_at,
                "created": created,
            },
            status=status.HTTP_200_OK,
        )


class AdminMarkShipmentDeliveredView(APIView):
    permission_classes = [IsAdminUser]  # or IsAdminUser

    def post(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)
        shipment = get_object_or_404(Shipment, order_id=order_id)
        if shipment.delivered_at:
            return Response(
                {"error": {"message": "Shipment sudah ditandai sebagai diterima."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if shipment.order.user != request.user and not request.user.is_staff:
            return Response(
                {"error": {"message": "Not allowed"}},
                status=status.HTTP_403_FORBIDDEN,
            )

        if shipment.delivered_at is None:
            shipment.delivered_at = timezone.now()
            shipment.save(update_fields=["delivered_at", "updated_at"])
            order.status = "arrive"
            order.save(update_fields=["status", "updated_at"])

        return Response(
            {
                "message": "Shipment marked as delivered",
                "shipment_id": shipment.id,
                "delivered_at": shipment.delivered_at,
            },
            status=status.HTTP_200_OK,
        )
    
class AdminRemoveShipmentStateView(APIView):
    permission_classes = [IsAdminUser]  # or IsAdminUser

    def post(self, request, order_id):
        order = get_object_or_404(Order, id=order_id)
        shipment = get_object_or_404(Shipment, order_id=order_id)

        shipment_exists = True
        try:
            _ = order.shipment
        except Shipment.DoesNotExist:
            shipment_exists = False

        if (not shipment_exists) and order.status != "shipment":
            return Response(
                {"error": {"message": "Order ini belum di kirim"}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if shipment.order.user != request.user and not request.user.is_staff:
            return Response(
                {"error": {"message": "Not allowed"}},
                status=status.HTTP_403_FORBIDDEN,
            )

        shipment.delete()
        order.status = 'in_process'
        order.save(update_fields=["status", "updated_at"])

        return Response(
            {
                "message": "Shipment marked as delivered",
                "shipment_id": shipment.id,
                "delivered_at": shipment.delivered_at,
            },
            status=status.HTTP_200_OK,
        )

class MarkOrderDoneView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, order_id):
        try:
            order = Order.objects.get(id=order_id, user=request.user)
        except Order.DoesNotExist:
            return Response(
                {"error": {"message": "Order Tidak ditemukan"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        if order.status != "arrive":
            return Response(
                {"error": {"message": "Order harus dalam status 'Dikirim'(arrive) untuk ditandai selesai."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        if order.status == "done":
            return Response(
                {"error": {"message": "Order sudah ditandai selesai."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.status = "done"
        order.save(update_fields=["status", "updated_at"])

        return Response(
            {"message": "Order Selesai ditandai."},
            status=status.HTTP_200_OK,
        )
    
class ShippingDomesticCostView(APIView):
    """
    POST /api/v1/shipping/calculate-domestic-cost

    Uses the current user's active cart to:
      - Sum total weight
      - Resolve destination_id (from body OR user address)
      - Call RajaOngkir domestic-cost endpoint
      - Return list of available shipping options

    Expected JSON body (flexible):

    OPTION 1 – Explicit destination_id:
      {
        "destination_id": 68423,
        "courier": "jne:jnt:anteraja",
        "price": "lowest"
      }

    OPTION 2 – Address-specific:
      {
        "user_address_id": "AbC123XyZ",
        "courier": "jne:jnt:anteraja",
        "price": "lowest"
      }

    OPTION 3 – Use primary address (recommended):
      {
        "courier": "jne:jnt:anteraja",
        "price": "lowest"
      }
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        # 1) Get active cart
        cart = Cart.objects.filter(user=user, is_active=True).first()
        if not cart or not cart.items.exists():
            return Response(
                {
                    "status": "error",
                    "message": "Active cart with items is required to calculate shipping.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # 2) Parse payload
        raw_destination_id = request.data.get("destination_id")
        user_address_id = request.data.get("user_address_id")
        courier = request.data.get("courier")
        price = request.data.get("price", "lowest")

        if not courier:
            return Response(
                {"status": "error", "message": "courier is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        origin_id = os.getenv("RAJAONGKIR_ORIGIN_ID")
        if not origin_id:
            return Response(
                {
                    "status": "error",
                    "message": "RAJAONGKIR_ORIGIN_ID is not configured on the server.",
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        # 3) Resolve destination_id
        if raw_destination_id is not None:
            # Frontend explicitly passed destination_id
            try:
                destination_id = int(raw_destination_id)
            except (TypeError, ValueError):
                return Response(
                    {
                        "status": "error",
                        "message": "Invalid destination_id. Must be an integer.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            # No explicit destination_id → resolve from UserAddress
            addr = None

            if user_address_id:
                # Use specific address
                addr = UserAddress.objects.filter(id=user_address_id, user=user).first()
                if not addr:
                    return Response(
                        {
                            "status": "error",
                            "message": "UserAddress not found for this user.",
                        },
                        status=status.HTTP_404_NOT_FOUND,
                    )
            else:
                # Fallback: primary address
                addr = UserAddress.objects.filter(user=user, is_primary=True).first()
                if not addr:
                    return Response(
                        {
                            "status": "error",
                            "message": "No primary address found. Please create or select an address first.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            # Prefer sub_district_id → district_id → city_id
            dest_str = addr.sub_district_id or addr.district_id or addr.city_id
            if not dest_str:
                return Response(
                    {
                        "status": "error",
                        "message": "User address does not have a valid RajaOngkir ID (sub_district_id/district_id/city_id).",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            try:
                destination_id = int(dest_str)
            except (TypeError, ValueError):
                return Response(
                    {
                        "status": "error",
                        "message": "Invalid RajaOngkir destination ID on user address.",
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # 4) Compute total weight (assumes total_weight is in grams)
        total_weight = sum(item.total_weight or 0 for item in cart.items.all())
        weight_grams = int(total_weight) or 1  # RajaOngkir requires > 0

        client = RajaOngkirClient()

        try:
            options = client.calculate_domestic_cost(
                origin_id=origin_id,
                destination_id=destination_id,
                weight_grams=weight_grams,
                courier=courier,
                price=price,
            )
        except Exception as e:
            logger.exception("Failed to calculate RajaOngkir domestic cost")
            return Response(
                {
                    "status": "error",
                    "message": f"Failed to call RajaOngkir: {e}",
                },
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {
                "status": "success",
                "data": {
                    "origin_id": origin_id,
                    "destination_id": destination_id,
                    "weight_grams": weight_grams,
                    "options": options,
                },
            },
            status=status.HTTP_200_OK,
        )
class AdminOrderListViewSet(APIView):
    """List all orders for admin users with pagination"""
    permission_classes = [IsAdminUser]  # Explicitly allow unauthenticated access

    def get(self, request):
        orders = Order.objects.all().order_by('-created_at')
        
        # Search by transaction ID (order_number)
        keyword = request.query_params.get('keyword', 'any').strip()
        if keyword and keyword != 'any':
            orders = orders.filter(
                Q(order_number__iexact=keyword) | Q(id__iexact=keyword)
            )

        status_param = request.query_params.get('status', 'all').strip()
        if status_param == "all" or status_param == "waiting_payment":
            for order in orders.filter(status="waiting_payment"):
                try:
                    invoice_number = order.doku_invoice_number or order.order_number
                    new_status = check_order_status(invoice_number)
                    if new_status and new_status != order.status:
                        order.status = new_status
                        order.save(update_fields=["status"])
                        if new_status == "in_process":
                            logger.info("[FULFILLMENT] Order %s paid via DOKU notify; fulfilling...", order.id)
                            fulfill_order_if_needed(order)
                        if new_status in ["failed", "expired"]:
                            logger.info("[REVERT STOCK] Order %s marked %s via Check Status; reverting stock...", order.id, new_status)
                            revert_order_stock(order)
                except Exception as e:
                    logger.error(f"Error checking status for {invoice_number}: {e}")

        if status_param != 'all':
            if status_param in ["failed", "expired", "cancelled"]:
                orders = orders.filter(status__in=["failed", "expired", "cancelled"])
            else:
                orders = orders.filter(status=status_param)
        
        # Initialize paginator
        paginator = PageNumberPagination()
        paginator.page_size = request.query_params.get('page_size', 20)  # Default 10 items per page
        
        # Paginate the queryset
        paginated_orders = paginator.paginate_queryset(orders, request)
        
        # Serialize the paginated data
        serializer = AdminOrderListSerializer(paginated_orders, many=True)
        
        # Return paginated response
        return paginator.get_paginated_response(serializer.data)
    
class AdminOrderDetailViewSet(APIView):
    """Retrieve details of a specific order"""
    permission_classes = [IsAdminUser]
    def get(self, request, pk=None):
        order = get_object_or_404(Order, id=pk)
        try:
            invoice_number = order.doku_invoice_number or order.order_number
            if order.status == "waiting_payment":
                new_status = check_order_status(invoice_number)
                if new_status and new_status != order.status:
                    order.status = new_status
                    order.save(update_fields=["status"])
                    if new_status == "in_process":
                        logger.info("[FULFILLMENT] Order %s paid via DOKU notify; fulfilling...", order.id)
                        fulfill_order_if_needed(order)
                    if new_status in ["failed", "expired"]:
                        logger.info("[REVERT STOCK] Order %s marked %s via Check Status; reverting stock...", order.id, new_status)
                        revert_order_stock(order)
        except Exception as e:
            logger.error(f"Error checking status for {invoice_number}: {e}")
        serializer = OrderDetailSerializer(order)
        return Response({'data': serializer.data}, status=status.HTTP_200_OK)
    
class AdminOrderDeleteViewSet(APIView):
    """Delete specific order"""
    permission_classes = [IsAdminUser]
    
    def delete(self, request, pk=None):
        try:
            order = Order.objects.get(id=pk)
        except Order.DoesNotExist:
            return Response(
                {
                    'status': 'error',
                    'message': 'Order not found',
                    'status_code': 404
                },
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = OrderDetailSerializer(order)
        order.delete()
        return Response({
            'status': 'success',
            'message': 'Order deleted successfully',
            'data': serializer.data
        }, status=status.HTTP_200_OK)

class AdminMarkOrderDoneView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, order_id):
        try:
            order = Order.objects.get(id=order_id)
        except Order.DoesNotExist:
            return Response(
                {"error": {"message": "Order Tidak ditemukan"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        if order.status != "arrive":
            return Response(
                {"error": {"message": "Order harus dalam status 'Dikirim'(arrive) untuk ditandai selesai."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        if order.status == "done":
            return Response(
                {"error": {"message": "Order sudah ditandai selesai."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.status = "done"
        order.save(update_fields=["status", "updated_at"])

        return Response(
            {"message": "Order Selesai ditandai."},
            status=status.HTTP_200_OK,
        )
    
class AdminMarkOrderCancelledView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, order_id):
        try:
            order = Order.objects.get(id=order_id)
        except Order.DoesNotExist:
            return Response(
                {"error": {"message": "Order Tidak ditemukan"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        if order.status == "arrive" or order.status == "done" or order.status == "shipment":
            return Response(
                {"error": {"message": "Order harus dalam status 'in_process' atau 'waiting_payment' untuk ditandai dibatalkan."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        if order.status == "cancelled":
            return Response(
                {"error": {"message": "Order sudah dicancel."}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        order.status = "cancelled"
        order.save(update_fields=["status", "updated_at"])
        logger.info("[REVERT STOCK] Order %s marked %s; reverting stock...", order.id, "cancelled")
        revert_order_stock(order)

        return Response(
            {"message": "Order Selesai ditandai."},
            status=status.HTTP_200_OK,
        )