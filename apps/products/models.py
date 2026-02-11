from decimal import Decimal
from django.db import models
from django.db.models import Avg
# from apps.users.models import User
from django.conf import settings
from utils.id_generators import generate_unique_product_id, generate_unique_product_image_id, generate_unique_product_review_id, generate_unique_favorite_id, generate_unique_product_variant_id

# --- Categories ---
class Category(models.Model):
    id = models.AutoField(
        primary_key=True,
        editable=False,
        # max_lengdth=50/
    )
    name = models.CharField(max_length=100)
    key = models.CharField(max_length=100, default="")
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

# --- Products ---
class Product(models.Model):
    id = models.CharField(max_length=12, primary_key=True, default=generate_unique_product_id, editable=False, unique=True)
    name = models.CharField(max_length=255)
    description = models.TextField()
    review_rating = models.FloatField(default=0.0)
    sold_count = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='products')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['-updated_at']

    def update_review_rating(self):
        """Calculate and update the average review rating"""
        avg_rating = ProductReview.objects.filter(product=self).aggregate(Avg('rating'))['rating__avg']
        self.review_rating = round(avg_rating, 1) if avg_rating else 0.0
        self.save(update_fields=['review_rating'])
    
# --- Product Images ---
class ProductImage(models.Model):
    id = models.CharField(max_length=12, primary_key=True, default=generate_unique_product_image_id, editable=False, unique=True)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image_url = models.URLField(max_length=500)
    width = models.IntegerField(blank=True, null=True)
    height = models.IntegerField(blank=True, null=True)
    alt_text = models.CharField(max_length=255, blank=True, null=True)
    image_caption = models.TextField(blank=True, null=True)
    is_cover = models.BooleanField(default=False)   
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.product.name}"
    
# --- Product Variants (e.g., different packaging sizes) ---
class ProductVariant(models.Model):
    id= models.CharField(max_length=12, primary_key=True, default=generate_unique_product_variant_id, editable=False, unique=True)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    packaging_size = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    weight = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    stock_quantity = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        unique_together = ('product', 'packaging_size')

    def __str__(self):
        return f"{self.product.name} - {self.packaging_size}"

    
# --- Reviews ---
class ProductReview(models.Model):
    id = models.CharField(max_length=12, primary_key=True, default=generate_unique_product_review_id, editable=False, unique=True)
    reviewer_name = models.CharField(max_length=100, default="Anonymous")
    reviewer_email = models.CharField(max_length=100, default="anonymous@example.com")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    rating = models.IntegerField()
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
# --- Favorites ---
class Favorite(models.Model):
    id = models.CharField(max_length=12, primary_key=True, default=generate_unique_favorite_id, editable=False, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "product")
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["user", "product"]),
        ]

    def __str__(self):
        return f"{self.user.email} → {self.product.name}"
