import re
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from urllib.parse import urlparse, parse_qs

from apps.products.models import Product
from apps.user.views import User

ALLOWED_TYPES = ["all", "gently-cooked", "raw", "dehydrated", "supplement"]
ALLOWED_SORT_BY = ["relevance", "price"]
ALLOWED_SORT_ORDER = ["asc", "desc"]

class AdminParseUrlView(APIView):
    def post(self, request, *args, **kwargs):
        path = request.data.get("path")

        if not path:
            return Response({"error": {"message": "Path is required"}}, status=status.HTTP_400_BAD_REQUEST)
        if path.startswith("/dashboard/products/"):
            # Ambil segmen terakhir dari path
            product_id = path.strip("/").split("/")[-1]

            if not product_id:
                return Response({"error": {"message": "Invalid Product path"}}, status=status.HTTP_404_NOT_FOUND)

            exists = Product.objects.filter(id=product_id).exists()
            if not exists:
                return Response({"error": {"message": "Product not found"}}, status=status.HTTP_404_NOT_FOUND)
            
            return Response({"product_id": product_id}, status=status.HTTP_200_OK)
        
        if path.startswith("/dashboard/users/"):
            # Ambil segmen terakhir dari path
            user_id = path.strip("/").split("/")[-1]

            if not user_id:
                return Response({"error": {"message": "Invalid User path"}}, status=status.HTTP_404_NOT_FOUND)

            exists = User.objects.filter(id=user_id).exists()
            if not exists:
                return Response({"error": {"message": "User not found"}}, status=status.HTTP_404_NOT_FOUND)
            
            return Response({"user_id": user_id}, status=status.HTTP_200_OK)

        
        return Response({"error": {"message": "Invalid Path"}}, status=status.HTTP_400_BAD_REQUEST)
    
    
class ParseUrlView(APIView):
    def post(self, request, *args, **kwargs):
        path = request.data.get("path")

        if not path:
            return Response({"error": {"message": "Path is required"}}, status=status.HTTP_400_BAD_REQUEST)

        if path.startswith("/product/details"):
            parsed_url = urlparse(path)
            # Get only th path without query parameters
            clean_path = parsed_url.path

            last_segment = clean_path.strip("/").split("/")[-1]  # raw-rabbit-sweet-potato-KfXglXvXhPfG
            parts = last_segment.split("-")

            if not parts:
                return Response(
                    {"error": {"message": "Invalid product path"}},
                    status=status.HTTP_404_NOT_FOUND
                )

            product_id = parts[-1]
            exists = Product.objects.filter(id=product_id).exists()

            if not exists:
                return Response(
                    {"error": {"message": "Product not found", "status_code": 404}},
                    status=status.HTTP_404_NOT_FOUND
                )

            return Response({"product_id": product_id}, status=status.HTTP_200_OK)


        elif re.match(r"^/search/products(\?.*)?$", path):
            query_params = parse_qs(urlparse(path).query)

            keyword = query_params.get("keyword", ["any"])[0]
            __types = query_params.get("type", ["all"])[0]
            types = __types.split(",")

            # Validate allowed types
            if not all(t in ALLOWED_TYPES for t in types if t != "all"):
                return Response({"error": {"message": "Invalid type"}}, status=status.HTTP_400_BAD_REQUEST)

            min_price_raw = query_params.get("min_price", ["any"])[0]
            max_price_raw = query_params.get("max_price", ["any"])[0]
            sort_by = query_params.get("sort_by", ["relevance"])[0]

            try:
                page_num = int(query_params.get("page_num", [1])[0])
                page_size = int(query_params.get("page_size", [12])[0])
            except ValueError:
                return Response({"error": {"message": "Invalid page number or size"}}, status=status.HTTP_400_BAD_REQUEST)

            # Validate sort_by
            if sort_by not in ALLOWED_SORT_BY:
                return Response({"error": {"message": "Invalid sort_by value"}}, status=status.HTTP_400_BAD_REQUEST)

            # Validate pagination
            if page_num <= 0:
                return Response({"error": {"message": "Invalid page number"}}, status=status.HTTP_400_BAD_REQUEST)
            if page_size <= 0:
                return Response({"error": {"message": "Invalid page size"}}, status=status.HTTP_400_BAD_REQUEST)

            # Validate prices
            min_price: int | str = 'any'
            max_price: int | str = 'any'

            # Validate MIN PRICE
            if min_price_raw != "any":
                try:
                    min_price = int(min_price_raw)
                    if min_price < 0:
                        raise ValueError
                except ValueError:
                    return Response({"error": {"message": "Invalid min price"}}, status=status.HTTP_400_BAD_REQUEST)

            # Validate MAX PRICE
            if max_price_raw != "any":
                try:
                    max_price = int(max_price_raw)
                    if min_price and min_price != 'any' and max_price < min_price:
                        return Response(
                            {"error": {"message": "Max price must be greater than or equal to min price"}},
                            status=status.HTTP_400_BAD_REQUEST
                        )
                except ValueError:
                    return Response({"error": {"message": "Invalid max price"}}, status=status.HTTP_400_BAD_REQUEST)

            sort_order = query_params.get("sort_order", ["desc"])[0]
            if sort_order not in ALLOWED_SORT_ORDER:
                return Response({"error": {"message": "Invalid sort_order value"}}, status=status.HTTP_400_BAD_REQUEST)

            # ✅ Success response
            return Response({
                "keyword": keyword,
                "type": types,
                "min_price": min_price,
                "max_price": max_price,
                "sort_by": sort_by,
                "sort_order": sort_order,
                "page_num": page_num,
                "page_size": page_size
            }, status=status.HTTP_200_OK)

        return Response({"error": {"message": "Invalid Path"}}, status=status.HTTP_400_BAD_REQUEST)