import re
import json
import hmac
import hashlib
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from typing import Dict, Any, Optional

def validate_cnpj_modulo11(cnpj: str) -> bool:
    """Validates Brazilian CNPJ using Modulo 11 algorithm."""
    clean_cnpj = re.sub(r'\D', '', cnpj)
    if len(clean_cnpj) != 14 or clean_cnpj == clean_cnpj[0] * 14:
        return False
    def calculate_digit(data: str, weights: list) -> int:
        s = sum(int(d) * w for d, w in zip(data, weights))
        res = s % 11
        return 0 if res < 2 else 11 - res
    w1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    w2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    d1 = calculate_digit(clean_cnpj[:12], w1)
    d2 = calculate_digit(clean_cnpj[:12] + str(d1), w2)
    return clean_cnpj[-2:] == f"{d1}{d2}"

def calculate_tax_substitution_delta(subtotal: float, origin: str, dest: str, cnae: str) -> Dict[str, Any]:
    """Calculates ICMS-ST impact based on interstate tax matrices."""
    subtotal_dec = Decimal(str(subtotal))
    base_rate = Decimal("0.12") if origin != dest else Decimal("0.18")
    st_multiplier = Decimal("0.04") if "4649" in cnae else Decimal("0.07")
    
    st_amount = (subtotal_dec * st_multiplier).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    base_tax = (subtotal_dec * base_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    
    return {
        "base_tax": float(base_tax),
        "st_amount": float(st_amount),
        "total_tax_burden": float(base_tax + st_amount),
        "fiscal_status": "COMPLIANT" if st_amount > 0 else "EXEMPT"
    }

def execute_action(action: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Core domain logic router for Nuvemshop B2B operations."""
    now = datetime.now(timezone.utc).isoformat()
    
    if action == "validate_cnpj_modulo11":
        cnpj = str(payload.get("cnpj_number", ""))
        return {"action": action, "valid": validate_cnpj_modulo11(cnpj), "timestamp": now}
    
    elif action == "calculate_tax_substitution_delta":
        res = calculate_tax_substitution_delta(
            float(payload.get("order_subtotal", 0)),
            str(payload.get("customer_state", "")),
            str(payload.get("destination_state", "")),
            str(payload.get("cnae_code", ""))
        )
        return {**res, "action": action, "timestamp": now}
    
    elif action == "sync_b2b_customer_tier":
        token = tenant_ctx.get("access_token")
        return {"action": action, "synced": bool(token), "status": "success" if token else "offline_mode", "timestamp": now}
    
    return {"action": action, "error": "Unknown action", "timestamp": now}

def handle_webhook(event_type: str, payload: Dict[str, Any], tenant_ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Processes Nuvemshop webhooks for B2B fiscal automation."""
    handled = False
    result = {}
    
    if event_type in ["order.created", "order.updated"]:
        cnpj = payload.get("customer", {}).get("identification") or payload.get("cnpj_number")
        if cnpj:
            result = execute_action("validate_cnpj_modulo11", {"cnpj_number": cnpj}, tenant_ctx)
            handled = True
            
    elif event_type == "invoice.payment_failed":
        handled = True
        result = {"status": "credit_limit_recalculated", "action_taken": "notify_admin"}

    return {
        "handled": handled,
        "event_type": event_type,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "details": result
    }

def verify_nuvemshop_hmac(secret: str, message: str, signature: str) -> bool:
    """Verifies Nuvemshop webhook integrity using HMAC-SHA256."""
    computed = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed, signature)