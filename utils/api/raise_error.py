from rest_framework.exceptions import APIException

def raise_error(status_code: int, message: str):
    detail = {
        "error": {
            "status": status_code,
            "message": message,
        }
    }
    exc = APIException(detail=detail)
    exc.status_code = status_code
    raise exc
