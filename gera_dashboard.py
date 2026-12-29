"""Gera o dashboard interativo (docs/index.html) a partir dos CSVs.  python gera_dashboard.py"""
import json
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).parent
leads = pd.read_csv(AQUI / "dados" / "leads.csv")
inv = pd.read_csv(AQUI / "dados" / "investimento_marketing.csv")

# só dados agregados vão para a página (nenhum identificador de lead)
leads["mes"] = leads.data_entrada.str[:7]
agg = (leads.groupby(["mes", "canal", "etapa_funil"])
       .agg(n=("etapa_funil", "size"), v=("valor_proposta", "sum")).reset_index())
dados = {
    "leads": [[r.mes, r.canal, r.etapa_funil, int(r.n), round(float(r.v), 2)] for r in agg.itertuples()],
    "inv": [[r.mes, r.canal, float(r.investimento)] for r in inv.itertuples()],
}

HTML = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Funil de Vendas · Dashboard</title>
<style>
:root{--page:#f4f3ef;--card:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--line:#e4e3df;--blue:#2a78d6;--orange:#eb6834;--muted:#b9b8b3}
@media (prefers-color-scheme:dark){:root{--page:#111110;--card:#1a1a19;--ink:#fff;--ink2:#c3c2b7;--line:#33332f;--blue:#3987e5;--orange:#d95926;--muted:#55544f}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.45 system-ui,"Segoe UI",sans-serif}
main{max-width:1080px;margin:0 auto;padding:24px 16px 48px}
h1{font-size:24px;margin:0}h2{font-size:16px;margin:0 0 12px}
p.sub,.nota{color:var(--ink2);margin:4px 0}.nota{font-size:13px;margin-top:10px}
a{color:var(--blue)}
.filtros{display:flex;flex-wrap:wrap;gap:12px;margin:18px 0}
label{display:flex;flex-direction:column;font-size:12px;color:var(--ink2);gap:4px}
select,button{font:inherit;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 10px}
button{cursor:pointer;align-self:flex-end}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;min-width:0}
.kpis .card span{font-size:12px;color:var(--ink2)}.kpis .card b{display:block;font-size:22px}
.grade{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,460px),1fr));gap:12px;margin-top:12px}
.lin{display:grid;grid-template-columns:96px 1fr 132px;gap:8px;align-items:center;margin:8px 0;font-size:13px}
.trilho{height:22px;display:flex}.funil .trilho{justify-content:center}
.barra{height:100%;background:var(--blue);border-radius:4px;min-width:2px}
.apagada{background:var(--muted)}
.colunas{display:flex;align-items:flex-end;gap:6px;height:220px;border-bottom:1px solid var(--line)}
.col{flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;font-size:12px}
.col div{width:100%;max-width:34px;background:var(--blue);border-radius:4px 4px 0 0}
.col.prev div{background:var(--orange)}.col.fora div{opacity:.35}
.eixo{display:flex;gap:6px;font-size:11px;color:var(--ink2)}.eixo span{flex:1;text-align:center}
.legenda{display:flex;gap:16px;font-size:12px;color:var(--ink2);margin-bottom:8px}
.legenda i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px;background:var(--blue)}
.legenda i.o{background:var(--orange)}
.tabela{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:7px 8px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}th{color:var(--ink2);font-weight:600}
.sim{display:grid;grid-template-columns:96px 1fr 150px;gap:10px;align-items:center;margin:8px 0;font-size:13px}
input[type=range]{width:100%;accent-color:var(--blue)}
#dica{position:fixed;pointer-events:none;background:var(--ink);color:var(--card);padding:6px 9px;border-radius:6px;font-size:12px;display:none;z-index:9;white-space:pre-line}
</style>
</head>
<body>
<main>
<h1>Funil de Vendas · CRM HubSpot</h1>
<p class="sub">Base fictícia criada para estudo. Leads extraídos pela API do HubSpot, jul a dez/2026.
<a href="https://github.com/brennerbritoo/funil-vendas-crm-hubspot">Código</a> ·
<a href="https://medium.com/@brenner.britoo/funil-de-vendas-no-hubspot-cpl-cpa-e-forecast-para-decidir-onde-investir-c9dc9e05f6d9">Artigo</a></p>
<div class="filtros">
  <label>Canal<select id="canal"></select></label>
  <label>De<select id="de"></select></label>
  <label>Até<select id="ate"></select></label>
  <button id="limpar">Limpar filtros</button>
</div>
<div class="kpis" id="kpis"></div>
<div class="grade">
  <section class="card"><h2>Funil de vendas</h2><div id="funil" class="funil"></div></section>
  <section class="card"><h2>Vendas por mês de entrada do lead</h2>
    <div class="legenda"><span><i></i>Realizado</span><span><i class="o"></i>Forecast</span></div>
    <div class="colunas" id="meses"></div><div class="eixo" id="eixo"></div><p class="nota" id="notaPrev"></p></section>
  <section class="card"><h2>CPL (custo por lead)</h2><div id="cpl"></div></section>
  <section class="card"><h2>CPA (custo por cliente)</h2><div id="cpa"></div></section>
</div>
<section class="card" style="margin-top:12px"><h2>Comparativo por canal</h2><div class="tabela"><table id="tab"></table></div></section>
<section class="card" style="margin-top:12px"><h2>Simulador de verba mensal</h2>
  <div id="sim"></div><p id="simRes"></p>
  <p class="nota">Estimativa simples: supõe que o CPA de cada canal continua igual quando a verba muda. Na prática, canais como Indicação não crescem na mesma proporção do investimento.</p></section>
</main>
<div id="dica"></div>
<script>
const D = __DADOS__;
const $ = id => document.getElementById(id);
const NOMES = ["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"];
const nomeMes = m => NOMES[+m.slice(5) - 1] + "/" + m.slice(2, 4);
const meses = [...new Set(D.leads.map(r => r[0]))].sort();
const canais = [...new Set(D.leads.map(r => r[1]))].sort();
const num = (v, c = 0) => v.toLocaleString("pt-BR", {minimumFractionDigits: c, maximumFractionDigits: c});
const rs = v => isFinite(v) ? "R$ " + num(v) : "sem vendas";
const soma = a => a.reduce((x, y) => x + y, 0);

function resumo(canal, de, ate) {
  const ok = r => (!canal || r[1] === canal) && r[0] >= de && r[0] <= ate;
  const l = D.leads.filter(ok), n = (...e) => soma(l.filter(r => !e.length || e.includes(r[2])).map(r => r[3]));
  const val = e => soma(l.filter(r => r[2] === e).map(r => r[4]));
  const s = {leads: n(), q: n("Qualificado","Proposta","Fechado"), p: n("Proposta","Fechado"), f: n("Fechado"),
    perdidos: n("Perdido"), receita: val("Fechado"), abertas: val("Proposta"), inv: soma(D.inv.filter(ok).map(r => r[2]))};
  s.cpl = s.inv / s.leads; s.cpa = s.inv / s.f; s.ret = s.receita / s.inv; s.conv = s.f / s.leads;
  return s;
}

function barras(alvo, itens, total) {
  const max = Math.max(...itens.map(i => isFinite(i.v) ? i.v : 0)) || 1;
  $(alvo).innerHTML = itens.map(i => `<div class="lin" data-dica="${i.dica}"><span>${i.nome}</span>
    <span class="trilho"><span class="barra ${i.apagada ? "apagada" : ""}" style="width:${isFinite(i.v) ? i.v / max * 100 : 0}%"></span></span>
    <span>${i.rotulo}</span></div>`).join("");
}

function desenha() {
  const canal = $("canal").value, de = $("de").value, ate = $("ate").value;
  const s = resumo(canal, de, ate);
  $("kpis").innerHTML = [["Leads", num(s.leads)], ["Vendas", num(s.f)], ["Conversão", num(s.conv * 100, 1) + "%"],
    ["Investimento", rs(s.inv)], ["Receita fechada", rs(s.receita)], ["CPL", rs(s.cpl)], ["CPA", rs(s.cpa)],
    ["Retorno por R$ 1", "R$ " + num(s.ret, 2)]]
    .map(([a, b]) => `<div class="card"><span>${a}</span><b>${b}</b></div>`).join("");

  const et = [["Lead", s.leads], ["Qualificado", s.q], ["Proposta", s.p], ["Fechado", s.f]];
  barras("funil", et.map(([nome, v], i) => {
    const taxa = i && et[i - 1][1] ? num(v / et[i - 1][1] * 100, 1) + "% da anterior" : "";
    return {nome, v, rotulo: num(v) + (taxa ? " · " + num(v / et[i - 1][1] * 100, 1) + "%" : ""), dica: `${nome}: ${num(v)}\n${taxa}`};
  }));

  // forecast: média dos 3 últimos meses (do canal escolhido); faixa = erro do mesmo método no passado
  const hist = meses.map(m => resumo(canal, m, m).f);
  const media = soma(hist.slice(-3)) / 3;
  const erros = hist.map((v, i) => i >= 3 && v ? Math.abs(soma(hist.slice(i - 3, i)) / 3 - v) / v : null).filter(e => e !== null);
  const erro = erros.length ? soma(erros) / erros.length : 0;
  const ult = meses[meses.length - 1];
  const prox = [1, 2, 3].map(k => { const d = new Date(+ult.slice(0, 4), +ult.slice(5) - 1 + k, 1);
    return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0"); });
  const colunas = meses.map((m, i) => ({m, v: hist[i], fora: m < de || m > ate}))
    .concat(prox.map(m => ({m, v: media, prev: true})));
  const max = Math.max(...colunas.map(c => c.v)) || 1;
  $("meses").innerHTML = colunas.map(c => `<div class="col ${c.prev ? "prev" : ""} ${c.fora ? "fora" : ""}"
    data-dica="${nomeMes(c.m)}: ${num(c.v, c.prev ? 1 : 0)} vendas${c.prev ? " (previsão)" : ""}">
    <span>${num(c.v, c.prev ? 1 : 0)}</span><div style="height:${c.v / max * 85}%"></div></div>`).join("");
  $("eixo").innerHTML = colunas.map(c => `<span>${nomeMes(c.m)}</span>`).join("");
  $("notaPrev").textContent = `Previsão de ${num(media * 3)} vendas no trimestre (média móvel de 3 meses). Erro médio do método no passado: ${num(erro * 100)}%. O forecast usa todo o histórico, não só o período filtrado.`;

  const porCanal = canais.map(c => ({c, ...resumo(c, de, ate)}));
  for (const k of ["cpl", "cpa"])
    barras(k, [...porCanal].sort((a, b) => b[k] - a[k]).map(x => ({nome: x.c, v: x[k], rotulo: rs(x[k]),
      apagada: canal && canal !== x.c, dica: `${x.c}\n${k.toUpperCase()}: ${rs(x[k])}\nInvestimento: ${rs(x.inv)}`})));

  $("tab").innerHTML = "<tr><th>Canal</th><th>Investimento</th><th>Leads</th><th>Vendas</th><th>Conversão</th><th>CPL</th><th>CPA</th><th>Receita</th><th>Retorno</th><th>Propostas abertas</th></tr>" +
    porCanal.filter(x => !canal || x.c === canal).map(x => `<tr><td>${x.c}</td><td>${rs(x.inv)}</td><td>${num(x.leads)}</td><td>${num(x.f)}</td>
    <td>${num(x.conv * 100, 1)}%</td><td>${rs(x.cpl)}</td><td>${rs(x.cpa)}</td><td>${rs(x.receita)}</td><td>${num(x.ret, 2)}</td><td>${rs(x.abertas)}</td></tr>`).join("");
}

// simulador: parte da verba média mensal de cada canal
const base = canais.map(c => ({c, ...resumo(c, meses[0], meses[meses.length - 1])}));
function simula() {
  let verba = 0, vendas = 0, vendasHoje = 0, verbaHoje = 0;
  base.forEach((x, i) => {
    const v = +$("s" + i).value, atual = x.inv / meses.length;
    $("o" + i).textContent = `${rs(v)} (${v >= atual ? "+" : ""}${num((v / atual - 1) * 100)}%)`;
    verba += v; verbaHoje += atual;
    if (x.f) { vendas += v / x.cpa; vendasHoje += atual / x.cpa; }
  });
  $("simRes").innerHTML = `Verba total: <b>${rs(verba)}</b> por mês (hoje ${rs(verbaHoje)}). Vendas estimadas: <b>${num(vendas, 1)}</b> por mês (hoje ${num(vendasHoje, 1)}).`;
}
function montaSim() {
  $("sim").innerHTML = base.map((x, i) => { const atual = Math.round(x.inv / meses.length);
    return `<div class="sim"><label for="s${i}">${x.c}</label><input type="range" id="s${i}" min="0" max="${atual * 2}" step="1" value="${atual}"><span id="o${i}"></span></div>`; }).join("");
  base.forEach((_, i) => $("s" + i).oninput = simula);
  simula();
}

$("canal").innerHTML = '<option value="">Todos</option>' + canais.map(c => `<option>${c}</option>`).join("");
$("de").innerHTML = $("ate").innerHTML = meses.map(m => `<option value="${m}">${nomeMes(m)}</option>`).join("");
function limpa() { $("canal").value = ""; $("de").value = meses[0]; $("ate").value = meses[meses.length - 1]; desenha(); montaSim(); }
$("limpar").onclick = limpa;
$("canal").onchange = desenha;
$("de").onchange = () => { if ($("ate").value < $("de").value) $("ate").value = $("de").value; desenha(); };
$("ate").onchange = () => { if ($("ate").value < $("de").value) $("de").value = $("ate").value; desenha(); };
document.addEventListener("pointermove", e => {
  const el = e.target.closest("[data-dica]"), d = $("dica");
  d.style.display = el ? "block" : "none";
  if (el) { d.textContent = el.dataset.dica.trim();
    d.style.left = Math.min(e.clientX + 12, innerWidth - d.offsetWidth - 8) + "px"; d.style.top = e.clientY + 14 + "px"; }
});
limpa();
</script>
</body>
</html>
"""

saida = AQUI / "docs" / "index.html"
saida.parent.mkdir(exist_ok=True)
saida.write_text(HTML.replace("__DADOS__", json.dumps(dados, ensure_ascii=False)), encoding="utf-8")
print(f"gerado: {saida} ({len(leads)} leads)")
