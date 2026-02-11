from django.urls import path
from .api_views import (
    ProvinceListView,
    CityListView,
    DistrictListView,
    SubDistrictListView
)

app_name = 'address'

urlpatterns = [
    path('v1/address/provinces', ProvinceListView.as_view(), name='province-list'),
    path('v1/address/kota', CityListView.as_view(), name='city-list'),
    # path('v1/address/districts', DistrictListView.as_view(), name='district-list'),
    # path('v1/address/subdistricts', SubDistrictListView.as_view(), name='subdistrict-list'),
]
