import os
import uuid
import json
import hmac
import base64
import hashlib
import logging
from decimal import Decimal
from datetime import datetime, timezone
from typing import Mapping

import requests
import uuid
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


def _generate_digest(json_body: str) -> str:
    """
    DOKU Digest = base64(SHA256(JSON body bytes)).
    Used for both request signing and notification verification.
    """
    return base64.b64encode(
        hashlib.sha256(json_body.encode("utf-8")).digest()
    ).decode("utf-8")


def _generate_signature(
    client_id: str,
    request_id: str,
    request_timestamp: str,
    request_target: str,
    digest: str | None,
    secret_key: str,
) -> str:
    """
    DOKU HMAC signature format:

    Client-Id:<client_id>
    Request-Id:<request_id>
    Request-Timestamp:<request_timestamp>
    Request-Target:<request_target>
    [Digest:<digest>]

    Signature header value:
      HMACSHA256=<base64(HMAC-SHA256(secret_key, raw_string))>
    """
    raw = (
        f"Client-Id:{client_id}\n"
        f"Request-Id:{request_id}\n"
        f"Request-Timestamp:{request_timestamp}\n"
        f"Request-Target:{request_target}"
    )
    if digest:
        raw += f"\nDigest:{digest}"

    message = raw.encode("utf-8")
    secret = secret_key.encode("utf-8")

    signature = base64.b64encode(
        hmac.new(secret, message, hashlib.sha256).digest()
    ).decode("utf-8")

    return f"HMACSHA256={signature}"


class DokuClient:
    """
    Simple wrapper for DOKU Checkout backend integration.
    """

    def __init__(self, sandbox: bool | None = None):
        if sandbox is None:
            sandbox = os.getenv("DOKU_SANDBOX", "true").lower() == "true"

        self.client_id = os.environ["DOKU_CLIENT_ID"]
        self.secret_key = os.environ["DOKU_SECRET_KEY"]

        self.base_url = (
            "https://api-sandbox.doku.com" if sandbox else "https://api.doku.com"
        )
        # Checkout endpoint
        self.checkout_path = "/checkout/v1/payment"
        # Check status endpoint (note: invoice or Request-Id)
        self.check_status_path_template = "/orders/v1/status/{invoice}"

        self.notification_url = os.getenv("DOKU_NOTIFICATION_URL", "")
        self.callback_url = os.getenv("DOKU_CALLBACK_URL", "")

    @staticmethod
    def _now_iso_utc() -> str:
        # example: 2020-09-22T01:51:00Z
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # ---------- Outgoing: create payment session ----------

    def create_checkout_payment(self, order) -> dict:
        """
        Create DOKU Checkout payment session and return JSON response.
        Frontend will use the returned payment.url.
        """
        amount = int(Decimal(order.total_amount))  # IDR integer

        invoice_number = order.doku_invoice_number or order.order_number

        body: dict = {
            "order": {
                "amount": amount,
                "invoice_number": invoice_number,
                "currency": "IDR",
            },
            "payment": {
                "payment_due_date": 1440,  # minutes
            },
            "customer": {
                "name": order.user.full_name,
                "email": order.user.email,
                "phone": order.user.phone or "",
            },
        }

        body["order"]["callback_url"] = f"{self.callback_url}/{order.id}"
        body["order"]["notification_url"] = self.notification_url

        json_body = json.dumps(body, separators=(",", ":"), ensure_ascii=False)

        digest = _generate_digest(json_body)
        request_id = str(uuid.uuid4())
        timestamp = self._now_iso_utc()
        request_target = self.checkout_path

        signature = _generate_signature(
            client_id=self.client_id,
            request_id=request_id,
            request_timestamp=timestamp,
            request_target=request_target,
            digest=digest,
            secret_key=self.secret_key,
        )

        headers = {
            "Content-Type": "application/json",
            "Client-Id": self.client_id,
            "Request-Id": request_id,
            "Request-Timestamp": timestamp,
            "Signature": signature,
            "Digest": digest,
        }

        url = f"{self.base_url}{self.checkout_path}"
        logger.info(
            "Calling DOKU Checkout %s | invoice=%s | amount=%s",
            url,
            invoice_number,
            amount,
        )

        resp = requests.post(url, data=json_body.encode("utf-8"), headers=headers, timeout=20)

        try:
            data = resp.json()
        except Exception:
            logger.error("DOKU response not JSON: %s", resp.text)
            resp.raise_for_status()
            raise

        if not (200 <= resp.status_code < 300):
            logger.error("DOKU Checkout error %s: %s", resp.status_code, data)
            raise RuntimeError(f"DOKU error {resp.status_code}: {data}")

        logger.info("DOKU Checkout response for %s: %s", invoice_number, data)
        return data

    def verify_notification_signature(
        self,
        headers: Mapping[str, str],
        raw_body: bytes,
        request_target: str,
    ) -> bool:
        """
        Verify DOKU HTTP Notification signature.

        - headers: DRF/Django request.headers (Mapping-like)
        - raw_body: request.body (bytes)
        - request_target: the path part, e.g. '/api/v1/payments/doku/notify/'
        """
        # DOKU sends 'Client-Id', 'Request-Id', 'Request-Timestamp', 'Signature'
        headers = {k.lower(): v for k, v in headers.items()}
        client_id = headers.get("client-id")
        request_id = headers.get("request-id")
        request_timestamp = headers.get("request-timestamp")
        incoming_signature = headers.get("signature")

        if not all([client_id, request_id, request_timestamp, incoming_signature]):
            logger.warning("DOKU notify: missing required headers for signature validation")
            return False

        if client_id != self.client_id:
            logger.warning(
                "DOKU notify: client_id mismatch (got %s, expected %s)",
                client_id,
                self.client_id,
            )
            return False

        try:
            body_str = raw_body.decode("utf-8")
        except UnicodeDecodeError:
            logger.warning("DOKU notify: cannot decode body for digest")
            return False

        digest = _generate_digest(body_str)
        expected_signature = _generate_signature(
            client_id=self.client_id,
            request_id=request_id,
            request_timestamp=request_timestamp,
            request_target=request_target,
            digest=digest,
            secret_key=self.secret_key,
        )

        ok = hmac.compare_digest(incoming_signature, expected_signature)
        if not ok:
            logger.warning(
                "DOKU notify: invalid signature. incoming=%s expected=%s",
                incoming_signature,
                expected_signature,
            )
        return ok

    def check_payment_status(self, invoice_or_request_id: str) -> dict:
        """
        Call DOKU Check Status API (Non-SNAP).

        Docs:
        - Sandbox: https://api-sandbox.doku.com/orders/v1/status/{invoice_or_request_id}
        - Production: https://api.doku.com/orders/v1/status/{invoice_or_request_id}

        Returns the parsed JSON response.
        Raises RuntimeError on non-2xx response.
        """
        path = f"/orders/v1/status/{invoice_or_request_id}"
        url = f"{self.base_url}{path}"

        request_id = str(uuid.uuid4())
        timestamp = self._now_iso_utc()

        # GET method -> NO Digest
        signature = _generate_signature(
            client_id=self.client_id,
            request_id=request_id,
            request_timestamp=timestamp,
            request_target=path,
            digest=None,
            secret_key=self.secret_key,
        )

        headers = {
            "Client-Id": self.client_id,
            "Request-Id": request_id,
            "Request-Timestamp": timestamp,
            "Signature": signature,
        }

        logger.info("Calling DOKU Check Status %s", url)
        resp = requests.get(url, headers=headers, timeout=20)

        try:
            data = resp.json()
        except Exception:
            logger.error("DOKU Check Status non-JSON response: %s", resp.text)
            resp.raise_for_status()
            raise

        if not (200 <= resp.status_code < 300):
            logger.error("DOKU Check Status error %s: %s", resp.status_code, data)
            raise RuntimeError(f"DOKU check-status error {resp.status_code}: {data}")

        logger.info("DOKU Check Status response: %s", data)
        return data
