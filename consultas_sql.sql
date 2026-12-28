-- Indicadores por canal (o investimento é somado antes do JOIN para não duplicar)
SELECT l.canal, i.investimento, l.leads, l.fechados, l.receita
FROM (SELECT canal,
             COUNT(*) AS leads,
             SUM(CASE WHEN etapa_funil = 'Fechado' THEN 1 ELSE 0 END) AS fechados,
             SUM(CASE WHEN etapa_funil = 'Fechado' THEN valor_proposta ELSE 0 END) AS receita
      FROM leads GROUP BY canal) AS l
JOIN (SELECT canal, SUM(investimento) AS investimento
      FROM investimento GROUP BY canal) AS i ON i.canal = l.canal;

-- Evolução mensal, pelo mês de entrada do lead
SELECT substr(data_entrada, 1, 7) AS mes,
       COUNT(*) AS leads,
       SUM(CASE WHEN etapa_funil = 'Fechado' THEN 1 ELSE 0 END) AS fechados,
       SUM(CASE WHEN etapa_funil = 'Fechado' THEN valor_proposta ELSE 0 END) AS receita
FROM leads GROUP BY mes ORDER BY mes
