import os
import requests

class BinderByteClient:
    """
    Simple wrapper for BinderByte API integration.
    """

    def __init__(self, sandbox: bool | None = None):
        if sandbox is None:
            sandbox = os.getenv("DOKU_SANDBOX", "true").lower() == "true"

        self.api_key = os.environ["BINDERBYTE_API_KEY"]
        self.base_url = os.environ["BINDERBYTE_BASE_URL"]

    def get_province_list(self) -> dict:
        """
        Get list of provinces from BinderByte API.
        """

        endpoint = f"{self.base_url}/wilayah/provinsi"
        params = {
            "api_key": self.api_key,

        }

        response = requests.get(endpoint, params=params)
        response.raise_for_status()
        data = response.json()
        return data.get("value", [])
    
    def get_kota_list(self, id_provinsi: str) -> dict:
        """
        Get list of provinces from BinderByte API.
        """

        endpoint = f"{self.base_url}/wilayah/kabupaten"
        params = {
            "api_key": self.api_key,
            "id_provinsi": "11", 

        }

        response = requests.get(endpoint, params=params)
        response.raise_for_status()
        data = response.json()
        return data.get("value", [])
    
    def get_kecamatan_list(self, id_kabupaten: str) -> dict:
        """
        Get list of provinces from BinderByte API.
        """

        endpoint = f"{self.base_url}/wilayah/kecamatan"
        params = {
            "api_key": self.api_key,
            "id_kabupaten": id_kabupaten,
        }
        response = requests.get(endpoint, params=params)
        response.raise_for_status()
        data = response.json()
        return data.get("value", [])
    
    def get_desa_list(self, id_kecamatan: str) -> dict:
        """
        Get list of provinces from BinderByte API.
        """

        endpoint = f"{self.base_url}/wilayah/kelurahan"
        params = {
            "api_key": self.api_key,
            "id_kecamatan": id_kecamatan,
        }
        response = requests.get(endpoint, params=params)
        response.raise_for_status()
        data = response.json()
        return data.get("value", [])