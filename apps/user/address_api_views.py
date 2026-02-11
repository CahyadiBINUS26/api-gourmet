from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response

from utils.rajaongkir.rajaongkir_client import RajaOngkirClient

address_client = RajaOngkirClient()

class ProvinceViewSet(APIView):
    """
    API View to handle province-related requests.
    """
    def get(self, request, *args, **kwargs):
        res = address_client.get_province_list()
        return Response({"message": "Province list fetched successfully.", "data": res}, status=status.HTTP_200_OK)
    
class KotaViewSet(APIView):
    """
    API View to handle kota-related requests.
    """
    def get(self, request, *args, **kwargs):
        id_provinsi = request.query_params.get('id_provinsi', None)
        if not id_provinsi:
            return Response({"error": "id_provinsi query parameter is required."}, status=status.HTTP_400_BAD_REQUEST)
        res = address_client.get_kota_list(id_provinsi)
        return Response({"message": "Kota list fetched successfully.", "data": res}, status=status.HTTP_200_OK)
    
class KecamatanViewSet(APIView):
    """
    API View to handle kecamatan-related requests.
    """
    def get(self, request, *args, **kwargs):
        id_kabupaten = request.query_params.get('id_kabupaten', None)
        if not id_kabupaten:
            return Response({"error": "id_kabupaten query parameter is required."}, status=status.HTTP_400_BAD_REQUEST)
        res = address_client.get_kecamatan_list(id_kabupaten)
        return Response({"message": "Kecamatan list fetched successfully.", "data": res}, status=status.HTTP_200_OK)
    
class DesaViewSet(APIView):
    """
    API View to handle desa-related requests.
    """
    def get(self, request, *args, **kwargs):
        id_kecamatan = request.query_params.get('id_kecamatan', None)
        if not id_kecamatan:
            return Response({"error": "id_kecamatan query parameter is required."}, status=status.HTTP_400_BAD_REQUEST)
        res = address_client.get_desa_list(id_kecamatan)
        return Response({"message": "Desa list fetched successfully.", "data": res}, status=status.HTTP_200_OK)