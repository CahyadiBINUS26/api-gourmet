from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import RecommendationViewSet, SimilarProductsView, TopRecommendedProductsView, DogQuestionnaireNutritionAPIView
# from .api_views import FeedingCalculationViewSet

router = DefaultRouter()
router.register(r'recommendations', RecommendationViewSet, basename='recommendation')
# router.register(r'feeding-calculations', FeedingCalculationViewSet, basename='feedingcalculation')

urlpatterns = [
    # Include all router routes
    path("", include(router.urls)),

    # Add your manual view
    path(
        "v1/essentials/similar-products/<str:product_id>/",
        SimilarProductsView.as_view(),
        name="similar-products",
    ),
    path(
        "v1/essentials/top-recommended",
        TopRecommendedProductsView.as_view(),
        name="top-recommended",
    ),
    path(
        "v1/nutrition/questionnaire",
        DogQuestionnaireNutritionAPIView.as_view(),
        name="dog-nutrition-questionnaire",
    ),
]