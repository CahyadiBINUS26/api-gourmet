from rest_framework import serializers
from .models import Province, City, District, SubDistrict


class ProvinceSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='province_id', read_only=True)
    name = serializers.CharField(source='province_name', read_only=True)

    class Meta:
        model = Province
        fields = ['id', 'name']


class CitySerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='city_id', read_only=True)
    name = serializers.SerializerMethodField()

    class Meta:
        model = City
        fields = ['id', 'name']

    def get_name(self, obj):
        return f"{obj.city_type} {obj.city_name}" if obj.city_type else obj.city_name


class DistrictSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='district_id', read_only=True)
    name = serializers.CharField(source='district_name', read_only=True)

    class Meta:
        model = District
        fields = ['id', 'name']


class SubDistrictSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source='subdistrict_id', read_only=True)
    name = serializers.CharField(source='subdistrict_name', read_only=True)

    class Meta:
        model = SubDistrict
        fields = ['id', 'name']
