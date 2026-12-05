# Nuvemshop B2B CNPJ-Tax-Shield (NUVEMSHOP)

Automatiza a validação de CNPJ via Receita Federal e aplica automaticamente a substituição tributária (ICMS-ST) ou alíquota interestadual baseada no CNAE do comprador, evitando prejuízos fiscais em pedidos de atacado.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/nuvemshop/nuvemshop-b2b-cnpj-tax-shield
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/nuvemshop/nuvemshop-b2b-cnpj-tax-shield/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/nuvemshop/nuvemshop-b2b-cnpj-tax-shield`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/nuvemshop-b2b-cnpj-tax-shield/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
