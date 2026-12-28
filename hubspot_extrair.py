"""Extrai os leads do HubSpot pela API (CRM v3) e grava dados/leads.csv.

Uso (PowerShell), com um token que tenha o escopo crm.objects.contacts.read:
    $env:HUBSPOT_TOKEN = "cole-o-token-aqui"
    python hubspot_extrair.py
O token fica só na variável de ambiente: nunca grave no código nem no GitHub.
"""
import os
import sys
from pathlib import Path

import pandas as pd
import requests

BASE = "https://api.hubapi.com"
# coluna do CSV -> rótulo da propriedade no HubSpot
CAMPOS = {
    "data_entrada": "Data de Entrada",
    "canal": "Canal de Origem",
    "etapa_funil": "Etapa do Funil",
    "valor_proposta": "Valor da Proposta",
}


def main():
    token = os.environ.get("HUBSPOT_TOKEN")
    if not token:
        sys.exit("Defina a variável de ambiente HUBSPOT_TOKEN antes de rodar.")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {token}"

    def get(caminho, **params):
        r = s.get(BASE + caminho, params=params, timeout=30)
        r.raise_for_status()
        return r.json()

    # descobre o nome interno de cada propriedade pelo rótulo
    props = get("/crm/v3/properties/contacts")["results"]
    nomes = {p["label"].strip().lower(): p["name"] for p in props}
    faltam = [r for r in CAMPOS.values() if r.lower() not in nomes]
    if faltam:
        sys.exit(f"Propriedades não encontradas no HubSpot: {faltam}")
    interno = {col: nomes[rotulo.lower()] for col, rotulo in CAMPOS.items()}

    linhas, depois = [], None
    while True:  # a API devolve no máximo 100 contatos por página
        params = {"limit": 100, "properties": ",".join(interno.values())}
        if depois:
            params["after"] = depois
        pagina = get("/crm/v3/objects/contacts", **params)
        for contato in pagina["results"]:
            p = contato["properties"]
            if p.get(interno["canal"]):  # ignora contatos que não são do funil
                linha = {"lead_id": contato["id"]}
                linha.update({col: p.get(n) for col, n in interno.items()})
                linhas.append(linha)
        depois = pagina.get("paging", {}).get("next", {}).get("after")
        if not depois:
            break

    if not linhas:
        sys.exit("Nenhum lead com Canal de Origem. Importe a base antes.")
    df = pd.DataFrame(linhas)
    df["data_entrada"] = df["data_entrada"].str[:10]
    destino = Path(__file__).parent / "dados" / "leads.csv"
    df.to_csv(destino, index=False, encoding="utf-8")
    print(f"{len(df)} leads gravados em {destino}")


if __name__ == "__main__":
    main()
