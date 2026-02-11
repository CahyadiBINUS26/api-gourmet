import re
from rest_framework import serializers

from utils.get_base_url import get_base_url

from .helper import get_updated_error_status
from apps.products.serializers import ProductVariantSerializer, ProductImageSerializer
from .models import Cart, CartItem, Order, Shipment
from apps.products.models import Product

class ShipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipment
        fields = "__all__"

class CartItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_image = serializers.SerializerMethodField(read_only=True)
    variant_data = ProductVariantSerializer(source="variant", read_only=True)
    product_url = serializers.SerializerMethodField(read_only=True)
    error = serializers.SerializerMethodField(read_only=True)
    class Meta:
        model = CartItem
        fields = ["id", "product", "product_url", "product_name", "product_image", "variant_data", "quantity", "total_price", "error", "is_reviewed"]

    def get_product_image(self, obj):
        images_qs = getattr(obj.product, "images", None) or obj.product.productimage_set
        img = images_qs.filter(is_cover=True).first()
        return ProductImageSerializer(img, context=self.context).data if img else None
    
    def get_error(self, obj):
        if(obj.product.is_active == False):
            return {
                "error_type": "Product Inactive",
                "message": "Produk ini tidak tersedia untuk saat ini.",
            }
        if( obj.variant.stock_quantity and obj.quantity ):
            if obj.quantity > obj.variant.stock_quantity:
                return {
                    "error_type": "Insufficient Stock",
                    "message": "Stok untuk varian produk ini tidak mencukupi.",
                }
            
        return None
    
    def get_product_url(self, obj):
        product = obj.product
        request = self.context.get('request')
        if not request:
            return None   # or return "" / or raise error

        api_path = request.path
        is_admin_page = api_path.startswith("/api/v1/admin/")
        base_url = get_base_url(is_admin_page)

        if is_admin_page:
            return f"{base_url}/dashboard/products/{product.id}"

        clean_name = re.sub(r'[^a-zA-Z0-9\s-]', '', product.name)
        clean_name = re.sub(r'\s+', '-', clean_name.strip()).lower()

        return f"{base_url}/product/details/{clean_name}-{product.id}"

        
class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_amount = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    isHaveError = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Cart
        fields = ["id", "user", "is_active", "items", "total_amount", "created_at", "updated_at", "isHaveError"]
        read_only_fields = ["user", "is_active", "created_at", "updated_at"]

    def get_isHaveError(self, obj):
        return get_updated_error_status(obj)

class OrderListSerializer(serializers.ModelSerializer):
    details = serializers.SerializerMethodField(read_only=True)
    formatted_status = serializers.CharField(source="get_status_display", read_only=True)
    class Meta:
        model = Order
        fields = "__all__"
        read_only_fields = ["user", "created_at", "updated_at", "order_number", "total_amount", "formatted_status", "is_reviewed"] 

    def get_details(self, obj):
        cart = getattr(obj, "cart", None)
        if cart is None:
            cart = Cart.objects.filter(user=obj.user, is_active=False, created_at__lte=obj.created_at).order_by("-created_at").first()

        if not cart:
            return {"items_count": 0, "first_item_image": None}

        items_qs = cart.items.all()
        count = items_qs.count()
        first_item = items_qs.first()

        first_image = None
        if first_item:
            images_qs = getattr(first_item.product, "images", None) or first_item.product.productimage_set
            img = images_qs.filter(is_cover=True).first() or images_qs.first()
            if img:
                first_image = ProductImageSerializer(img, context=self.context).data

        return {"items_count": count, "image": first_image}
    
class AdminOrderListSerializer(serializers.ModelSerializer):
    details = serializers.SerializerMethodField(read_only=True)
    formatted_status = serializers.CharField(source="get_status_display", read_only=True)
    shipment = serializers.SerializerMethodField()
    class Meta:
        model = Order
        fields = "__all__"
        read_only_fields = ["user", "created_at", "updated_at", "order_number", "total_amount", "formatted_status", "is_reviewed"] 

    def get_details(self, obj):
        cart = getattr(obj, "cart", None)
        if cart is None:
            cart = Cart.objects.filter(user=obj.user, is_active=False, created_at__lte=obj.created_at).order_by("-created_at").first()

        if not cart:
            return {"items_count": 0, "first_item_image": None}

        items_qs = cart.items.all()
        count = items_qs.count()
        first_item = items_qs.first()

        first_image = None
        if first_item:
            images_qs = getattr(first_item.product, "images", None) or first_item.product.productimage_set
            img = images_qs.filter(is_cover=True).first() or images_qs.first()
            if img:
                first_image = ProductImageSerializer(img, context=self.context).data

        return {"items_count": count, "image": first_image}
    
    def get_shipment(self, obj):
        try:
            shipment = obj.shipment
            if shipment:
                return ShipmentSerializer(shipment).data
        except Shipment.DoesNotExist:
            return None


class OrderSerializer(serializers.ModelSerializer):
    formatted_status = serializers.CharField(source="get_status_display", read_only=True)
    class Meta:
        model = Order
        fields = "__all__"
        read_only_fields = ["user", "created_at", "updated_at", "order_number", "total_amount", "formatted_status", "is_reviewed"]
        extra_kwargs = {
            'bank_account': {'required': False, 'allow_blank': True},
            # 'bank_name': {'required': False, 'allow_blank': True},
            # 'bank_account_name': {'required': False, 'allow_blank': True},
        }

class OrderDetailSerializer(serializers.ModelSerializer):
    formatted_status = serializers.CharField(source="get_status_display", read_only=True)
    items = serializers.SerializerMethodField()
    items_count = serializers.SerializerMethodField()
    items_total_price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True, source='cart.total_amount')
    shipment = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = "__all__"
        read_only_fields = [
            "user",
            "created_at",
            "updated_at",
            "order_number",
            "total_amount",
            "formatted_status",
            "is_reviewed",
        ]
        extra_kwargs = {
            'bank_account': {'required': False, 'allow_blank': True},
        }

    def get_items(self, obj):
        """
        Return array of cart items with product details.
        """
        cart = getattr(obj, "cart", None)

        if not cart:
            return []

        items_qs = cart.items.all()
        return CartItemSerializer(items_qs, many=True, context=self.context).data


    def get_items_count(self, obj):
        cart = getattr(obj, "cart", None)

        if not cart:
            return 0

        return cart.items.count()
    
    def get_items_total_price(self, obj):
        cart = getattr(obj, "cart", None)

        if not cart:
            return 0

        return cart.total_amount
    
    def get_shipment(self, obj):
        try:
            shipment = obj.shipment
            if shipment:
                return ShipmentSerializer(shipment).data
        except Shipment.DoesNotExist:
            return None
        
class OrderPaymentInitSerializer(serializers.ModelSerializer):
    payment_url = serializers.CharField(source="doku_payment_url", read_only=True)
    shipment = ShipmentSerializer(read_only=True)
    class Meta:
        model = Order
        fields = [
            "id",
            "order_number",
            "total_amount",
            "status",
            "payment_method",
            "payment_url",
            "shipment",
        ]
        read_only_fields = fields

