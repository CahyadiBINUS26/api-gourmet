import os
import requests


class RajaOngkirClient:
    """
    Simple wrapper for RajaOngkir V2 (Komerce) integration.
    """

    def __init__(self, sandbox: bool | None = None):
        if sandbox is None:
            sandbox = os.getenv("DOKU_SANDBOX", "true").lower() == "true"

        self.api_key = os.environ["RAJAONGKIR_API_KEY"]
        self.base_url = os.environ.get(
            "RAJAONGKIR_BASE_URL",
            "https://rajaongkir.komerce.id/api/v1",
        )

        self.headers = {
            "Accept": "application/json",
            "key": self.api_key,
        }

    def _get(self, path: str) -> list:
        """
        Internal helper for GET requests.
        RajaOngkir V2 response shape:
        {
          "meta": {...},
          "data": [ ... ]
        }
        """
        url = f"{self.base_url}{path}"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        data = response.json()
        return data.get("data", [])

    
    # 1. PROVINCE LIST
    def get_province_list(self) -> list:
        """
        Endpoint: GET /destination/province
        """
        return self._get("/destination/province")

    
    # 2. CITY / KABUPATEN LIST
    def get_kota_list(self, id_provinsi: str) -> list:
        """
        Endpoint: GET /destination/city/{province_id}
        """
        return self._get(f"/destination/city/{id_provinsi}")

    
    # 3. DISTRICT / KECAMATAN LIST
    def get_kecamatan_list(self, id_kabupaten: str) -> list:
        """
        Endpoint: GET /destination/district/{city_id}
        """
        return self._get(f"/destination/district/{id_kabupaten}")

    
    # 4. SUBDISTRICT LIST (MAPPED TO 'desa')
    def get_desa_list(self, id_kecamatan: str) -> list:
        """
        Endpoint: GET /destination/sub-district/{district_id}
        """
        return self._get(f"/destination/sub-district/{id_kecamatan}")
