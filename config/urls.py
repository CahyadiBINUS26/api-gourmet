"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.shortcuts import render
from rest_framework.routers import DefaultRouter

from apps.products.urls import router as products_router
from apps.orders.urls import router as orders_router
from apps.essentials.urls import router as essentials_router
from config.parse_url_view import AdminParseUrlView, ParseUrlView

# from utils.test_bucket import test_upload_to_cos

def home(request):
    # return HttpResponse("Welcome to DogStore 🐶!")
    return render(request, 'home.html')

# Single central router approach
router = DefaultRouter()
router.registry.extend(products_router.registry)
router.registry.extend(essentials_router.registry)

urlpatterns = [
    path('', home, name='home'),
    path('admin/', admin.site.urls),
    path("api-auth/", include("rest_framework.urls")),
    path("api/", include("apps.user.urls")),
    path("api/", include(router.urls)),
    path("api/", include("djoser.urls")),
    path("api/", include("djoser.urls.jwt")),
    path("api/", include("apps.products.urls")),
    path("api/", include("apps.orders.urls")),
    path("api/", include("apps.essentials.urls")),
    path("api/", include("apps.address.urls")),
    path('api/v1/parse-url', ParseUrlView.as_view(), name='parse-url'), 
    path('api/v1/admin/parse-url', AdminParseUrlView.as_view(), name='admin-parse-url'), 
]
