from django.db import models
from django.conf import settings
# from apps.users.models import User
from apps.products.models import Product
# from apps.users.models import PetProfile

# --- Recommendation ---
from django.db import models
from django.conf import settings
from utils.id_generators import generate_unique_scoring_id

class Recommendation(models.Model):
    ACTION_CHOICES = [
        ("search", "Search"),
        ("view", "View"),
        ("cart", "Cart"),
        ("order", "Order"),
        ("favorite", "Favorite"),
        ("unfavorite", "Unfavorite"),
        ("calculator_recommendation", "Calculator Recommendation"),
    ]
    id = models.CharField(max_length=12, primary_key=True, default=generate_unique_scoring_id, editable=False, unique=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)

    # Counts for different actions
    search_count = models.PositiveIntegerField(default=0)
    view_count = models.PositiveIntegerField(default=0)
    add_to_cart_count = models.PositiveIntegerField(default=0)
    checkout_count = models.PositiveIntegerField(default=0)
    favorite_count = models.PositiveIntegerField(default=0)
    calculator_recommendation_count = models.PositiveIntegerField(default=0)

    # Scoring fields
    score = models.FloatField(default=0.0)
    last_action = models.CharField(max_length=100, choices=ACTION_CHOICES, blank=True, null=True)
    reason = models.CharField(max_length=255, blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "product"], name="uniq_user_product_reco")
        ]
        indexes = [
            models.Index(fields=["user", "-score", "-updated_at"]),
            models.Index(fields=["product"]),
            models.Index(fields=["-updated_at"]),
        ]
        ordering = ["-score", "-updated_at"]

    def __str__(self):
        return f"{self.user.username} → {self.product.name} ({self.score})"
    
    def recalculate_score(self):
        """Recalculate total score based on action weights."""
        self.score = (
            self.search_count * 1.0 +
            self.view_count * 2.0 +
            self.add_to_cart_count * 3.0 +
            self.checkout_count * 5.0 +
            self.favorite_count * 1.5 +
            self.calculator_recommendation_count * 2.5
        )
        self.save(update_fields=["score", "updated_at"])


# --- Feeding Calculations ---
# class FeedingCalculation(models.Model):
#     pet_profile = models.ForeignKey(PetProfile, on_delete=models.CASCADE)
#     age_years = models.DecimalField(max_digits=5, decimal_places=2)
#     weight_kg = models.DecimalField(max_digits=5, decimal_places=2)
#     activity_level = models.CharField(max_length=100)
#     daily_calories_need = models.DecimalField(max_digits=7, decimal_places=2)
#     daily_food_amount_g = models.DecimalField(max_digits=7, decimal_places=2)
#     calculated_at = models.DateTimeField(auto_now_add=True)
