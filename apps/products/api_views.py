from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.viewsets import ModelViewSet
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView, ListAPIView, CreateAPIView, RetrieveAPIView, UpdateAPIView
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import filters, status
from django_filters.rest_framework import DjangoFilterBackend, FilterSet, NumberFilter
from rest_framework.pagination import PageNumberPagination
from django.contrib.postgres.search import SearchVector, SearchRank, SearchQuery
from django.db.models import Q, Min, F, Value, ExpressionWrapper, FloatField
from django.db.models.functions import Greatest, Now, Extract
from django.db.models import Case, When, IntegerField
from django.contrib.postgres.search import TrigramSimilarity, TrigramDistance

from .models import Product, Category, ProductImage, Favorite, ProductReview
from .serializers import ProductImageSerializer, ProductListSerializer, CategorySerializer, CategoryCreateUpdateSerializer, ProductCreateSerializer, AdminProductDetailSerializer, ProductUpdateSerializer, ProductDetailSerializer, ProductReviewSerializer
from utils.storage.cos_helper import cos_helper
import json
import logging
from rest_framework.parsers import MultiPartParser, FormParser
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from PIL import Image
from ..orders.models import CartItem, Order
import requests

# from django.db.models import Q
# from rest_framework.permissions import IsAuthenticatedOrReadOnly
# from rest_framework.authentication import TokenAuthentication, SessionAuthentication
from apps.essentials.utils import update_recommendation #update_recommendation_score, add_recommendation_action
from apps.essentials.models import Recommendation

logger = logging.getLogger(__name__)

# Category
class CategoryViewSet(ModelViewSet):
    queryset = Category.objects.all()
    permission_classes = [IsAdminUser] # Only admin can create Categories
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return CategoryCreateUpdateSerializer
        return CategorySerializer

class CategoryListCreateView(ListCreateAPIView):
    queryset = Category.objects.all()
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CategoryCreateUpdateSerializer
        return CategorySerializer

class CategoryDetailView(RetrieveUpdateDestroyAPIView):
    queryset = Category.objects.all()
    permission_classes = [IsAdminUser] # Only admin can create Categories
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return CategoryCreateUpdateSerializer
        return CategorySerializer

class OptionalPagination(PageNumberPagination):
    page_size_query_param = 'page_size'
    page_query_param = 'page_num'
    page_size = 20
    max_page_size = 50

    def paginate_queryset(self, queryset, request, view=None):
        # Always paginate, even if no page query param is provided
        return super().paginate_queryset(queryset, request, view)

    def get_paginated_response(self, data):
        return Response({
            'total_products': self.page.paginator.count,
            'products': data,
            'pagination': {
                'curr_page': self.page.number,
                'page_size': self.page.paginator.per_page,
                'total_pages': self.page.paginator.num_pages,
                'has_next': self.page.has_next(),
                'has_previous': self.page.has_previous(),
                'next_page': self.page.next_page_number() if self.page.has_next() else None,
                'previous_page': self.page.previous_page_number() if self.page.has_previous() else None,
            }
        })
    
class ProductFilter(FilterSet):
    min_price = NumberFilter(field_name="variants__price", lookup_expr="gte")
    max_price = NumberFilter(field_name="variants__price", lookup_expr="lte")

    class Meta:
        model = Product
        fields = ["category", "min_price", "max_price"]
    

class ProductListView(ListAPIView):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductListSerializer
    pagination_class = OptionalPagination
    # filter_backends = [filters.SearchFilter, filters.OrderingFilter, DjangoFilterBackend]
    filter_backends = [filters.OrderingFilter, DjangoFilterBackend]
    search_fields = ["name", "description"]
    ordering_fields = ["price", "name", "created_at"]

    def get_queryset(self):
        request = self.request
        user = request.user
        queryset = Product.objects.filter(is_active=True)

        # --- Stock filter: Only show products with at least one variant in stock ---
        # (Can be overridden with ?show_out_of_stock=1)
        show_out_of_stock = request.query_params.get("show_out_of_stock")
        if not (show_out_of_stock and show_out_of_stock.lower() in ("1", "true", "yes")):
            queryset = queryset.filter(variants__stock_quantity__gt=0).distinct()

        # --- Favorite filter ---
        favorite_only = request.query_params.get("favorite_only")
        if favorite_only and favorite_only.lower() in ("1", "true", "yes"):
            if not user.is_authenticated:
                queryset = queryset.none()
            else:
                fav_ids = Favorite.objects.filter(
                    user=user,
                ).values_list("product_id", flat=True)
                queryset = queryset.filter(id__in=fav_ids)

        # --- Filtering ---
        min_price = request.query_params.get("min_price")
        max_price = request.query_params.get("max_price")
        category = request.query_params.get("type")

        if category and category.lower() != "all":
            category_list = [c.strip() for c in category.split(",")]
            queryset = queryset.filter(category__key__in=category_list)

        # Apply numeric price filters early so subsequent annotations
        # (fuzzy/relevance ordering) operate only on in-range products.
        # When both min and max are present we must ensure the same
        # variant satisfies both bounds (avoid passing via different variants).
        # IMPORTANT: Only consider variants with stock > 0 for price filtering
        self.min_price_filter = None
        self.max_price_filter = None
        min_price_value = None
        max_price_value = None

        if min_price and min_price.lower() != "any":
            try:
                min_price_value = float(min_price)
                self.min_price_filter = min_price_value
            except (ValueError, TypeError):
                min_price_value = None

        if max_price and max_price.lower() != "any":
            try:
                max_price_value = float(max_price)
                self.max_price_filter = max_price_value
            except (ValueError, TypeError):
                max_price_value = None

        # Build stock filter for price queries
        stock_filter = Q(variants__stock_quantity__gt=0)

        # If both bounds exist, annotate products with the min variant price
        # among variants that fall within the range AND have stock
        if min_price_value is not None and max_price_value is not None:
            queryset = queryset.annotate(
                min_variant_price=Min(
                    "variants__price",
                    filter=Q(variants__price__gte=min_price_value) & Q(variants__price__lte=max_price_value) & stock_filter,
                )
            ).filter(min_variant_price__gte=min_price_value, min_variant_price__lte=max_price_value)
        else:
            if min_price_value is not None:
                queryset = queryset.filter(variants__price__gte=min_price_value, variants__stock_quantity__gt=0).distinct()
            if max_price_value is not None:
                queryset = queryset.filter(variants__price__lte=max_price_value, variants__stock_quantity__gt=0).distinct()

        # --- Sorting logic ---
        sort_field = request.query_params.get("sort_by", "relevance")
        sort_order = request.query_params.get("sort_order", "desc")

        # --- Search mode toggle ---
        # FE can send:
        #   ?search_mode=fuzzy
        #   ?search_mode=strict   (default)
        # or:
        #   ?fuzzy=1 / ?fuzzy=0
        raw_mode = (request.query_params.get("search_mode") or "").strip().lower()
        raw_fuzzy = (request.query_params.get("fuzzy") or "").strip().lower()

        # if fuzzy=0/false/no -> strict
        # else if search_mode=strict -> strict
        is_fuzzy = False # default to strict
        if raw_fuzzy in ("0", "false", "no", "off"):
            is_fuzzy = False
        elif raw_mode in ("strict", "rigid", "exact"):
            is_fuzzy = False
        elif raw_mode in ("fuzzy", "typo", "smart"):
            is_fuzzy = True

        # --- Search query ---
        search_query = (
            request.query_params.get("search")
            or request.query_params.get("keyword")
            or request.query_params.get("q")
        )

        if search_query and str(search_query).lower() != "any":
            clean_query = str(search_query).strip().strip('"').lower()

            if len(clean_query) <= 0:
                return queryset.none()

            if len(clean_query) == 1:
                ch = clean_query
                vector_name = SearchVector("name", weight="A", config="simple")
                prefix_query = SearchQuery(f"{ch}:*", search_type="raw", config="simple")

                qs = queryset.annotate(
                    rank=SearchRank(vector_name, prefix_query)
                ).filter(rank__gt=0).order_by("-rank", "-created_at", "id")

                return qs

            # ============================================================
            # STRICT MODE: name-only AND-match for ALL typed words
            # Example: "Ayam Mentah" -> name contains "ayam" AND "mentah"
            # ============================================================
            if not is_fuzzy:
                tokens = [t.strip() for t in clean_query.split() if t.strip()]
                tokens = [t for t in tokens if len(t) > 1]

                if not tokens:
                    return queryset.none()

                strict_q = Q()
                for t in tokens:
                    strict_q &= Q(name__icontains=t)

                queryset = queryset.filter(strict_q).distinct()

                # strict default ordering will be applied later if no explicit sort
                # (removed the order_by here to allow price/name/created_at sorting to work)

            # ============================================================
            # FUZZY MODE: your existing FTS + trigram pipeline (unchanged)
            # ============================================================
            else:
                vector = (
                    SearchVector("name", weight="A") +
                    SearchVector("description", weight="B")
                )
                query = SearchQuery(clean_query, search_type="websearch")

                # Stage A: safe matches (partial supported via contains/prefix boosts)
                queryset_a = queryset.annotate(
                    rank=SearchRank(vector, query),
                    trigram_name=TrigramSimilarity("name", clean_query),
                    trigram_desc=TrigramSimilarity("description", clean_query),
                ).annotate(
                    trigram=Greatest(F("trigram_name"), F("trigram_desc")),
                    name_contains=Case(
                        When(name__icontains=clean_query, then=Value(1)),
                        default=Value(0),
                        output_field=IntegerField(),
                    ),
                    name_prefix=Case(
                        When(name__istartswith=clean_query, then=Value(1)),
                        default=Value(0),
                        output_field=IntegerField(),
                    ),
                ).annotate(
                    combined_score=(
                        F("rank") * Value(0.55) +
                        F("trigram") * Value(0.35) +
                        F("name_contains") * Value(0.20) +
                        F("name_prefix") * Value(0.25)
                    )
                )

                if len(clean_query) <= 3:
                    queryset_a = queryset_a.filter(
                        Q(name_contains=1) | Q(name_prefix=1) | Q(trigram_name__gte=0.20) | Q(rank__gte=0.08)
                    )
                elif len(clean_query) <= 5:
                    queryset_a = queryset_a.filter(
                        Q(name_contains=1) | Q(name_prefix=1) | Q(trigram_name__gte=0.12) | Q(rank__gte=0.05)
                    )
                else:
                    queryset_a = queryset_a.filter(
                        Q(rank__gt=0) | Q(trigram__gt=0)
                    ).filter(
                        Q(rank__gte=0.02) | Q(trigram__gte=0.08)
                    )

                queryset_a = queryset_a.order_by("-combined_score", "id")

                if queryset_a.exists():
                    queryset = queryset_a
                else:
                    # Stage B: typo rescue mode (only when Stage A is empty)
                    queryset_b = queryset.annotate(
                        trigram_name=TrigramSimilarity("name", clean_query),
                        trigram_desc=TrigramSimilarity("description", clean_query),
                    ).annotate(
                        trigram=Greatest(F("trigram_name"), F("trigram_desc")),
                    )

                    if len(clean_query) <= 4:
                        min_tri = 0.18
                    elif len(clean_query) <= 7:
                        min_tri = 0.12
                    else:
                        min_tri = 0.08

                    queryset_b = queryset_b.filter(
                        Q(trigram_name__gte=min_tri) | Q(trigram__gte=min_tri)
                    ).order_by("-trigram", "id")

                    queryset = queryset_b

        # --- Apply sorting (name, created_at, or default) ---
        # Skip if: (1) fuzzy search was used (has combined_score ordering), or (2) price sort will be applied next
        if not (search_query and str(search_query).lower() != "any" and is_fuzzy):
            if sort_field == "price":
                pass  # Will be handled in the next block
            elif sort_field in ["name", "created_at"]:
                order_prefix = "-" if sort_order == "desc" else ""
                queryset = queryset.order_by(f"{order_prefix}{sort_field}", "id")
            else:
                # Default ordering for relevance or unrecognized sort fields
                queryset = queryset.order_by("-created_at", "id")

        # --- Price sorting (works with or without search) ---
        if sort_field == "price":
            # Set default values if not set above
            min_price_value = float(min_price) if min_price and min_price.lower() != "any" else 0
            max_price_value = float(max_price) if max_price and max_price.lower() != "any" else 999999999

            # Annotate only with variants in the price range AND with stock > 0
            queryset = queryset.annotate(
                min_variant_price=Min(
                    "variants__price",
                    filter=Q(variants__price__gte=min_price_value) & Q(variants__price__lte=max_price_value) & Q(variants__stock_quantity__gt=0)
                )
            ).filter(
                min_variant_price__gte=min_price_value,
                min_variant_price__lte=max_price_value
            )

            order_prefix = "" if sort_order == "asc" else "-"
            queryset = queryset.order_by(f"{order_prefix}min_variant_price", "id")

        # --- Personalized reordering (only if relevance sort and no filters) ---
        enable_recommendation = (
            user.is_authenticated
            and sort_field == "relevance"
            and not any([min_price, max_price, category])
        )
        if enable_recommendation:
            # age_seconds = extract(epoch from now() - updated_at)
            age_seconds = Extract(Now() - F("updated_at"), "epoch")

            # age_days = age_seconds / 86400.0  (wrap to FloatField)
            age_days = ExpressionWrapper(age_seconds / Value(86400.0), output_field=FloatField())

            recs = (
                Recommendation.objects.filter(user=user)
                .annotate(age_days=age_days)
                .annotate(
                    weighted_score=ExpressionWrapper(
                        F("score") * Value(0.8) + (Value(1.0) / (Value(1.0) + F("age_days"))) * Value(0.2),
                        output_field=FloatField(),
                    )
                )
                .order_by("-weighted_score")
            )
            recommended_ids = [r.product_id for r in recs]

            if recommended_ids:
                # Keep it as a queryset, not list!
                preserved_order = Case(
                    *[When(id=pid, then=pos) for pos, pid in enumerate(recommended_ids)],
                    default=len(recommended_ids),
                    output_field=IntegerField(),
                )
                queryset = queryset.order_by(preserved_order)

        return queryset

    def list(self, request, *args, **kwargs):
        user = request.user
        queryset = self.filter_queryset(self.get_queryset())

        page = self.paginate_queryset(queryset)
        items = page if page is not None else queryset

        # track search only for returned items
        search_query = (
            request.query_params.get("keyword")
            or request.query_params.get("search")
            or request.query_params.get("q")
        )
        if user.is_authenticated and search_query and str(search_query).lower() != "any":
            for product in items:
                update_recommendation(user, product, "search")

        # favorite ids
        favorite_product_ids = set()
        if user.is_authenticated:
            favorite_product_ids = set(
                Favorite.objects.filter(user=user).values_list("product_id", flat=True)
            )

        serializer_context = self.get_serializer_context()
        serializer_context["min_price_filter"] = getattr(self, "min_price_filter", None)
        serializer_context["max_price_filter"] = getattr(self, "max_price_filter", None)
        serializer_context["favorite_product_ids"] = favorite_product_ids

        serializer = self.get_serializer(items, many=True, context=serializer_context)

        # --- DEBUG: include search scores in response when debug_scores=1 ---
        debug_scores = request.query_params.get("debug_scores")
        if debug_scores and debug_scores.lower() in ("1", "true", "yes"):
            products_data = []
            for obj, data in zip(items, serializer.data):
                d = dict(data)
                d["_debug"] = {
                    "rank": float(getattr(obj, "rank", 0) or 0),
                    "trigram": float(getattr(obj, "trigram", 0) or 0),
                    "combined_score": float(getattr(obj, "combined_score", 0) or 0),
                    "name_contains": int(getattr(obj, "name_contains", 0) or 0),
                    "name_prefix": int(getattr(obj, "name_prefix", 0) or 0),
                }
                products_data.append(d)

            if page is not None:
                return self.get_paginated_response(products_data)

            return Response(
                {"total_products": queryset.count(), "products": products_data},
                status=status.HTTP_200_OK,
            )

        # normal response (no debug)
        if page is not None:
            return self.get_paginated_response(serializer.data)

        return Response(
            {"total_products": queryset.count(), "products": serializer.data},
            status=status.HTTP_200_OK,
        )

class AdminProductSearchView(ListAPIView):
    serializer_class = ProductListSerializer
    pagination_class = OptionalPagination
    request: Request

    def get_queryset(self):
        queryset = Product.objects.all()
        keyword = self.request.query_params.get("keyword")
        status = self.request.query_params.get("status")
        print("Admin Product Search ", "status:", status)
        if keyword and keyword.lower() != "any":
            queryset = queryset.filter(
                Q(id__iexact=keyword) | Q(name__icontains=keyword)
            )

        if status == "active":
            queryset = queryset.filter(is_active=True)
        elif status == "inactive":
            queryset = queryset.filter(is_active=False)
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        if not queryset.exists():
            return Response(
                {"total_products": 0, "products": []},
                status=status.HTTP_200_OK
            )

        # Get serializer context
        serializer_context = self.get_serializer_context()

        # Always try pagination first
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True, context=serializer_context)
            return self.get_paginated_response(serializer.data)

        # Only return all if pagination is explicitly disabled
        serializer = self.get_serializer(queryset, many=True, context=serializer_context)
        return Response({"total_products": queryset.count(),"products": serializer.data}, status=status.HTTP_200_OK)

class AdminProductCreateView(CreateAPIView):
    permission_classes = [IsAdminUser] 
    queryset = Product.objects.all()
    serializer_class = ProductCreateSerializer
    parser_classes = [MultiPartParser, FormParser]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.logger = logging.getLogger(__name__)

    def perform_create(self, serializer):
        # Parse variants from form data (if submitted as JSON string)
        raw_variants = self.request.data.get("variants", "[]")
        if isinstance(raw_variants, str):
            try:
                variants = json.loads(raw_variants)
                serializer.validated_data["variants"] = variants
                self.logger.debug(f"Parsed {len(variants)} variants from JSON string")
            except json.JSONDecodeError:
                self.logger.warning("Invalid JSON format in variants field")
                raise ValidationError({"variants": "Invalid JSON format"})
        
        # Parse is_active from form data if it's a string
        raw_is_active = self.request.data.get("is_active")
        if raw_is_active is not None:
            if isinstance(raw_is_active, str):
                # Convert string boolean to actual boolean
                if raw_is_active.lower() in ('true', '1', 'yes', 'on'):
                    serializer.validated_data["is_active"] = True
                elif raw_is_active.lower() in ('false', '0', 'no', 'off'):
                    serializer.validated_data["is_active"] = False
                else:
                    raise ValidationError({"is_active": "Invalid boolean value"})
            else:
                serializer.validated_data["is_active"] = bool(raw_is_active)
            self.logger.debug(f"Parsed is_active: {serializer.validated_data.get('is_active')}")
        
        uploaded_file_keys = [] 
        try:
            with transaction.atomic():
                # Create product with variants (validation handled by serializer)
                product = serializer.save()
                self.logger.info(f"Successfully created product: {product.id}")
                self.logger.info(f"Product is_active status: {product.is_active}")
                
                # Handle image uploads using the serializer method
                images = self.request.FILES.getlist("images")
                if not images:
                    return Response({"error": {"message": "At least one image is required"}}, status=status.HTTP_400_BAD_REQUEST)
                if images:
                    created_images, file_keys = serializer.validate_and_create_images(product, images)
                    uploaded_file_keys = file_keys 
                    self.logger.info(f"Successfully uploaded {len(created_images)} images for product {product.id}")
                
                self.logger.info(f"Product creation completed successfully: {product.id}")
                return product
                
        except ValidationError:
            if uploaded_file_keys:
                self.logger.info(f"Cleaning up {len(uploaded_file_keys)} uploaded files due to validation error")
                cos_helper.cleanup_uploaded_files(uploaded_file_keys)
            self.logger.warning(f"Validation error during product creation")
            raise
        except Exception as e:
            # Clean up uploaded files if database transaction fails
            if uploaded_file_keys:
                self.logger.info(f"Cleaning up {len(uploaded_file_keys)} uploaded files due to unexpected error")
                cos_helper.cleanup_uploaded_files(uploaded_file_keys)
            # Wrap unexpected errors
            self.logger.error(f"Unexpected error during product creation: {str(e)}")
            raise ValidationError({"error": "An unexpected error occurred during product creation"}) from e

class ProductDummyCreateView(CreateAPIView):
    permission_classes = [IsAdminUser] # Only admin can create products
    queryset = Product.objects.all()
    serializer_class = ProductCreateSerializer
    def create(self, request, *args, **kwargs):
        if isinstance(request.data, list):
            serializer = self.get_serializer(data=request.data, many=True)
            serializer.is_valid(raise_exception=True)
            self.perform_bulk_create(serializer)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return super().create(request, *args, **kwargs)

    def perform_bulk_create(self, serializer):
        serializer.save()

class ProductDetailsRetrieveView(APIView):
    """Retrieve a product with extra information"""

    def get(self, request, pk):
        product = get_object_or_404(Product, pk=pk)

        # Track view only for non-admin paths
        if request.user.is_authenticated and not request.path.startswith("/api/v1/admin/"):
            update_recommendation(request.user, product, "view")

        favorite_product_ids = set()
        if request.user.is_authenticated:
            favorite_product_ids = set(
                Favorite.objects.filter(user=request.user).values_list("product_id", flat=True)
            )

        serializer_class = (
            AdminProductDetailSerializer
            if request.path.startswith("/api/v1/admin/")
            else ProductDetailSerializer
        )

        product_seri = serializer_class(
            product,
            context={
                "request": request,
                "favorite_product_ids": favorite_product_ids,
                "min_price_filter": None,
                "max_price_filter": None,
            },
        )
        product_details = product_seri.data

        return Response({"details": product_details}, status=status.HTTP_200_OK)

class ProductRetrieveView(RetrieveAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductDetailSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        user = request.user
        if user.is_authenticated:
            update_recommendation(user, instance, "view")
        serializer = self.get_serializer(instance)
        return Response(serializer.data, status=status.HTTP_200_OK)

class AdminProductUpdateView(UpdateAPIView):
    permission_classes = [IsAdminUser]
    queryset = Product.objects.all()
    serializer_class = ProductUpdateSerializer

class AdminProductDeleteView(APIView):
    permission_classes = [IsAdminUser] # Only admin can create products
    def post(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
            if product.is_active:
                product.is_active = False
            else:
                product.is_active = True
            product.save()
            return Response({"message": "Product deleted successfully"}, status=status.HTTP_200_OK)
        except Product.DoesNotExist:
            return Response({"error": {"message": "Product not found"}}, status=status.HTTP_404_NOT_FOUND)
        
class AdminProductAddorUpdateImage(APIView):
    def post(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response(
                {"error": {"message": "Product not found"}},
                status=status.HTTP_404_NOT_FOUND
            )

        if product.images.count() >= 5:
            return Response(
                {"error": {"message": "Maximum of 5 images allowed per product"}},
                status=status.HTTP_400_BAD_REQUEST
            )

        img = request.FILES.get("image")
        if not img:
            return Response(
                {"error": {"message": "No image file provided"}},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            upload_result = cos_helper.upload_single_image(img, product_name=product.name)
            if isinstance(upload_result, tuple):
                key, url = upload_result
            else:
                key, url = None, upload_result
        except Exception as e:
            logger.error("Error uploading to COS")
            return Response(
                {"error": {"message": "Failed to upload image to storage"}},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        width, height = None, None
        try:
            pil_img = Image.open(img)
            width, height = pil_img.size
            logger.debug(f"Local image dimensions for {img.name}: {width}x{height}")
        except Exception as local_err:
            try:
                image_info_url = f"{url}?imageInfo" if "?" not in url else f"{url}&imageInfo"
                resp = requests.get(image_info_url, timeout=5)
                if resp.status_code == 200:
                    info = resp.json()
                    width = info.get("width")
                    height = info.get("height")
                    logger.debug(f"Fetched imageInfo dimensions for {img.name}: {width}x{height}")
                else:
                    logger.warning(f"imageInfo request failed (status {resp.status_code})")
            except Exception as remote_err:
                logger.warning("Could not determine image dimensions via remote imageInfo")

        # 6️⃣ Save to database
        try:
            image_obj = ProductImage.objects.create(
                product=product,
                image_url=url,
                width=width,
                height=height,
                alt_text=f"{product.name} Image",
                is_cover=False
            )
        except Exception as db_err:
            logger.error("Error saving image record")
            if key:
                cos_helper.cleanup_uploaded_files([key])
            return Response(
                {"error": {"message": "Failed to save image record"}},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        serialized = ProductImageSerializer(image_obj)

        return Response(
            {
                "image": serialized.data,
                "message": "Image successfully uploaded"
            },
            status=status.HTTP_201_CREATED
        )
    
class ProductUpdateImageCover(APIView):
    def post(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({"error": {"message": "Product not found"}}, status=status.HTTP_404_NOT_FOUND)
        product.images.update(is_cover=False)
        # Set the new cover image
        cover_image_id = request.data.get("cover_image_id")
        if cover_image_id:
            try:
                cover_image = product.images.get(id=cover_image_id)
                cover_image.is_cover = True
                cover_image.save()
            except ProductImage.DoesNotExist:
                return Response({"error": {"message": "Cover image not found"}}, status=status.HTTP_404_NOT_FOUND)

        return Response({"message": "Cover image updated successfully"}, status=status.HTTP_200_OK)

class AdminProductDeleteImage(APIView):
    def post(self, request, pk):
        try:
            product = Product.objects.get(pk=pk)
        except Product.DoesNotExist:
            return Response({"error": {"message": "Product not found"}}, status=status.HTTP_404_NOT_FOUND)
        
        remove_image_id = request.data.get("image_id")
        if not remove_image_id:
            return Response({"error": {"message": "Image ID is required for removal"}}, status=status.HTTP_400_BAD_REQUEST)

        try:
            remove_image = product.images.get(id=remove_image_id)
        except ProductImage.DoesNotExist:
            return Response(
                {"error": {"message": "Image not found"}}, 
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            if remove_image.is_cover:
                new_cover_image_id = request.data.get("new_cover_image_id")
                if not new_cover_image_id:
                    return Response(
                        {"error": {"message": "New cover image ID is required when removing the current cover image"}}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                try:
                    new_cover_image = product.images.get(id=new_cover_image_id)
                    new_cover_image.is_cover = True
                    new_cover_image.save()
                except ProductImage.DoesNotExist:
                    return Response(
                        {"error": {"message": "New cover image not found or does not belong to this product"}}, 
                        status=status.HTTP_404_NOT_FOUND
                    )

            # Extract the COS key from the image URL for cleanup
            remove_image_key = cos_helper._extract_key_from_url(remove_image.image_url)
            
            # Delete the image from database
            remove_image.delete()
            
            # Clean up the file from COS storage
            if remove_image_key:
                try:
                    cos_helper.cleanup_uploaded_files([remove_image_key])
                except Exception as e:
                    logger.warning("Failed to delete image from storage")

            return Response(
                {
                    "status": "success",
                    "message": "Image deleted successfully"
                }, 
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            return Response(
                {"error": {"message": f"An unexpected error occurred: {str(e)}"}}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
class FavoriteListView(ListAPIView):
    """
    GET /api/v1/product/favorites
    List all favorite products of the current user.
    """
    serializer_class = ProductListSerializer
    pagination_class = OptionalPagination
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        fav_ids = Favorite.objects.filter(
            user=user,
        ).values_list("product_id", flat=True)
        return Product.objects.filter(
            id__in=fav_ids,
        )

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        user = self.request.user
        favorite_product_ids = set(
            Favorite.objects.filter(
                user=user,
            ).values_list("product_id", flat=True)
        )
        ctx["favorite_product_ids"] = favorite_product_ids
        return ctx

class FavoriteProductIDsView(APIView):
    """
    GET /api/v1/product/favorites/ids
    Return a list of product IDs saved as favorites by the current user.
    Returns an empty array if no favorites are found.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        user = request.user
        product_ids = list(
            Favorite.objects.filter(user=user)
            .values_list("product_id", flat=True)
        )
        return Response({"product_ids": product_ids}, status=status.HTTP_200_OK)

class FavoriteToggleView(APIView):
    """
    POST   /api/v1/product/favorites/update-favorite   -> favorite
    DELETE /api/v1/product/favorites/update-favorite   -> unfavorite
    """
    permission_classes = [IsAuthenticated]

    def get_product_id(self):
        product_id = self.request.data.get("product_id")
        if not product_id:
            raise ValidationError({"error": "product_id query parameter is required"})
        return product_id

    def post(self, request, *args, **kwargs):
        type = request.data.get("type", "add")
        user = request.user

        if type == "add":
            product_id = self.get_product_id()

            try:
                product = Product.objects.get(pk=product_id, is_active=True)
            except Product.DoesNotExist:
                return Response(
                    {"error": {"message": "Product not found"}},
                    status=status.HTTP_404_NOT_FOUND,
                )

            favorite, created = Favorite.objects.get_or_create(
                user=user,
                product=product,
            )

            if created:
                update_recommendation(user, product, "favorite")

            return Response(
                {
                    "status": "favorited",
                    "product_id": product.id,
                    "created": created,
                },
                status=status.HTTP_200_OK,
            )
        elif type == "remove":
            product_id = request.data.get("product_id")

            if isinstance(product_id, str):
                return self._delete_one(user, product_id)

            if isinstance(product_id, list):
                results = []
                for pid in product_id:
                    result = self._delete_one(user, pid, return_response=False)
                    results.append(result)
                return Response({"results": results}, status=status.HTTP_200_OK)

            return Response(
                {"error": {"message": "Invalid product_id format"}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        else:
            return Response(
                {"error": {"message": "Invalid type parameter"}},
                status=status.HTTP_400_BAD_REQUEST,
            )

    def _delete_one(self, user, product_id, return_response=True):
        try:
            product = Product.objects.get(pk=product_id, is_active=True)
        except Product.DoesNotExist:
            data = {"product_id": product_id, "status": "product_not_found"}
            return Response(data, 404) if return_response else data

        try:
            fav = Favorite.objects.get(user=user, product_id=product_id)
            fav.delete()
            update_recommendation(user, product, "unfavorite")
            data = {"product_id": product_id, "status": "unfavorited"}
        except Favorite.DoesNotExist:
            update_recommendation(user, product, "unfavorite")
            data = {"product_id": product_id, "status": "not_favorited"}

        return Response(data, 200) if return_response else data
    
class ProductReviewListView(APIView):
    """Get all reviews for a product with pagination"""
    
    def get(self, request, product_id):
        """Get paginated reviews for a product"""
        product = get_object_or_404(Product, id=product_id)
        reviews = ProductReview.objects.filter(product=product).order_by('-created_at')
        
        paginator = PageNumberPagination()
        paginator.page_size = 5
        paginator.page_query_param = 'page_num'
        
        paginated_reviews = paginator.paginate_queryset(reviews, request)
        serializer = ProductReviewSerializer(paginated_reviews, many=True)
        
        return Response({
            'product_id': product_id,
            'product_name': product.name,
            'review_rating': product.review_rating,
            'total_reviews': reviews.count(),
            'pagination': {
                'current_page': paginator.page.number if paginated_reviews else 1,
                'page_size': paginator.page_size,
                'total_pages': paginator.page.paginator.num_pages if paginated_reviews else 1,
                'has_next': paginator.page.has_next() if paginated_reviews else False,
                'has_previous': paginator.page.has_previous() if paginated_reviews else False,
                'next_page': paginator.page.next_page_number() if paginated_reviews and paginator.page.has_next() else None,
                'previous_page': paginator.page.previous_page_number() if paginated_reviews and paginator.page.has_previous() else None,
            },
            'reviews': serializer.data
        })

class ProductReviewCreateView(APIView):
    """Create a new review for a product"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Create a new product review"""
        
        rating_data = request.data.get('rating')
        reviewer_name = request.data.get('reviewer_name', request.user.full_name)
        reviewer_email = request.data.get('reviewer_email', request.user.email)

        if not rating_data:
            return Response(
                {'error': 'Rating data is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Single Review
        if isinstance(rating_data, dict):
            cart_id = rating_data.get('cart_item_id')

            if not cart_id:
                return Response(
                    {'error': 'Order ID is required to verify purchase'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            cart_item = get_object_or_404(CartItem, id=cart_id)
            product = get_object_or_404(Product, id=rating_data.get('product_id'))
            rating = rating_data.get('stars')
            comment = rating_data.get('comment', '')
            if not rating or not (1 <= int(rating) <= 5):
                return Response(
                    {'error': 'Rating must be between 1 and 5'}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            review = ProductReview.objects.create(
                product=product,
                reviewer_name=reviewer_name,
                reviewer_email=reviewer_email,
                rating=rating,
                comment=comment
            )

            cart_item.set_is_reviewed(True)

            # Update related orders: mark is_all_reviewed if all items in the order's cart are reviewed
            cart = getattr(cart_item, 'cart', None)
            if cart is not None:
                for order in cart.orders.all():
                    try:
                        all_reviewed = all(i.is_reviewed for i in order.cart.items.all())
                    except Exception:
                        all_reviewed = False
                    if order.is_all_reviewed != all_reviewed:
                        order.is_all_reviewed = all_reviewed
                        order.save(update_fields=['is_all_reviewed'])

            serializer = ProductReviewSerializer(review)
            product.update_review_rating()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        # Multiple Reviews
        elif isinstance(rating_data, list):
            created_reviews = []
            for item in rating_data:
                cart_id = item.get('cart_item_id')

                if not cart_id:
                    return Response(
                        {'error': 'Order ID is required to verify purchase'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                item_rating = item.get('stars')
                if not item_rating or not (1 <= int(item_rating) <= 5):
                    continue
                cart_item = get_object_or_404(CartItem, id=cart_id)
                product = get_object_or_404(Product, id=item.get('product_id'))

                review = ProductReview.objects.create(
                    product=product,
                    reviewer_name=reviewer_name,
                    reviewer_email=reviewer_email,
                    rating=item_rating,
                    comment=item.get('comment', '')
                )
                created_reviews.append(review)
                product.update_review_rating()
                cart_item.set_is_reviewed(True)

                # Update related orders for this cart_item
                cart = getattr(cart_item, 'cart', None)
                if cart is not None:
                    for order in cart.orders.all():
                        try:
                            all_reviewed = all(i.is_reviewed for i in order.cart.items.all())
                        except Exception:
                            all_reviewed = False
                        if order.is_all_reviewed != all_reviewed:
                            order.is_all_reviewed = all_reviewed
                            order.save(update_fields=['is_all_reviewed'])
            
            serializer = ProductReviewSerializer(created_reviews, many=True)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            return Response(
                {'error': 'Invalid rating format'},
                status=status.HTTP_400_BAD_REQUEST
            )

class ProductReviewDeleteView(APIView):
    """Delete a specific review"""
    permission_classes = [IsAuthenticated]
    
    def get_object(self, review_id):
        return get_object_or_404(ProductReview, id=review_id)

    def post(self, request, review_id):
        """Delete a review"""
        review = self.get_object(review_id)
        product_id = review.product.id
        product = get_object_or_404(Product, id=product_id)
        review.delete()
        product.update_review_rating()
        
        return Response({
            'message': 'Review deleted successfully',
            'product_id': product_id
        }, status=status.HTTP_204_NO_CONTENT)