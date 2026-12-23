import hashlib
import hmac
import json
import os

from fastapi import HTTPException


def verify_webhook_signature(payload: dict, signature: str) -> bool:
    secret = os.getenv("PAYMENT_WEBHOOK_SECRET")
    if not secret:
        raise HTTPException(status_code=503, detail="Payment webhook secret is not configured")
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    expected = hmac.new(secret.encode(), serialized, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
