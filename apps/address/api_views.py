from rest_framework import generics, status
from rest_framework.response import Response
from .models import Province, City, District, SubDistrict
from .serializers import ProvinceSerializer, CitySerializer, DistrictSerializer, SubDistrictSerializer


class ProvinceListView(generics.ListAPIView):
    """
    Get all provinces
    Returns: Array<{ id: string, name: string }>
    """
    queryset = Province.objects.all()
    serializer_class = ProvinceSerializer

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'data': serializer.data
        }, status=status.HTTP_200_OK)


class CityListView(generics.ListAPIView):
    """
    Get cities by province_id
    Query params: province_id (optional)
    Returns: Array<{ id: string, name: string }>
    """
    serializer_class = CitySerializer

    def get_queryset(self):
        queryset = City.objects.all()
        province_id = self.request.query_params.get('id_provinsi', None)
        
        if province_id:
            queryset = queryset.filter(province_id=province_id)
        
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'data': serializer.data
        }, status=status.HTTP_200_OK)


class DistrictListView(generics.ListAPIView):
    """
    Get districts by city_id
    Query params: city_id (optional)
    Returns: Array<{ id: string, name: string }>
    """
    serializer_class = DistrictSerializer

    def get_queryset(self):
        queryset = District.objects.all()
        city_id = self.request.query_params.get('city_id', None)
        
        if city_id:
            queryset = queryset.filter(city_id=city_id)
        
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'data': serializer.data
        }, status=status.HTTP_200_OK)


class SubDistrictListView(generics.ListAPIView):
    """
    Get subdistricts by district_id
    Query params: district_id (optional)
    Returns: Array<{ id: string, name: string }>
    """
    serializer_class = SubDistrictSerializer

    def get_queryset(self):
        queryset = SubDistrict.objects.all()
        district_id = self.request.query_params.get('district_id', None)
        
        if district_id:
            queryset = queryset.filter(district_id=district_id)
        
        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            'data': serializer.data
        }, status=status.HTTP_200_OK)
