# funil-vendas-crm-hubspot

Funil de vendas, CPL, CPA, churn e forecast de uma empresa fictícia de certificação digital (base criada para estudo, leads de jul a dez/2026), com o CRM HubSpot.

**Dashboard interativo:** https://brennerbritoo.github.io/funil-vendas-crm-hubspot/

| Arquivo | Conteúdo |
|---|---|
| `hubspot_extrair.py` | Extrai os leads pela API do HubSpot para `dados/leads.csv` |
| `gera_analise.py` | Calcula os indicadores e o forecast e gera os gráficos |
| `consultas_sql.sql` | Consultas por canal e por mês |
| `importar_no_hubspot.csv` | Base fictícia para carregar no CRM |
| `dados/`, `imagens/` | Dados e gráficos |

## Como atualizar

```powershell
$env:HUBSPOT_TOKEN = "seu-token"
python hubspot_extrair.py
python gera_analise.py
python gera_dashboard.py
```

O token precisa do escopo `crm.objects.contacts.read` e nunca deve ser gravado no repositório.

Artigo completo no Medium: https://medium.com/@brenner.britoo/funil-de-vendas-no-hubspot-cpl-cpa-e-forecast-para-decidir-onde-investir-c9dc9e05f6d9
