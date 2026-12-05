import pytest
from handler import execute_action, handle_webhook

def test_validate_cnpj_modulo11_logic():
    """Test CNPJ validation with valid and invalid inputs."""
    ctx = {}
    # Valid CNPJ (Natura Cosméticos)
    payload_valid = {"cnpj_number": "71673990000177"}
    res_valid = execute_action("validate_cnpj_modulo11", payload_valid, ctx)
    assert res_valid["valid"] is True
    assert res_valid["action"] == "validate_cnpj_modulo11"

    # Invalid CNPJ
    payload_invalid = {"cnpj_number": "12345678000199"}
    res_invalid = execute_action("validate_cnpj_modulo11", payload_invalid, ctx)
    assert res_invalid["valid"] is False

def test_calculate_tax_substitution_delta_invariants():
    """Test tax calculation with specific B2B business rules."""
    payload = {
        "order_subtotal": 5400.50,
        "customer_state": "SP",
        "destination_state": "MG",
        "cnae_code": "4649-4/99"
    }
    res = execute_action("calculate_tax_substitution_delta", payload, {})
    
    # 5400.50 * 0.12 (base_rate) = 648.06
    # 5400.50 * 0.04 (st_multiplier for 4649) = 216.02
    assert res["base_tax"] == 648.06
    assert res["st_amount"] == 216.02
    assert res["total_tax_burden"] == 864.08
    assert res["fiscal_status"] == "COMPLIANT"

def test_sync_b2b_customer_tier_edge_cases():
    """Test sync action with and without authentication context."""
    # With token
    res_auth = execute_action("sync_b2b_customer_tier", {}, {"access_token": "secret_123"})
    assert res_auth["synced"] is True
    assert res_auth["status"] == "success"

    # Without token
    res_no_auth = execute_action("sync_b2b_customer_tier", {}, {})
    assert res_no_auth["synced"] is False
    assert res_no_auth["status"] == "offline_mode"

def test_handle_webhook_order_flow():
    """Verify webhook handler processes order events correctly."""
    payload = {
        "customer": {"identification": "71673990000177"},
        "order_id": "12345"
    }
    result = handle_webhook("order.created", payload, {})
    
    assert result["handled"] is True
    assert result["event_type"] == "order.created"
    assert result["details"]["action"] == "validate_cnpj_modulo11"
    assert result["details"]["valid"] is True

def test_boundary_and_invalid_inputs():
    """Test resilience against malformed or empty inputs."""
    # Unknown action
    res_unknown = execute_action("unknown_action", {}, {})
    assert "error" in res_unknown
    assert res_unknown["action"] == "unknown_action"

    # Zero subtotal tax calculation
    res_zero = execute_action("calculate_tax_substitution_delta", {
        "order_subtotal": 0,
        "customer_state": "SP",
        "destination_state": "SP",
        "cnae_code": "0000"
    }, {})
    assert res_zero["st_amount"] == 0.0
    assert res_zero["fiscal_status"] == "EXEMPT"

    # Malformed webhook
    res_malformed = handle_webhook("unknown_event", {}, {})
    assert res_malformed["handled"] is False
    assert res_malformed["details"] == {}

def test_invoice_payment_failed_webhook():
    """Verify specific invoice failure handling."""
    res = handle_webhook("invoice.payment_failed", {"id": 1}, {})
    assert res["handled"] is True
    assert res["details"]["status"] == "credit_limit_recalculated"
    assert res["details"]["action_taken"] == "notify_admin"