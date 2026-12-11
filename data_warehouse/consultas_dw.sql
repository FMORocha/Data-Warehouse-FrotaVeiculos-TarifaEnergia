-- =============================================================================
-- CONSULTAS ANALÍTICAS DO DATA WAREHOUSE (dw_frota)
-- Tema: Frota de Veículos Eletrificados vs. Tarifas de Energia Elétrica (ANEEL)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. Evolução anual da frota eletrificada vs. tarifa média (R$/MWh e R$/kWh)
-- Objetivo: Comparar a frota eletrificada (último mês de cada ano)
--           com a média anual da Tarifa de Aplicação (MWh).
-- -----------------------------------------------------------------------------
WITH frota_mes AS (
    SELECT t.ano, t."mesNumero", SUM(fv."qtdVendas") AS qtd_eletrificados
    FROM fato_vendas fv
    JOIN dim_tempo t ON t."idTempo" = fv."idTempo"
    JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
    WHERE m."grupoEnergetico" = 'ELETRIFICADO'
    GROUP BY t.ano, t."mesNumero"
),
frota_ano AS (
    SELECT DISTINCT ON (ano) ano, qtd_eletrificados AS total_eletrificados
    FROM frota_mes
    ORDER BY ano, "mesNumero" DESC
),
tarifa_ano AS (
    SELECT t.ano,
           ROUND(AVG(ft."valorTarifaTotal")::numeric, 2) AS tarifa_media_mwh,
           ROUND(AVG(ft."valorTarifaKWh")::numeric, 4) AS tarifa_media_kwh
    FROM fato_tarifa ft
    JOIN dim_tempo t ON t."idTempo" = ft."idTempo"
    JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
    WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
      AND e."unidadeTerciaria" = 'MWH'
    GROUP BY t.ano
)
SELECT f.ano, f.total_eletrificados, ta.tarifa_media_mwh, ta.tarifa_media_kwh
FROM frota_ano f
JOIN tarifa_ano ta ON ta.ano = f.ano
ORDER BY f.ano;

-- -----------------------------------------------------------------------------
-- 2. Evolução mensal: Frota eletrificada vs. TE e TUSD separados (R$/MWh)
-- Objetivo: Acompanhar mês a mês a frota eletrificada e os dois componentes
--           da Tarifa de Aplicação (Energia vs. Distribuição).
-- -----------------------------------------------------------------------------
WITH frota_mes AS (
    SELECT t.ano, t."mesNumero", SUM(fv."qtdVendas") AS qtd_eletrificados
    FROM fato_vendas fv
    JOIN dim_tempo t ON t."idTempo" = fv."idTempo"
    JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
    WHERE m."grupoEnergetico" = 'ELETRIFICADO'
    GROUP BY t.ano, t."mesNumero"
),
tarifa_mes AS (
    SELECT t.ano, t."mesNumero",
           ROUND(AVG(ft."valorTE")::numeric, 2) AS media_te,
           ROUND(AVG(ft."valorTUSD")::numeric, 2) AS media_tusd,
           ROUND(AVG(ft."valorTarifaTotal")::numeric, 2) AS media_total_mwh,
           ROUND(AVG(ft."valorTarifaKWh")::numeric, 4) AS media_kwh
    FROM fato_tarifa ft
    JOIN dim_tempo t ON t."idTempo" = ft."idTempo"
    JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
    WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
      AND e."unidadeTerciaria" = 'MWH'
    GROUP BY t.ano, t."mesNumero"
)
SELECT f.ano, f."mesNumero", f.qtd_eletrificados,
       tm.media_te, tm.media_tusd, tm.media_total_mwh, tm.media_kwh
FROM frota_mes f
JOIN tarifa_mes tm ON tm.ano = f.ano AND tm."mesNumero" = f."mesNumero"
ORDER BY f.ano, f."mesNumero";

-- -----------------------------------------------------------------------------
-- 3. Correlação de Pearson entre frota eletrificada e tarifa média (sem produto cartesiano)
-- Objetivo: Medir a associação linear entre a série mensal de eletrificados
--           e a série mensal da Tarifa de Aplicação (R$/kWh).
-- -----------------------------------------------------------------------------
WITH vendas_tempo AS (
    SELECT fv."idTempo", SUM(fv."qtdVendas") AS qtd_eletrificados
    FROM fato_vendas fv
    JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
    WHERE m."grupoEnergetico" = 'ELETRIFICADO'
    GROUP BY fv."idTempo"
),
tarifa_tempo AS (
    SELECT ft."idTempo", AVG(ft."valorTarifaKWh") AS tarifa_kwh
    FROM fato_tarifa ft
    JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
    WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
      AND e."unidadeTerciaria" = 'MWH'
    GROUP BY ft."idTempo"
),
serie AS (
    SELECT t."idTempo", v.qtd_eletrificados, tf.tarifa_kwh
    FROM dim_tempo t
    JOIN vendas_tempo v ON v."idTempo" = t."idTempo"
    JOIN tarifa_tempo tf ON tf."idTempo" = t."idTempo"
)
SELECT ROUND(CORR(qtd_eletrificados, tarifa_kwh)::numeric, 4) AS correlacao_pearson
FROM serie;

-- -----------------------------------------------------------------------------
-- 4. Variação percentual anual (YoY) da frota eletrificada vs. tarifa média
-- Objetivo: Comparar o ritmo de crescimento (%) ano a ano das duas séries
--           (usando o último mês de cada ano para a frota).
-- -----------------------------------------------------------------------------
WITH vendas_mes AS (
    SELECT t.ano, t."mesNumero", SUM(fv."qtdVendas") AS qtd_eletrificados
    FROM fato_vendas fv
    JOIN dim_tempo t ON t."idTempo" = fv."idTempo"
    JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
    WHERE m."grupoEnergetico" = 'ELETRIFICADO'
    GROUP BY t.ano, t."mesNumero"
),
vendas_ano AS (
    SELECT DISTINCT ON (ano) ano, qtd_eletrificados
    FROM vendas_mes
    ORDER BY ano, "mesNumero" DESC
),
tarifa_ano AS (
    SELECT t.ano, AVG(ft."valorTarifaKWh") AS tarifa_kwh
    FROM fato_tarifa ft
    JOIN dim_tempo t ON t."idTempo" = ft."idTempo"
    JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
    WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
      AND e."unidadeTerciaria" = 'MWH'
    GROUP BY t.ano
),
base AS (
    SELECT v.ano, v.qtd_eletrificados, tf.tarifa_kwh
    FROM vendas_ano v
    JOIN tarifa_ano tf ON tf.ano = v.ano
)
SELECT ano,
       qtd_eletrificados,
       ROUND(((qtd_eletrificados - LAG(qtd_eletrificados) OVER (ORDER BY ano)) * 100.0 /
              NULLIF(LAG(qtd_eletrificados) OVER (ORDER BY ano), 0))::numeric, 2) AS var_pct_frota,
       ROUND(tarifa_kwh::numeric, 4) AS tarifa_media_kwh,
       ROUND(((tarifa_kwh - LAG(tarifa_kwh) OVER (ORDER BY ano)) * 100.0 /
              NULLIF(LAG(tarifa_kwh) OVER (ORDER BY ano), 0))::numeric, 2) AS var_pct_tarifa
FROM base
ORDER BY ano;

-- -----------------------------------------------------------------------------
-- 5. Participação (%) de cada grupo energético na frota por ano
-- Objetivo: Mostrar quanto os veículos eletrificados representam do total da frota
--           no último mês de cada ano.
-- -----------------------------------------------------------------------------
WITH frota_mes AS (
    SELECT t.ano, t."mesNumero", m."grupoEnergetico", SUM(fv."qtdVendas") AS total_veiculos
    FROM fato_vendas fv
    JOIN dim_tempo t ON t."idTempo" = fv."idTempo"
    JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
    GROUP BY t.ano, t."mesNumero", m."grupoEnergetico"
),
ultimo_mes_ano AS (
    SELECT ano, MAX("mesNumero") AS ultimo_mes
    FROM frota_mes
    GROUP BY ano
)
SELECT f.ano,
       f."grupoEnergetico",
       f.total_veiculos,
       ROUND((f.total_veiculos * 100.0 / SUM(f.total_veiculos) OVER (PARTITION BY f.ano))::numeric, 4) AS pct_participacao
FROM frota_mes f
JOIN ultimo_mes_ano u ON u.ano = f.ano AND u.ultimo_mes = f."mesNumero"
ORDER BY f.ano, f.total_veiculos DESC;

-- -----------------------------------------------------------------------------
-- 6. Detalhamento anual por tipo exato de motorização eletrificada
-- Objetivo: Separar elétricos puros, híbridos, plug-in etc. no último mês de cada ano.
-- -----------------------------------------------------------------------------
WITH frota_mes AS (
    SELECT t.ano, t."mesNumero", m."tipoMotorizacao", SUM(fv."qtdVendas") AS total_veiculos
    FROM fato_vendas fv
    JOIN dim_tempo t ON t."idTempo" = fv."idTempo"
    JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
    WHERE m."grupoEnergetico" = 'ELETRIFICADO'
    GROUP BY t.ano, t."mesNumero", m."tipoMotorizacao"
),
ultimo_mes_ano AS (
    SELECT ano, MAX("mesNumero") AS ultimo_mes
    FROM frota_mes
    GROUP BY ano
)
SELECT f.ano, f."tipoMotorizacao", f.total_veiculos
FROM frota_mes f
JOIN ultimo_mes_ano u ON u.ano = f.ano AND u.ultimo_mes = f."mesNumero"
ORDER BY f.ano, f.total_veiculos DESC;

-- -----------------------------------------------------------------------------
-- 7. Top 10 distribuidoras com maior tarifa média de aplicação (R$/kWh)
-- Objetivo: Identificar as distribuidoras, suas UFs e regiões com maior tarifa.
-- -----------------------------------------------------------------------------
SELECT d."siglaDistribuidora",
       d."nomeDistribuidora",
       d.uf,
       d.regiao,
       COUNT(*) AS qtd_registros,
       ROUND(AVG(ft."valorTarifaTotal")::numeric, 2) AS media_total_mwh,
       ROUND(AVG(ft."valorTarifaKWh")::numeric, 4) AS media_kwh
FROM fato_tarifa ft
JOIN dim_distribuidora d ON d."idDistribuidora" = ft."idDistribuidora"
JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
  AND e."unidadeTerciaria" = 'MWH'
GROUP BY d."siglaDistribuidora", d."nomeDistribuidora", d.uf, d.regiao
ORDER BY media_kwh DESC
LIMIT 10;

-- -----------------------------------------------------------------------------
-- 8. Cruzamento por UF: Frota Eletrificada atual vs. Tarifa Residencial B1 (R$/kWh)
-- Objetivo: Comparar por estado onde há mais eletrificados vs. tarifa média.
-- -----------------------------------------------------------------------------
WITH frota_uf AS (
    SELECT l.uf, l."nomeEstado", l.regiao, SUM(fv."qtdVendas") AS qtd_eletrificados
    FROM fato_vendas fv
    JOIN dim_localidade l ON l."idLocalidade" = fv."idLocalidade"
    JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
    WHERE m."grupoEnergetico" = 'ELETRIFICADO'
      AND fv."idTempo" = (SELECT MAX("idTempo") FROM fato_vendas)
      AND l.uf <> 'NI'
    GROUP BY l.uf, l."nomeEstado", l.regiao
),
tarifa_uf AS (
    SELECT l.uf, ROUND(AVG(ft."valorTarifaKWh")::numeric, 4) AS tarifa_b1_kwh
    FROM fato_tarifa ft
    JOIN dim_localidade l ON l."idLocalidade" = ft."idLocalidade"
    JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
    WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
      AND e."unidadeTerciaria" = 'MWH'
      AND e.subgrupo = 'B1'
      AND e.classe = 'RESIDENCIAL'
      AND e.modalidade = 'CONVENCIONAL'
    GROUP BY l.uf
)
SELECT f.uf, f."nomeEstado", f.regiao, f.qtd_eletrificados, t.tarifa_b1_kwh
FROM frota_uf f
LEFT JOIN tarifa_uf t ON t.uf = f.uf
ORDER BY f.qtd_eletrificados DESC;

-- -----------------------------------------------------------------------------
-- 9. Evolução da tarifa residencial (Subgrupo B1 Convencional) por ano
-- Objetivo: Analisar especificamente a tarifa que afeta o consumidor residencial.
-- -----------------------------------------------------------------------------
SELECT t.ano,
       e.subgrupo,
       e.classe,
       ROUND(AVG(ft."valorTE")::numeric, 2) AS media_te_mwh,
       ROUND(AVG(ft."valorTUSD")::numeric, 2) AS media_tusd_mwh,
       ROUND(AVG(ft."valorTarifaTotal")::numeric, 2) AS tarifa_media_mwh,
       ROUND(AVG(ft."valorTarifaKWh")::numeric, 4) AS tarifa_media_kwh
FROM fato_tarifa ft
JOIN dim_tempo t ON t."idTempo" = ft."idTempo"
JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
  AND e."unidadeTerciaria" = 'MWH'
  AND e.subgrupo = 'B1'
  AND e.classe = 'RESIDENCIAL'
  AND e.modalidade = 'CONVENCIONAL'
GROUP BY t.ano, e.subgrupo, e.classe
ORDER BY t.ano;

-- -----------------------------------------------------------------------------
-- 10. Correlação entre frota eletrificada e tarifa residencial B1 (R$/kWh)
-- Objetivo: Verificar a associação usando apenas a tarifa residencial B1.
-- -----------------------------------------------------------------------------
WITH vendas_tempo AS (
    SELECT fv."idTempo", SUM(fv."qtdVendas") AS qtd_eletrificados
    FROM fato_vendas fv
    JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
    WHERE m."grupoEnergetico" = 'ELETRIFICADO'
    GROUP BY fv."idTempo"
),
tarifa_b1 AS (
    SELECT ft."idTempo", AVG(ft."valorTarifaKWh") AS tarifa_b1_kwh
    FROM fato_tarifa ft
    JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
    WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
      AND e."unidadeTerciaria" = 'MWH'
      AND e.subgrupo = 'B1'
      AND e.classe = 'RESIDENCIAL'
    GROUP BY ft."idTempo"
)
SELECT ROUND(CORR(v.qtd_eletrificados, tb.tarifa_b1_kwh)::numeric, 4) AS correlacao_b1
FROM vendas_tempo v
JOIN tarifa_b1 tb ON tb."idTempo" = v."idTempo";

-- -----------------------------------------------------------------------------
-- 11. Comparação por trimestre (Sazonalidade de tarifas vs. frota eletrificada)
-- Objetivo: Avaliar comportamento trimestral (último mês do trimestre para frota).
-- -----------------------------------------------------------------------------
WITH frota_mes AS (
    SELECT t.ano, t.trimestre, t."mesNumero", SUM(fv."qtdVendas") AS qtd_eletrificados
    FROM fato_vendas fv
    JOIN dim_tempo t ON t."idTempo" = fv."idTempo"
    JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
    WHERE m."grupoEnergetico" = 'ELETRIFICADO'
    GROUP BY t.ano, t.trimestre, t."mesNumero"
),
frota_tri AS (
    SELECT DISTINCT ON (ano, trimestre) ano, trimestre, qtd_eletrificados
    FROM frota_mes
    ORDER BY ano, trimestre, "mesNumero" DESC
),
tarifa_tri AS (
    SELECT t.ano, t.trimestre, ROUND(AVG(ft."valorTarifaKWh")::numeric, 4) AS tarifa_kwh
    FROM fato_tarifa ft
    JOIN dim_tempo t ON t."idTempo" = ft."idTempo"
    JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
    WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
      AND e."unidadeTerciaria" = 'MWH'
    GROUP BY t.ano, t.trimestre
)
SELECT f.ano, f.trimestre, f.qtd_eletrificados, tt.tarifa_kwh
FROM frota_tri f
JOIN tarifa_tri tt ON tt.ano = f.ano AND tt.trimestre = f.trimestre
ORDER BY f.ano, f.trimestre;

-- -----------------------------------------------------------------------------
-- 12. Comparação por Região (Frota Eletrificada atual vs. Tarifa média R$/kWh)
-- Objetivo: Visão macrorregional usando a dimensão conformada dim_localidade.
-- -----------------------------------------------------------------------------
WITH frota_reg AS (
    SELECT l.regiao, SUM(fv."qtdVendas") AS qtd_eletrificados
    FROM fato_vendas fv
    JOIN dim_localidade l ON l."idLocalidade" = fv."idLocalidade"
    JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
    WHERE m."grupoEnergetico" = 'ELETRIFICADO'
      AND fv."idTempo" = (SELECT MAX("idTempo") FROM fato_vendas)
      AND l.uf <> 'NI'
    GROUP BY l.regiao
),
tarifa_reg AS (
    SELECT l.regiao, ROUND(AVG(ft."valorTarifaKWh")::numeric, 4) AS tarifa_media_kwh
    FROM fato_tarifa ft
    JOIN dim_localidade l ON l."idLocalidade" = ft."idLocalidade"
    JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
    WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
      AND e."unidadeTerciaria" = 'MWH'
    GROUP BY l.regiao
)
SELECT f.regiao, f.qtd_eletrificados, t.tarifa_media_kwh
FROM frota_reg f
JOIN tarifa_reg t ON t.regiao = f.regiao
ORDER BY f.qtd_eletrificados DESC;

-- -----------------------------------------------------------------------------
-- 13. Quantidade de resoluções homologatórias da ANEEL por ano
-- Objetivo: Medir a frequência de reajustes/revisões tarifárias por ano.
-- -----------------------------------------------------------------------------
SELECT t.ano,
       COUNT(DISTINCT r."idResolucao") AS qtd_resolucoes,
       ROUND(AVG(ft."valorTarifaKWh")::numeric, 4) AS tarifa_media_kwh
FROM fato_tarifa ft
JOIN dim_tempo t ON t."idTempo" = ft."idTempo"
JOIN dim_resolucao r ON r."idResolucao" = ft."idResolucao"
JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
  AND e."unidadeTerciaria" = 'MWH'
GROUP BY t.ano
ORDER BY t.ano;

-- -----------------------------------------------------------------------------
-- 14. Tarifa média por Subgrupo Tarifário (A1, A2, A4, B1, B2, B3, etc.)
-- Objetivo: Comparar o nível tarifário entre alta e baixa tensão (Tarifa de Aplicação).
-- -----------------------------------------------------------------------------
SELECT e.subgrupo,
       e."unidadeTerciaria",
       COUNT(*) AS qtd_registros,
       ROUND(AVG(ft."valorTE")::numeric, 2) AS media_te,
       ROUND(AVG(ft."valorTUSD")::numeric, 2) AS media_tusd,
       ROUND(AVG(ft."valorTarifaTotal")::numeric, 2) AS media_total
FROM fato_tarifa ft
JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
GROUP BY e.subgrupo, e."unidadeTerciaria"
ORDER BY e."unidadeTerciaria", media_total DESC;

-- -----------------------------------------------------------------------------
-- 15. Proporção (%) de TE vs. TUSD na tarifa total por ano
-- Objetivo: Verificar se o aumento da tarifa veio mais da energia (TE) ou
--           do uso da rede de distribuição (TUSD).
-- -----------------------------------------------------------------------------
SELECT t.ano,
       ROUND(AVG(ft."valorTE")::numeric, 2) AS media_te,
       ROUND(AVG(ft."valorTUSD")::numeric, 2) AS media_tusd,
       ROUND((AVG(ft."valorTE") * 100.0 / NULLIF(AVG(ft."valorTarifaTotal"), 0))::numeric, 2) AS pct_te,
       ROUND((AVG(ft."valorTUSD") * 100.0 / NULLIF(AVG(ft."valorTarifaTotal"), 0))::numeric, 2) AS pct_tusd
FROM fato_tarifa ft
JOIN dim_tempo t ON t."idTempo" = ft."idTempo"
JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
  AND e."unidadeTerciaria" = 'MWH'
GROUP BY t.ano
ORDER BY t.ano;

-- -----------------------------------------------------------------------------
-- 16. Comparação de tarifa por Posto Tarifário (Ponta, Fora Ponta, Branco, etc.)
-- Objetivo: Avaliar diferença de custo por horário/posto tarifário.
-- -----------------------------------------------------------------------------
SELECT e."postoTarifario",
       COUNT(*) AS qtd_registros,
       ROUND(AVG(ft."valorTarifaKWh")::numeric, 4) AS media_kwh
FROM fato_tarifa ft
JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
  AND e."unidadeTerciaria" = 'MWH'
GROUP BY e."postoTarifario"
ORDER BY media_kwh DESC;

-- -----------------------------------------------------------------------------
-- 17. Comparação de tarifa por Modalidade Tarifária (Convencional, Branca, Azul, Verde)
-- Objetivo: Analisar impacto da modalidade na tarifa final.
-- -----------------------------------------------------------------------------
SELECT e.modalidade,
       COUNT(*) AS qtd_registros,
       ROUND(AVG(ft."valorTarifaKWh")::numeric, 4) AS media_kwh
FROM fato_tarifa ft
JOIN dim_estruturatarifaria e ON e."idEstruturaTarifaria" = ft."idEstruturaTarifaria"
WHERE e."baseTarifaria" = 'TARIFA DE APLICACAO'
  AND e."unidadeTerciaria" = 'MWH'
GROUP BY e.modalidade
ORDER BY media_kwh DESC;

-- -----------------------------------------------------------------------------
-- 18. Ranking de tipos de combustível na frota atual (último mês disponível)
-- Objetivo: Visão geral de todos os combustíveis cadastrados na dim_motorizacao
--           sem somar meses repetidos.
-- -----------------------------------------------------------------------------
SELECT m."grupoEnergetico",
       m."tipoMotorizacao",
       SUM(fv."qtdVendas") AS qtd_veiculos_atual
FROM fato_vendas fv
JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
WHERE fv."idTempo" = (SELECT MAX("idTempo") FROM fato_vendas)
GROUP BY m."grupoEnergetico", m."tipoMotorizacao"
ORDER BY qtd_veiculos_atual DESC;

-- -----------------------------------------------------------------------------
-- 19. Comparação do último mês disponível vs. primeiro mês disponível (Frota Eletrificada)
-- Objetivo: Medir o salto absoluto da frota eletrificada na série (2016 vs. 2026).
-- -----------------------------------------------------------------------------
WITH mensal AS (
    SELECT t."idTempo", t.ano, t."mesNumero", SUM(fv."qtdVendas") AS qtd_eletrificados
    FROM fato_vendas fv
    JOIN dim_tempo t ON t."idTempo" = fv."idTempo"
    JOIN dim_motorizacao m ON m."idMotorizacao" = fv."idMotorizacao"
    WHERE m."grupoEnergetico" = 'ELETRIFICADO'
    GROUP BY t."idTempo", t.ano, t."mesNumero"
)
SELECT
    (SELECT "idTempo" FROM mensal ORDER BY "idTempo" ASC LIMIT 1) AS primeiro_periodo,
    (SELECT qtd_eletrificados FROM mensal ORDER BY "idTempo" ASC LIMIT 1) AS qtd_inicial,
    (SELECT "idTempo" FROM mensal ORDER BY "idTempo" DESC LIMIT 1) AS ultimo_periodo,
    (SELECT qtd_eletrificados FROM mensal ORDER BY "idTempo" DESC LIMIT 1) AS qtd_final;

-- -----------------------------------------------------------------------------
-- 20. Auditoria de integridade do DW (contagem de linhas de todas as tabelas)
-- Objetivo: Validar rapidamente no PostgreSQL que as 7 dimensões e 2 fatos estão carregadas.
-- -----------------------------------------------------------------------------
SELECT 'dim_tempo' AS tabela, COUNT(*) AS linhas FROM dim_tempo
UNION ALL SELECT 'dim_localidade', COUNT(*) FROM dim_localidade
UNION ALL SELECT 'dim_motorizacao', COUNT(*) FROM dim_motorizacao
UNION ALL SELECT 'dim_veiculo', COUNT(*) FROM dim_veiculo
UNION ALL SELECT 'dim_distribuidora', COUNT(*) FROM dim_distribuidora
UNION ALL SELECT 'dim_estruturatarifaria', COUNT(*) FROM dim_estruturatarifaria
UNION ALL SELECT 'dim_resolucao', COUNT(*) FROM dim_resolucao
UNION ALL SELECT 'fato_vendas', COUNT(*) FROM fato_vendas
UNION ALL SELECT 'fato_tarifa', COUNT(*) FROM fato_tarifa;
