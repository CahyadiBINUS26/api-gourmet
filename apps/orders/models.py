# orders/models.py
from django.db import models
from django.conf import settings
from apps.products.models import Product
from utils.id_generators import (
    generate_unique_cart_id,
    generate_unique_cart_item_id,
    generate_unique_order_id,
    generate_unique_shipment_id,
)
# from apps.user.models import UserAddress


# --- Cart ---
class Cart(models.Model):
    id = models.CharField(primary_key=True, max_length=12, default=generate_unique_cart_id, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="carts")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart {self.id} - {self.user}"
    
    @property
    def total_amount(self):
        return sum(item.total_price for item in self.items.all())

# --- Cart Items ---
class CartItem(models.Model):
    id = models.CharField(primary_key=True, max_length=12, default=generate_unique_cart_item_id, editable=False)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="cart_items")
    variant = models.ForeignKey(
        "products.ProductVariant",
        on_delete=models.CASCADE,
        related_name="cart_items",
        null=True,
        blank=True
    )
    quantity = models.PositiveIntegerField(default=1)
    total_price = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    total_weight = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)
    is_reviewed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def save(self, *args, **kwargs):
        # If variant exists, use variant price & weight; otherwise fallback to product
        if hasattr(self, "variant") and self.variant:
            price = self.variant.price
            weight = self.variant.weight
        elif hasattr(self.product, "price") and hasattr(self.product, "weight"):
            price = self.product.price
            weight = self.product.weight
        else:
            raise ValueError("No valid price or weight found for product or variant")

        self.total_price = self.quantity * price
        self.total_weight = self.quantity * weight
        super().save(*args, **kwargs)


    def __str__(self):
        return f"{self.product.name} x {self.quantity}"
    
    def set_is_reviewed(self, reviewed=True):
        self.is_reviewed = reviewed
        self.save(update_fields=['is_reviewed'])


# --- Orders ---
class Order(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ("doku_checkout", "DOKU Checkout"),
        ("transfer", "Bank Transfer"),
        ("cod", "Cash on Delivery"),
        ("credit_card", "Credit Card"),
    ]

    STATUS_CHOICES = [
        ("pending", "Menunggu"),
        ("waiting_payment", "Menunggu Pembayaran"),
        ("paid", "Lunas"),
        ("waiting_confirmation", "Menunggu Konfirmasi"),
        ("in_process", "Diproses"),
        ("shipment", "Dikirim"),
        ("failed", "Gagal"),
        ("arrive", "Tiba di Tujuan"),
        ("expired", "Payment Kadaluarsa"),
        ("cancelled", "Dibatalkan"),
        ("done", "Selesai"),
    ]

    id = models.CharField(
        max_length=18,
        primary_key=True,
        default=generate_unique_order_id,
        editable=False,
        unique=True,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="orders",
    )

    cart = models.ForeignKey(
        Cart,
        on_delete=models.SET_NULL,
        related_name="orders",
        null=True,
        blank=True,
        help_text="Cart snapshot used to create this order",
    )
    order_number = models.CharField(max_length=50, unique=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    # Store Payment deadline as UNIX timestamp (in seconds)
    payment_due_at = models.BigIntegerField(null=True, blank=True)

    # OLD:
    shipping_address = models.TextField(null=True, blank=True)
    # additional_shipping_address = models.TextField(blank=True, default="")
    # shipping_address = models.ForeignKey(
    #     UserAddress,
    #     on_delete=models.PROTECT,
    #     related_name="orders",
    # )
    
    # NEW: Shipping metadata from RajaOngkir
    shipping_destination_id = models.BigIntegerField(
        null=True,
        blank=True,
        help_text="RajaOngkir destination_id (district/sub-district)",
    )
    shipping_courier_code = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        help_text="e.g. jne, jnt, anteraja",
    )
    shipping_courier_name = models.CharField(
        max_length=100,
        null=True,
        blank=True,
        help_text="e.g. J&T Express",
    )
    shipping_service = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        help_text="e.g. REG, EZ, JTR",
    )
    shipping_etd = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        help_text="Estimated delivery time text from RajaOngkir",
    )
    shipping_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        help_text="Ongkir in IDR",
    )
    additional_shipping_address = models.TextField(
        null=True,
        blank=True,
        help_text="Extra notes for courier (e.g. near Alfamart, near pharmacy)",
    )

    bank_account = models.CharField(max_length=50, blank=True)
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default="doku_checkout",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
    )
    doku_invoice_number = models.CharField(
        max_length=64,
        blank=True,
        null=True,
        help_text="Invoice number sent to DOKU",
    )
    doku_payment_url = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        help_text="DOKU Checkout payment.url",
    )
    doku_uuid = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        help_text="UUID returned by DOKU (optional)",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    is_all_reviewed = models.BooleanField(default=False)

    def __str__(self):
        return f"Order {self.order_number} by {self.user}"

# --- Shipments ---
class Shipment(models.Model):
    id = models.CharField(max_length=12, primary_key=True, default=generate_unique_shipment_id, editable=False, unique=True)
    order = models.OneToOneField("orders.Order", on_delete=models.CASCADE, related_name="shipment")
    tracking_number = models.CharField(max_length=100, unique=True, null=True, blank=True)
    carrier = models.CharField(max_length=100)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Shipment {self.tracking_number}"
