from rest_framework.viewsets import ModelViewSet
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.views import APIView
from rest_framework import status
from django.shortcuts import get_object_or_404
from apps.essentials.utils import update_recommendation

# from apps.essentials.models import Recommendation, FeedingCalculation
# from apps.essentials.serializers import RecommendationSerializer, FeedingCalculationSerializer
from apps.essentials.models import Recommendation
from apps.essentials.serializers import RecommendationSerializer
from apps.products.models import Product
from apps.products.serializers import ProductListSerializer
from apps.essentials.serializers import *
from .utils import get_similar_products
import logging

logger = logging.getLogger(__name__)
    
# Token
# class TokenViewSet(ModelViewSet):
#     queryset = Token.objects.all()
#     serializer_class = TokenSerializer
#     permission_classes = [IsAuthenticatedOrReadOnly]
# class TokenListCreateView(ListCreateAPIView):
#     queryset = Token.objects.all()
#     serializer_class = TokenSerializer
#     permission_classes = [IsAuthenticatedOrReadOnly]
# class TokenDetailView(RetrieveUpdateDestroyAPIView):
#     queryset = Token.objects.all()
#     serializer_class = TokenSerializer
#     permission_classes = [IsAuthenticatedOrReadOnly]

# Recommendation
class RecommendationViewSet(ModelViewSet):
    queryset = Recommendation.objects.all()
    serializer_class = RecommendationSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        if self.request.user.is_authenticated:
            return Recommendation.objects.filter(user=self.request.user)
        return Recommendation.objects.none()
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    
    @action(detail=True, methods=["post"])
    def search(self, request, pk=None):
        product = get_object_or_404(Product, pk=pk)
        rec = update_recommendation(request.user, product, "search")
        return Response({"message": f"Search recorded for {product.name}", "score": rec.score})


    @action(detail=True, methods=["post"])
    def view(self, request, pk=None):
        product = get_object_or_404(Product, pk=pk)
        rec = update_recommendation(request.user, product, "view")
        return Response({"message": f"View recorded for {product.name}", "score": rec.score})

    @action(detail=True, methods=["post"])
    def add_to_cart(self, request, pk=None):
        product = get_object_or_404(Product, pk=pk)
        rec = update_recommendation(request.user, product, "cart")
        return Response({"message": f"Add to cart recorded for {product.name}", "score": rec.score})

    @action(detail=True, methods=["post"])
    def checkout(self, request, pk=None):
        product = get_object_or_404(Product, pk=pk)
        rec = update_recommendation(request.user, product, "order")
        return Response({"message": f"Checkout recorded for {product.name}", "score": rec.score})
    
    @action(detail=False, methods=["delete"])
    def reset(self, request):
        """Clear all recommendation records for the current user."""
        deleted, _ = Recommendation.objects.filter(user=request.user).delete()
        return Response({"message": f"{deleted} recommendations deleted."})

    

class RecommendationListCreateView(ListCreateAPIView):
    queryset = Recommendation.objects.all()
    serializer_class = RecommendationSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
class RecommendationDetailView(RetrieveUpdateDestroyAPIView):
    queryset = Recommendation.objects.all()
    serializer_class = RecommendationSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

class SimilarProductsView(APIView):
    """
    GET /api/v1/essentials/similar-products/<product_id>/
    Returns similar products for a given product.
    """

    def get(self, request, product_id, *args, **kwargs):
        # 1. Find the base product
        try:
            product = Product.objects.get(pk=product_id, is_active=True)
        except Product.DoesNotExist:
            return Response(
                {"error": {"message": "Product not found"}},
                status=status.HTTP_404_NOT_FOUND,
            )

        # 2. Limit param
        limit_param = request.query_params.get("limit")
        try:
            limit = int(limit_param) if limit_param else 8
        except ValueError:
            limit = 8

        # 3. Similar products
        qs = get_similar_products(product, limit=limit)

        # 🔍 Debug log
        logger.info(
            "API similar-products for base=%s (%s) -> %s",
            product.name,
            product.id,
            list(qs.values_list("id", flat=True)),
        )

        # 4. Serialize
        ctx = {
            "request": request,
            "min_price_filter": None,
            "max_price_filter": None,
        }
        serializer = ProductListSerializer(qs, many=True, context=ctx)

        return Response(
            {
                "product_id": product.id,
                "base_product_name": product.name,
                "count": len(serializer.data),
                "similar_products": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

class TopRecommendedProductsView(APIView):
    """
    GET /api/v1/essentials/top-recommended
    
    Returns top 10 products based on highest recommendation scores across all users.
    Falls back to newest products if fewer than 10 products have recommendations.
    """
    permission_classes = []  # No authentication required

    def get(self, request, *args, **kwargs):
        limit = 10
        from django.db.models import Sum

        if request.user and request.user.is_authenticated:
            # Use per-user scores
            top_products = (
                Recommendation.objects
                .filter(user=request.user)
                .order_by('-score')[:limit]
                .values('product', 'score')
            )
            top_product_ids = [item['product'] for item in top_products]
            product_score_map = {item['product']: item['score'] for item in top_products}
        else:
            # Global sum across users (existing behavior)
            top_products = (
                Recommendation.objects
                .values('product')
                .annotate(total_score=Sum('score'))
                .order_by('-total_score')[:limit]
            )
            top_product_ids = [item['product'] for item in top_products]
            product_score_map = {item['product']: item['total_score'] for item in top_products}

        # Get actual product objects and preserve ordering by score
        recommended_products = Product.objects.filter(
            id__in=top_product_ids,
            is_active=True
        )
        recommended_products = sorted(
            recommended_products,
            key=lambda p: product_score_map.get(p.id, 0),
            reverse=True
        )
        print("Top recommended product IDs:", [p.id for p in recommended_products])

        # If not enough products, append newest active products excluding already selected ones
        if len(recommended_products) < limit:
            remaining_count = limit - len(recommended_products)
            newest_products = (
                Product.objects.filter(is_active=True)
                .exclude(id__in=top_product_ids)
                .order_by('-created_at')[:remaining_count]
            )
            all_products = list(recommended_products) + list(newest_products)
        else:
            all_products = recommended_products

        # Serialize
        ctx = {
            'request': request,
            'min_price_filter': None,
            'max_price_filter': None,
        }
        serializer = ProductListSerializer(all_products, many=True, context=ctx)

        return Response({
            'total_products': len(serializer.data),
            'recommended_count': len(recommended_products),
            'newest_count': limit - len(recommended_products) if len(recommended_products) < limit else 0,
            'products': serializer.data
        }, status=status.HTTP_200_OK)

# FeedingCalculation
# class FeedingCalculationViewSet(ModelViewSet):
#     queryset = FeedingCalculation.objects.all()
#     serializer_class = FeedingCalculationSerializer
#     permission_classes = [IsAuthenticatedOrReadOnly]
# class FeedingCalculationListCreateView(ListCreateAPIView):
#     queryset = FeedingCalculation.objects.all()
#     serializer_class = FeedingCalculationSerializer
#     permission_classes = [IsAuthenticatedOrReadOnly]
# class FeedingCalculationDetailView(RetrieveUpdateDestroyAPIView):
#     queryset = FeedingCalculation.objects.all()
#     serializer_class = FeedingCalculationSerializer
#     permission_classes = [IsAuthenticatedOrReadOnly]

class DogQuestionnaireNutritionAPIView(APIView):
    """
    POST endpoint used by quiz.
    """

    # permission_classes = [IsAuthenticatedOrReadOnly]  # optional

    def post(self, request, *args, **kwargs):
        serializer = DogQuestionnaireSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        plan = serializer.get_plan()
        return Response(plan, status=status.HTTP_200_OK)