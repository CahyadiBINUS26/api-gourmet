from django.contrib import admin
from .models import Province, City, District, SubDistrict


@admin.register(Province)
class ProvinceAdmin(admin.ModelAdmin):
    list_display = ['province_id', 'province_name']
    search_fields = ['province_name']


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ['city_id', 'city_name', 'province', 'city_type']
    list_filter = ['province', 'city_type']
    search_fields = ['city_name']


@admin.register(District)
class DistrictAdmin(admin.ModelAdmin):
    list_display = ['district_id', 'district_name', 'city']
    list_filter = ['city__province']
    search_fields = ['district_name']


@admin.register(SubDistrict)
class SubDistrictAdmin(admin.ModelAdmin):
    list_display = ['subdistrict_id', 'subdistrict_name', 'district', 'postal_code']
    list_filter = ['district__city__province']
    search_fields = ['subdistrict_name', 'postal_code']
