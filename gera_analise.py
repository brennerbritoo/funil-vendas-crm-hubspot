"""Calcula funil, CPL, CPA e forecast e gera os gráficos.  python gera_analise.py"""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

AQUI = Path(__file__).parent
IMG = AQUI / "imagens"
IMG.mkdir(exist_ok=True)
SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, CRIT = "#2a78d6", "#eb6834", "#d03b3b"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
                     "xtick.color": INK2, "ytick.color": INK2, "figure.facecolor": SURF,
                     "axes.facecolor": SURF, "savefig.facecolor": SURF, "savefig.dpi": 200})
MESES = {"07": "jul", "08": "ago", "09": "set", "10": "out", "11": "nov", "12": "dez"}


def rs(v):
    return "R$ " + f"{v:,.0f}".replace(",", ".")


def limpa(ax):
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    ax.set_axisbelow(True)


leads = pd.read_csv(AQUI / "dados" / "leads.csv")
inv = pd.read_csv(AQUI / "dados" / "investimento_marketing.csv")
con = sqlite3.connect(":memory:")
leads.to_sql("leads", con, index=False)
inv.to_sql("investimento", con, index=False)

sql = (AQUI / "consultas_sql.sql").read_text(encoding="utf-8")
consultas = [c for c in sql.split(";") if "SELECT" in c]
canal, mensal = (pd.read_sql(c, con) for c in consultas)
canal["cpl"] = canal.investimento / canal.leads
canal["cpa"] = canal.investimento / canal.fechados
canal["ticket"] = canal.receita / canal.fechados
canal["retorno"] = canal.receita / canal.investimento

total = len(leads)
q = leads.etapa_funil.isin(["Qualificado", "Proposta", "Fechado"]).sum()
p = leads.etapa_funil.isin(["Proposta", "Fechado"]).sum()
f = (leads.etapa_funil == "Fechado").sum()

# forecast: média móvel dos últimos 3 meses
prev_fech = mensal.fechados.tail(3).mean()
prev_rec = mensal.receita.tail(3).mean()
abertas = leads[leads.etapa_funil == "Proposta"].valor_proposta.sum()
perdidos = (leads.etapa_funil == "Perdido").sum()
pipe_min, pipe_max = abertas * f / p, abertas * f / (f + perdidos)
erro = np.mean([abs(mensal.fechados[i - 3:i].mean() - mensal.fechados[i]) / mensal.fechados[i]
                for i in range(3, len(mensal))])

print(canal.round(2).to_string(index=False))
print(mensal.to_string(index=False))
print(f"funil {total} {q} {p} {f} | forecast/mês {prev_fech:.1f} fech, {rs(prev_rec)} | "
      f"erro {erro:.0%} | pipeline {rs(abertas)} -> {rs(pipe_min)} a {rs(pipe_max)}")


def funil(ax):
    nomes, val = ["Lead", "Qualificado", "Proposta", "Fechado"], [total, q, p, f]
    y = np.arange(4)[::-1]
    ax.barh(y, val, left=[(total - v) / 2 for v in val], color=BLUE, height=.65)
    ax.set_yticks(y, nomes)
    for i, (yy, v) in enumerate(zip(y, val)):
        taxa = "" if i == 0 else f"  ({v / val[i - 1]:.1%} da anterior)".replace(".", ",")
        ax.text(total / 2 + v / 2 + 10, yy, f"{v}{taxa}", va="center", color=INK)
    ax.set_xlim(0, total * 1.35)
    ax.set_xticks([])
    limpa(ax)
    ax.spines["bottom"].set_visible(False)
    ax.set_title("Funil de vendas (jul a dez/2026)", loc="left")


def barras(ax, col, titulo, destaque=None):
    d = canal.sort_values(col, ascending=False)
    cores = [CRIT if c == destaque else BLUE for c in d.canal]
    ax.barh(d.canal, d[col], color=cores, height=.6)
    for i, v in enumerate(d[col]):
        ax.text(v + d[col].max() * .02, i, rs(v), va="center", color=INK)
    ax.set_xlim(0, d[col].max() * 1.2)
    ax.set_xticks([])
    limpa(ax)
    ax.set_title(titulo, loc="left")


def forecast(ax):
    x = [MESES[m[-2:]] for m in mensal.mes]
    prox = ["jan/27", "fev/27", "mar/27"]
    ax.bar(x, mensal.fechados, color=BLUE, width=.6, label="Realizado")
    ax.bar(prox, [prev_fech] * 3, color=ORANGE, width=.6, label="Forecast (média de 3 meses)")
    base = mensal.fechados.tail(3)
    ax.errorbar(prox, [prev_fech] * 3, yerr=[[prev_fech * erro] * 3, [prev_fech * erro] * 3],
                fmt="none", ecolor=INK2, capsize=4, label="Faixa de erro do teste")
    for i, v in enumerate(list(mensal.fechados) + [prev_fech] * 3):
        ax.text(i, .5, f"{v:.0f}" if i < 6 else f"{v:.1f}".replace(".", ","),
                ha="center", color="white", fontweight="bold")
    ax.set_ylim(0, 22)
    ax.grid(axis="y", color=GRID)
    ax.legend(frameon=False, loc="upper left", fontsize=8)
    limpa(ax)
    ax.set_title("Vendas fechadas por mês de entrada do lead", loc="left")


def salva(nome, desenho, tamanho=(8, 4.2)):
    fig, ax = plt.subplots(figsize=tamanho)
    desenho(ax)
    fig.tight_layout()
    fig.savefig(IMG / nome)
    plt.close(fig)


salva("01_funil.png", funil)
salva("02_cpl.png", lambda a: barras(a, "cpl", "CPL por canal", "Google Ads"))
salva("03_cpa.png", lambda a: barras(a, "cpa", "CPA por canal", "Google Ads"))
salva("04_forecast.png", forecast)

fig = plt.figure(figsize=(13, 8.4))
g = fig.add_gridspec(3, 2, height_ratios=[.45, 2, 2], hspace=.4, wspace=.3,
                     left=.08, right=.97, top=.88, bottom=.05)
fig.suptitle("Painel do Funil Comercial  ·  CRM HubSpot  ·  jul a dez/2026", x=.04, ha="left",
             fontsize=17, fontweight="bold")
fig.text(.04, .915, "Base fictícia criada para estudo", color=INK2)
cab = fig.add_subplot(g[0, :])
cab.axis("off")
kpis = [("Leads", str(total)), ("Vendas", str(f)), ("Conversão", f"{f / total:.1%}".replace(".", ",")),
        ("Investimento", rs(canal.investimento.sum())), ("Receita fechada", rs(canal.receita.sum())),
        ("Forecast 1º tri", f"{prev_fech * 3:.0f} vendas")]
for i, (n, v) in enumerate(kpis):
    cab.text(i / 6, .75, n, color=INK2, transform=cab.transAxes)
    cab.text(i / 6, .05, v, fontsize=17, fontweight="bold", transform=cab.transAxes)
funil(fig.add_subplot(g[1, 0]))
forecast(fig.add_subplot(g[1, 1]))
barras(fig.add_subplot(g[2, 0]), "cpl", "CPL por canal", "Google Ads")
barras(fig.add_subplot(g[2, 1]), "cpa", "CPA por canal", "Google Ads")
fig.savefig(IMG / "00_painel.png")
