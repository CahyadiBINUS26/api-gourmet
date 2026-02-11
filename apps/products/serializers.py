import requests
from rest_framework import serializers
from .models import Product, ProductImage, ProductReview, ProductVariant, Category, Favorite
import re
from utils.get_base_url import get_base_url
from utils.api.raise_error import raise_error
from utils.storage.cos_helper import cos_helper
from PIL import Image
import logging
from apps.essentials.utils import (
    get_similar_products,
    get_personalized_recommended_products,
    get_global_top_recommended_products,
    get_fallback_newest_products,
)
from .utils import format_short_price

logger = logging.getLogger(__name__)

class CategorySerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='name')

    class Meta:
        model = Category
        fields = ["id", "category_name"]

class CategoryCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["name", "description"]

# --- Product Images ---
class ProductImageSerializer(serializers.ModelSerializer):
    id = serializers.CharField(required=False)
    class Meta:
        model = ProductImage
        exclude = ["uploaded_at", "product"]


# --- Product Variants ---
class ProductVariantSerializer(serializers.ModelSerializer):
    price = serializers.FloatField()
    weight = serializers.FloatField()

    class Meta:
        model = ProductVariant
        exclude = ["created_at", "updated_at", "product"]

    def to_representation(self, instance):
        """Custom representation to add priority field for matching variants"""
        data = super().to_representation(instance)

        # Get price filter context from parent serializer
        context = self.context
        min_price = context.get('min_price_filter')
        max_price = context.get('max_price_filter')

        # Priority calculation:
        # - Stock availability (highest priority)
        # - Price filter match
        priority = 0
        
        # Priority 3: Has stock (most important)
        has_stock = instance.stock_quantity > 0
        
        # Priority 2: Matches price filter
        matches_price_filter = True
        if min_price or max_price:
            price = float(instance.price)
            if min_price and price < float(min_price):
                matches_price_filter = False
            if max_price and price > float(max_price):
                matches_price_filter = False

        # Combined priority scoring
        if has_stock and matches_price_filter:
            priority = 3  # Best: in stock and matches filter
        elif has_stock:
            priority = 2  # Good: in stock but doesn't match filter
        elif matches_price_filter:
            priority = 1  # Okay: matches filter but out of stock
        else:
            priority = 0  # Worst: out of stock and doesn't match filter

        data['_priority'] = priority
        return data

# --- Products List (Search) ---
class ProductListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    cover_image = serializers.SerializerMethodField()
    variants = serializers.SerializerMethodField()
    url = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()

    class Meta:
        model = Product
        exclude = ["created_at", "updated_at", "description", ]

    def get_cover_image(self, obj):
        cover = obj.images.filter(is_cover=True).first()
        return ProductImageSerializer(cover).data if cover else None

    def get_variants(self, obj):
        """Get variants sorted by priority (matching price filters first)"""
        variants = obj.variants

        # Serialize variants with context for priority calculation
        serialized_variants = ProductVariantSerializer(
            variants, many=True, context=self.context
        ).data

        # Sort by priority (matching variants first) then by price
        def sort_key(variant):
            return (-variant.get('_priority', 0), float(variant.get('price', 0)))

        sorted_variants = sorted(serialized_variants, key=sort_key)

        # Remove the internal _priority field from response
        for variant in sorted_variants:
            variant.pop('_priority', None)

        return sorted_variants

    def get_status(self, obj):
        if obj.is_active and obj.variants.exists():
            return "publish"
        return "draft"

    def get_url(self, obj):
        request = self.context.get('request')
        if not request:
            return raise_error(400, "Request context cannot be Null")
        api_path = request.path
        is_admin_page = api_path.startswith("/api/v1/admin/")
        base_url = get_base_url(is_admin_page)

        if is_admin_page:
            return f"{base_url}/dashboard/products/{obj.id}"

        clean_name = re.sub(r'[^a-zA-Z0-9\s-]', '', obj.name)
        clean_name = re.sub(r'\s+', '-', clean_name.strip()).lower()

        return f"{base_url}/product/details/{clean_name}-{obj.id}"
    
    def get_is_favorite(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False

        favorite_ids = self.context.get("favorite_product_ids")
        if favorite_ids is not None:
            return obj.id in favorite_ids

        # Fallback (should rarely be used)
        return Favorite.objects.filter(
            user=request.user,
            product=obj,
            # is_active=True,
        ).exists()
    
class SimilarProductSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    cover_image = serializers.SerializerMethodField()
    url = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()
    formatted_price_range = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = ["id", "name", "category", "cover_image", "url", "is_favorite", "formatted_price_range"]
    def get_cover_image(self, obj):
        cover = obj.images.filter(is_cover=True).first()
        return ProductImageSerializer(cover).data if cover else None

    def get_url(self, obj):
        request = self.context.get('request')
        if not request:
            return raise_error(400, "Request context cannot be Null")
        api_path = request.path
        is_admin_page = api_path.startswith("/api/v1/admin/")
        base_url = get_base_url(is_admin_page)

        if is_admin_page:
            return f"{base_url}/dashboard/products/{obj.id}"

        clean_name = re.sub(r'[^a-zA-Z0-9\s-]', '', obj.name)
        clean_name = re.sub(r'\s+', '-', clean_name.strip()).lower()

        return f"{base_url}/product/details/{clean_name}-{obj.id}"
    
    def get_is_favorite(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False

        favorite_ids = self.context.get("favorite_product_ids")
        if favorite_ids is not None:
            return obj.id in favorite_ids

        # Fallback (should rarely be used)
        return Favorite.objects.filter(
            user=request.user,
            product=obj,
        ).exists()
    
    def get_formatted_price_range(self, obj):
        variants = obj.variants.all()
        if not variants.exists():
            return "N/A"

        prices = [variant.price for variant in variants]
        min_price = min(prices)
        max_price = max(prices)

        # Format harga singkat
        min_price_str = f"Rp {format_short_price(min_price)}"
        max_price_str = f"Rp {format_short_price(max_price)}"

        if min_price == max_price:
            return min_price_str
        else:
            return f"{min_price_str} - {max_price_str}"

class AdminProductDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    status = serializers.SerializerMethodField()
    similar_products = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()
    recommended_products = serializers.SerializerMethodField()

    class Meta:
        model = Product
        exclude = ["created_at", "updated_at"]

    def get_status(self, obj):
        if obj.is_active and obj.variants.exists():
            return "Publish"
        return "Draft"
    
    def _get_similar_cached(self, obj):
        """
        Cache similar products per product id for THIS serializer instance.
        Prevents recomputing trigram similarity multiple times in one response.
        """
        if not hasattr(self, "_similar_cache"):
            self._similar_cache = {}

        if obj.id not in self._similar_cache:
            # store as list so it won't re-hit DB later
            self._similar_cache[obj.id] = list(get_similar_products(obj, limit=8))

        return self._similar_cache[obj.id]

    def get_similar_products(self, obj):
        """
        Same logic as in ProductDetailSerializer, but for admin.
        """
        request = self.context.get("request")

        if request and request.query_params.get("include_similar") == "false":
            return []

        similar_list = self._get_similar_cached(obj)

        nested_context = self.context.copy()
        nested_context["min_price_filter"] = None
        nested_context["max_price_filter"] = None

        return SimilarProductSerializer(similar_list, many=True, context=nested_context).data

    def get_is_favorite(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False

        return Favorite.objects.filter(
            user=request.user,
            product=obj,
        ).exists()

    def get_recommended_products(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)

        # Default OFF: compute ONLY if explicitly enabled
        if not request or request.query_params.get("include_recommended") != "true":
            return []


        # Avoid duplicates with similar + self
        exclude_ids = {obj.id}

        # exclude similar (use cache)
        try:
            similar_list = self._get_similar_cached(obj)
            exclude_ids.update([p.id for p in similar_list])
        except Exception:
            pass

        # 1) personalized
        products = get_personalized_recommended_products(
            user,
            limit=8,
            exclude_ids=exclude_ids,
        )

        # 2) fallback global
        if not products:
            products = get_global_top_recommended_products(limit=8, exclude_ids=exclude_ids)

        # 3) fallback newest
        if not products:
            products = get_fallback_newest_products(limit=8, exclude_ids=exclude_ids)

        nested_context = self.context.copy()
        nested_context["min_price_filter"] = None
        nested_context["max_price_filter"] = None

        return SimilarProductSerializer(products, many=True, context=nested_context).data

class ProductDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    status = serializers.SerializerMethodField()
    is_available = serializers.SerializerMethodField()
    similar_products = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()
    recommended_products = serializers.SerializerMethodField()

    class Meta:
        model = Product
        exclude = ["created_at", "updated_at"]

    def get_is_available(self, obj):
        if obj.is_active and obj.variants.exists():
            return True
        return False
    
    def get_status(self, obj):
        if obj.is_active and obj.variants.exists():
            return "Publish"
        return "Draft"
    
    def _get_similar_cached(self, obj):
        """
        Cache similar products per product id for THIS serializer instance.
        Prevents recomputing trigram similarity multiple times in one response.
        """
        if not hasattr(self, "_similar_cache"):
            self._similar_cache = {}

        if obj.id not in self._similar_cache:
            self._similar_cache[obj.id] = list(get_similar_products(obj, limit=8))

        return self._similar_cache[obj.id]
    
    def get_is_favorite(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False

        return Favorite.objects.filter(
            user=request.user,
            product=obj,
            # is_active=True
        ).exists()

    def get_similar_products(self, obj):
        """
        Uses essentials.get_similar_products to fetch similar items and
        serialize them using SimilarProductSerializer.
        """
        request = self.context.get("request")

        # Optional toggle: ?include_similar=false
        if request and request.query_params.get("include_similar") == "false":
            return []

        # Use your already-working helper
        similar_list = self._get_similar_cached(obj)

        # Reuse list serializer, but clear price filter context to avoid bias
        nested_context = self.context.copy()
        nested_context["min_price_filter"] = None
        nested_context["max_price_filter"] = None

        # 🔍 Debug log so you can see it's being called
        logger.info(
            "Detail similar for %s (%s): %s",
            obj.name,
            obj.id,
            [p.id for p in similar_list],
        )

        return SimilarProductSerializer(similar_list, many=True, context=nested_context).data
    
    def get_recommended_products(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)

        # Default OFF: compute ONLY if explicitly enabled
        if not request or request.query_params.get("include_recommended") != "true":
            return []

        # Avoid duplicates with similar + self
        exclude_ids = {obj.id}

        # If you already have similar_products in this serializer, you can exclude them too:
        # (safe even if it returns empty)
        try:
            similar_list = self._get_similar_cached(obj)
            exclude_ids.update([p.id for p in similar_list])
        except Exception:
            pass

        # 1) personalized
        products = get_personalized_recommended_products(
            user,
            limit=8,
            exclude_ids=exclude_ids,
        )

        # 2) fallback global
        if not products:
            products = get_global_top_recommended_products(limit=8, exclude_ids=exclude_ids)

        # 3) fallback newest
        if not products:
            products = get_fallback_newest_products(limit=8, exclude_ids=exclude_ids)

        nested_context = self.context.copy()
        nested_context["min_price_filter"] = None
        nested_context["max_price_filter"] = None

        return SimilarProductSerializer(products, many=True, context=nested_context).data
    
class ProductCreateSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, required=False, read_only=True)
    variants = ProductVariantSerializer(many=True, required=False)
    category_id = serializers.IntegerField(write_only=True, required=False)
    is_active = serializers.BooleanField(required=True)

    class Meta:
        model = Product
        exclude = ["created_at", "updated_at"]

    def validate_variants(self, variants):
        """Validate variants data."""
        if not variants:
            return variants

        if not isinstance(variants, list):
            raise serializers.ValidationError("Variants must be a list")

        for i, variant in enumerate(variants):
            if not isinstance(variant, dict):
                raise serializers.ValidationError(f"Variant {i} must be an object")

            # Check required fields
            if not variant.get("packaging_size"):
                raise serializers.ValidationError(f"Variant {i}: packaging_size is required")
            if not variant.get("price"):
                raise serializers.ValidationError(f"Variant {i}: price is required")

            # Validate price
            try:
                price = float(variant["price"])
                if price <= 0:
                    raise serializers.ValidationError(f"Variant {i}: price must be greater than 0")
            except (ValueError, TypeError):
                raise serializers.ValidationError(f"Variant {i}: price must be a valid number")

            # Validate stock_quantity if provided
            stock_quantity = variant.get("stock_quantity", 0)
            try:
                stock_quantity = int(stock_quantity)
                if stock_quantity < 0:
                    raise serializers.ValidationError(f"Variant {i}: stock_quantity cannot be negative")
            except (ValueError, TypeError):
                raise serializers.ValidationError(f"Variant {i}: stock_quantity must be a valid integer")

        return variants

    def validate_and_create_images(self, product, image_files):
        """
        Validate and create product images, automatically storing their dimensions.

        Args:
            product: Product instance
            image_files: List of uploaded image files from request.FILES

        Returns:
            (created_images, uploaded_file_keys)
        """

        if not image_files:
            return [], []

        uploaded_files = []      # [(key, url)]
        created_images = []
        uploaded_file_keys = []

        try:
            uploaded_files = cos_helper.upload_multiple_images(image_files, product_name=product.name)
            logger.info(f"Uploaded {len(uploaded_files)} image(s) for product {product.id}")

            for idx, (key, url) in enumerate(uploaded_files):
                uploaded_file_keys.append(key)
                width, height = None, None

                try:
                    # Try reading directly from uploaded file (in-memory)
                    image_file = image_files[idx]
                    img = Image.open(image_file)
                    width, height = img.size
                    logger.debug(f"Local image dimensions for {image_file.name}: {width}x{height}")
                except Exception as local_err:
                    try:
                        image_info_url = f"{url}?imageInfo" if "?" not in url else f"{url}&imageInfo"

                        response = requests.get(image_info_url, timeout=5)
                        if response.status_code == 200:
                            data = response.json()
                            width = data.get("width")
                            height = data.get("height")
                            logger.debug(
                                f"Fetched remote image dimensions (via imageInfo) for {image_file.name}: {width}x{height}"
                            )
                        else:
                            logger.warning(
                                f"imageInfo request failed for {image_file.name} (status {response.status_code})"
                            )

                    except Exception as remote_err:
                        logger.warning(f"Could not retrieve imageInfo for {image_file.name}: {remote_err}")

                image_obj = ProductImage.objects.create(
                    product=product,
                    image_url=url,
                    width=width,
                    height=height,
                    alt_text=f"{product.name} Image {idx + 1}",
                    is_cover=(idx == 0)
                )
                created_images.append(image_obj)

            return created_images, uploaded_file_keys

        except Exception as e:
            # If something fails, cleanup any uploaded files
            if uploaded_file_keys:
                logger.info(f"Cleaning up {len(uploaded_file_keys)} uploaded files due to error")
                cos_helper.cleanup_uploaded_files(uploaded_file_keys)
            logger.error(f"Error while creating images for product {product.id}: {e}")
            raise e

    def create(self, validated_data):
        variants_data = validated_data.pop("variants", [])
        category_id = validated_data.pop("category_id", None)

        if category_id is not None:
            validated_data["category_id"] = category_id

        # Create product
        product = Product.objects.create(**validated_data)

        # Create variants using bulk_create for better performance
        if variants_data:
            variant_objects = [
                ProductVariant(
                    product=product,
                    packaging_size=variant.get("packaging_size"),
                    price=variant.get("price"),
                    stock_quantity=variant.get("stock_quantity", 0),
                )
                for variant in variants_data
            ]
            ProductVariant.objects.bulk_create(variant_objects)

        return product


class ProductUpdateSerializer(serializers.ModelSerializer):
    id = serializers.CharField(read_only=True)
    variants = ProductVariantSerializer(many=True, required=False)
    category_id = serializers.IntegerField(write_only=True, required=False)
    is_active = serializers.BooleanField(required=False)
    category = CategorySerializer(read_only=True, required=False)

    class Meta:
        model = Product
        fields = ["id", "name", "description", "category_id", "is_active", "variants", "category"]

    def update(self, instance, validated_data):
        variants_data = validated_data.pop("variants", None)
        category_id = validated_data.pop("category_id", None)

        # Update basic fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if category_id is not None:
            instance.category_id = category_id

        instance.save()

        # --- Update variants ---
        if variants_data is not None:
            # Get existing variants mapped by both ID and packaging_size
            existing_variants_by_id = {str(v.id): v for v in instance.variants.all()}
            existing_variants_by_size = {v.packaging_size: v for v in instance.variants.all()}
            processed_variant_ids = set()
            
            variants_to_create = []
            
            for variant_data in variants_data:
                variant_id = variant_data.get("id")
                packaging_size = variant_data.get("packaging_size")
                variant_obj = None
                
                # Try to match by ID first
                if variant_id and str(variant_id) in existing_variants_by_id:
                    variant_obj = existing_variants_by_id[str(variant_id)]
                # If no ID match, try to match by packaging_size
                elif packaging_size and packaging_size in existing_variants_by_size:
                    variant_obj = existing_variants_by_size[packaging_size]
                
                if variant_obj:
                    # Update existing variant
                    variant_obj.packaging_size = variant_data.get("packaging_size", variant_obj.packaging_size)
                    variant_obj.price = variant_data.get("price", variant_obj.price)
                    variant_obj.stock_quantity = variant_data.get("stock_quantity", variant_obj.stock_quantity)
                    variant_obj.weight = variant_data.get("weight", variant_obj.weight)
                    variant_obj.save()
                    processed_variant_ids.add(str(variant_obj.id))
                else:
                    # Create new variant (only if no match by ID or packaging_size)
                    variants_to_create.append(
                        ProductVariant(
                            product=instance,
                            packaging_size=packaging_size,
                            price=variant_data.get("price"),
                            stock_quantity=variant_data.get("stock_quantity", 0),
                            weight=variant_data.get("weight", 0),
                        )
                    )
            
            # Bulk create new variants
            if variants_to_create:
                ProductVariant.objects.bulk_create(variants_to_create)
            
            # Delete variants that were not processed (removed from the update)
            variants_to_delete = set(existing_variants_by_id.keys()) - processed_variant_ids
            if variants_to_delete:
                instance.variants.filter(id__in=variants_to_delete).delete()

        return instance
    
class ProductReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductReview
        fields = ['id', 'reviewer_name', 'reviewer_email', 'rating', 'comment', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']