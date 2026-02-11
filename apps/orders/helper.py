from utils.payments.doku_client import DokuClient

import logging

logger = logging.getLogger(__name__)

def get_updated_error_status(cart):
    from .serializers import CartItemSerializer
    serializer = CartItemSerializer(cart.items.all(), many=True)
    return any(item.get("error", False) for item in serializer.data)

def check_order_status(invoice_number):
    client = DokuClient()
    if not invoice_number:
        raise ValueError("Invoice number is required to check order status")
    
    try:
        doku_status = client.check_payment_status(invoice_number)
    except Exception as e:
        logger.exception("Failed to call DOKU Check Status for %s", invoice_number)
        raise e
    
    trx = doku_status.get("transaction", {}) or {}
    status_str = (trx.get("status") or "").upper()
    status_order = ((doku_status.get("order") or {}).get("status") or "").upper()

    status = None

    if status_str == "SUCCESS":
        status = "in_process"
    elif status_str == "FAILED":
        status = "failed"
    elif status_str == "EXPIRED" or status_order == "ORDER_EXPIRED":
        status = "expired"
    elif status_str == "PENDING":
        pass

    return status
