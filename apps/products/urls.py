from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import (
    CategoryViewSet,
    AdminProductAddorUpdateImage,
    AdminProductCreateView,
    AdminProductDeleteImage,
    FavoriteProductIDsView,
    ProductDummyCreateView,
    ProductListView,
    ProductDetailsRetrieveView,
    AdminProductUpdateView,
    AdminProductDeleteView,
    AdminProductSearchView,
    FavoriteListView,
    FavoriteToggleView,
    ProductReviewCreateView,
    ProductReviewDeleteView,
    ProductReviewListView,
)

router = DefaultRouter()
router.register(r'categories', CategoryViewSet)

urlpatterns = [

    path('v1/products-list', ProductListView.as_view(), name='product_list'),
    path("v1/product/<str:pk>/details", ProductDetailsRetrieveView.as_view(), name="product-details"),
    path("v1/product/favorites", FavoriteListView.as_view(), name="favorite-list"),
    path("v1/product/favorites/ids", FavoriteProductIDsView.as_view(), name="favorite-ids"),
    path("v1/product/favorites/update-favorite", FavoriteToggleView.as_view(), name="favorite-toggle"),

    path("v1/product/<str:product_id>/reviews", ProductReviewListView.as_view(), name="product-reviews-list"),
    path("v1/product/create-review", ProductReviewCreateView.as_view(), name="create-product-review"),
    path("v1/product/<str:review_id>/delete-review", ProductReviewDeleteView.as_view(), name="delete-product-review"),

    # Admin Related
    path('v1/admin/product/create-product', AdminProductCreateView.as_view(), name='create-product'),
    path("v1/admin/product/<str:pk>/details", ProductDetailsRetrieveView.as_view(), name="admin-product-details"),
    path("v1/admin/products/search", AdminProductSearchView.as_view(), name="admin-product-search"),
    path("v1/admin/product/<str:pk>/update", AdminProductUpdateView.as_view(), name="admin-product-update"),
    path("v1/admin/product/<str:pk>/update-image", AdminProductAddorUpdateImage.as_view(), name="admin-product-update-image"),
    path("v1/admin/product/<str:pk>/delete", AdminProductDeleteView.as_view(), name="admin-product-delete"),
    path("v1/admin/product/<str:pk>/delete-image", AdminProductDeleteImage.as_view(), name="admin-product-delete-image"),
    path('v1/dummy/product/create-product', ProductDummyCreateView.as_view(), name='create-product-dummy'),

    # # products
    # path('products/', views.product_list, name='product_list'),
    # path('products/create/', views.product_create, name='product_create'),
    # path('products/update/<int:pk>/', views.product_update, name='product_update'),
    # path('products/delete/<int:pk>/', views.product_delete, name='product_delete'),
    
    # # Categories
    # path('categories/', views.category_list, name='category_list'),
    # path('categories/create/', views.category_create, name='category_create'),
    # path('categories/update/<int:pk>/', views.category_update, name='category_update'),
    # path('categories/delete/<int:pk>/', views.category_delete, name='category_delete'),
    
    # ---- REST Framework ----
    path('v1/', include(router.urls)),
]

urlpatterns += router.urls
