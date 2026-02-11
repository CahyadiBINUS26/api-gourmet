import os
import requests


class RajaOngkirClient:
    """
    Simple wrapper for RajaOngkir API V2 (Komerce).
    - Step-by-step location hierarchy
    - Domestic cost calculation

    Mirrors BinderByte-style methods so it’s easy to swap:
      - get_province_list()
      - get_kota_list(id_provinsi)
      - get_kecamatan_list(id_kabupaten)
      - get_desa_list(id_kecamatan)  -> mapped to sub-district
    """

    def __init__(self, sandbox: bool | None = None):
        # Keep the sandbox param for compatibility (unused by RajaOngkir)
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

    # ========== INTERNAL HELPERS ==========

    def _get(self, path: str):
        url = f"{self.base_url}{path}"
        resp = requests.get(url, headers=self.headers)
        resp.raise_for_status()
        data = resp.json()
        # RajaOngkir V2 wraps data under "data"
        return data.get("data", [])

    def _post_form(self, path: str, payload: dict):
        """
        POST x-www-form-urlencoded to RajaOngkir.
        Used for cost calculation.
        """
        url = f"{self.base_url}{path}"
        headers = {
            **self.headers,
            "Content-Type": "application/x-www-form-urlencoded",
        }
        resp = requests.post(url, headers=headers, data=payload)
        resp.raise_for_status()
        data = resp.json()
        return data.get("data", [])

    # ========== LOCATION HIERARCHY ==========

    def get_province_list(self) -> list:
        """
        GET /destination/province
        """
        return self._get("/destination/province")

    def get_kota_list(self, id_provinsi: str) -> list:
        """
        GET /destination/city/{province_id}
        """
        return self._get(f"/destination/city/{id_provinsi}")

    def get_kecamatan_list(self, id_kabupaten: str) -> list:
        """
        GET /destination/district/{city_id}
        """
        return self._get(f"/destination/district/{id_kabupaten}")

    def get_desa_list(self, id_kecamatan: str) -> list:
        """
        Binderbyte-style "desa" → mapped to RajaOngkir SUB-DISTRICT.

        NOTE: In your tests the path is:
          /destination/sub-district/{district_id}
        """
        return self._get(f"/destination/sub-district/{id_kecamatan}")

    # ========== COST CALCULATION ==========

    def calculate_domestic_cost(
        self,
        origin_id: int | str,
        destination_id: int | str,
        weight_grams: int,
        courier: str,
        price: str = "lowest",
    ) -> list:
        """
        Wrapper for:
          POST /calculate/domestic-cost

        Docs: https://rajaongkir.komerce.id/api/v1/calculate/domestic-cost

        Params:
          origin_id      -> ID (district / sub-district) origin
          destination_id -> ID (district / sub-district) destination
          weight_grams   -> paket weight in grams (int)
          courier        -> 'jne' or 'jne:jnt:anteraja' etc
          price          -> 'lowest' or 'highest'

        Returns:
          list of shipping options:
          [
            {
              "name": "...",
              "code": "...",
              "service": "...",
              "description": "...",
              "cost": 12345,
              "etd": "2-3 HARI"
            },
            ...
          ]
        """
        payload = {
            "origin": origin_id,
            "destination": destination_id,
            "weight": weight_grams,
            "courier": courier,
            "price": price,
        }
        return self._post_form("/calculate/domestic-cost", payload)
