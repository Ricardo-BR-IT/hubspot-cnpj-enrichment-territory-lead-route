# HubSpot CNPJ Enrichment & Territory Lead Router (HUBSPOT)

Instantly enriches Brazilian companies in HubSpot with Receita Federal CNPJ data (capital social, CNAE, active status) and automatically routes inbound leads to account executives using deterministic geographic and segment rules.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/hubspot/hubspot-cnpj-enrichment-territory-lead-route
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/hubspot/hubspot-cnpj-enrichment-territory-lead-route/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/hubspot/hubspot-cnpj-enrichment-territory-lead-route`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/hubspot-cnpj-enrichment-territory-lead-route/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
