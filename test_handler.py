import pytest
from handler import execute_action, handle_webhook


def test_enrich_company_cnpj_default_sample():
    """
    Test 1: Verify the default sample payload on 'enrich_company_cnpj'
    ensuring correct status, formatting, and invariants.
    """
    payload = {
        "cnpj": "45.983.142/0001-96",
        "hubspot_company_id": 98412035,
        "cnae_principal": "6204-0/00",
        "capital_social": 150000.0,
        "situacao_cadastral": "ATIVA",
        "assigned_territory": "Sudeste - Enterprise",
    }
    tenant_ctx = {"access_token": "mock-hubspot-token-12345"}

    res = execute_action("enrich_company_cnpj", payload, tenant_ctx)

    assert res["action"] == "enrich_company_cnpj"
    assert res["status"] == "success"
    assert res["is_valid_cnpj"] is True
    assert res["cnpj_formatted"] == "45.983.142/0001-96"
    assert res["receita_federal_data"]["is_active"] is True
    assert res["receita_federal_data"]["capital_social"] == 150000.0
    assert res["revops_enrichment"]["company_tier"] == "SMB"
    assert res["revops_enrichment"]["enrichment_confidence_score"] == 95.0
    assert res["hubspot_api_sync"]["authenticated"] is True
    assert res["hubspot_api_sync"]["sync_mode"] == "live_api"
    assert "token_fingerprint" in res["hubspot_api_sync"]


@pytest.mark.parametrize(
    "action_name,payload,expected_key,expected_val",
    [
        (
            "calculate_territory_routing",
            {"uf": "SP", "capital_social": 2500000.0, "cnae_principal": "6201-5/01"},
            "segment",
            "Enterprise",
        ),
        (
            "sync_hubspot_deal_properties",
            {"deal_amount": 100000.0, "days_in_pipeline": 30, "stage_velocity_benchmark": 10},
            "deal_velocity_status",
            "HIGH_STALL_RISK",
        ),
    ],
)
def test_secondary_actions_edge_cases(action_name, payload, expected_key, expected_val):
    """
    Test 2: Verify secondary actions (territory routing and deal synchronization)
    with realistic B2B edge-case inputs.
    """
    tenant_ctx = {}  # offline mode
    res = execute_action(action_name, payload, tenant_ctx)

    assert res["action"] == action_name
    assert res["status"] == "success"
    assert res["hubspot_api_sync"]["authenticated"] is False
    assert res["hubspot_api_sync"]["sync_mode"] == "offline_mode"

    if action_name == "calculate_territory_routing":
        assert res["routing_parameters"][expected_key] == expected_val
        assert res["assignment"]["routing_queue"] == "Strategic Accounts Team"
    elif action_name == "sync_hubspot_deal_properties":
        assert res["computed_metrics"][expected_key] == expected_val
        assert res["hubspot_properties_payload"]["deal_velocity_status"] == expected_val


def test_handle_webhook_integration():
    """
    Test 3: Verify `handle_webhook` properly classifies incoming HubSpot webhook
    events and triggers the corresponding action.
    """
    webhook_payload = {
        "deal_amount": 75000.0,
        "days_in_pipeline": 5,
        "stage_velocity_benchmark": 10,
        "assigned_territory": "Sul - Mid-Market",
    }
    tenant_ctx = {"access_token": "webhook-test-token"}

    event_result = handle_webhook("deal.propertyChange", webhook_payload, tenant_ctx)

    assert event_result["handled"] is True
    assert event_result["event_type"] == "deal.propertyChange"
    assert event_result["triggered_action"] == "sync_hubspot_deal_properties"
    assert "timestamp" in event_result
    assert event_result["execution_result"]["action"] == "sync_hubspot_deal_properties"
    assert event_result["execution_result"]["status"] == "success"


def test_boundary_and_invalid_values():
    """
    Test 4: Verify boundary, zero, and invalid value resilience across
    inputs (invalid CNPJ, zero capital, unknown actions, and type errors).
    """
    # 1. Invalid CNPJ check and fallback warning on unknown action
    invalid_payload = {
        "cnpj": "00.000.000/0000-00",
        "capital_social": 0.0,
        "situacao_cadastral": "BAIXADA",
    }
    res = execute_action("unknown_action_type", invalid_payload, {})

    assert res["action"] == "enrich_company_cnpj"
    assert res["status"] == "warning"
    assert res["is_valid_cnpj"] is False
    assert res["revops_enrichment"]["company_tier"] == "Micro/Startup"
    assert res["revops_enrichment"]["enrichment_confidence_score"] == 40.0
    assert "fallback_warning" in res

    # 2. Invalid payload type raising ValueError in execute_action
    with pytest.raises(ValueError, match="Payload must be a dictionary."):
        execute_action("enrich_company_cnpj", "not-a-dict", {})  # type: ignore

    # 3. Invalid tenant_ctx type raising ValueError in execute_action
    with pytest.raises(ValueError, match="Tenant context must be a dictionary."):
        execute_action("enrich_company_cnpj", {}, "not-a-dict")  # type: ignore

    # 4. Invalid webhook payload raising ValueError in handle_webhook
    with pytest.raises(ValueError, match="Webhook payload must be a dictionary."):
        handle_webhook("company.creation", "not-a-dict", {})  # type: ignore