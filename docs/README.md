# Documentação do Projeto — Frota Eletrificada & Tarifas de Energia

Projeto de Business Intelligence e Data Warehouse para analisar a relação temporal e regional entre a evolução da frota de veículos eletrificados (**Senatran**) e as tarifas de energia elétrica no Brasil (**ANEEL**).

---

## Estrutura da Documentação

- [01_modelo_multidimensional.md](./01_modelo_multidimensional.md) — Modelagem Constelação (2 Fatos e 7 Dimensões), chaves PK/FK e métricas.
- [02_processo_etl_e_transformacoes.md](./02_processo_etl_e_transformacoes.md) — Detalhamento do ETL (Extração, Staging, Saneamento, Carga, Validação e Logs).
- [03_roteiro_apresentacao.md](./03_roteiro_apresentacao.md) — Roteiro completo da apresentação (30 a 60 minutos).
- [04_roteiro_power_bi.md](./04_roteiro_power_bi.md) — Guia técnico do modelo, medidas DAX e estrutura para Power BI.
- [05_guia_pratico_power_bi.md](./05_guia_pratico_power_bi.md) — Guia passo a passo **clique a clique** para montar os 5 dashboards (Etapa 3) e aplicar/editar o tema dos slides.
- [06_dialogo_apresentacao_etapa3.md](./06_dialogo_apresentacao_etapa3.md) — Diálogo completo para apresentação em dupla (Etapa 3) com falas, ações na tela e respostas para perguntas do professor.
- [07_analise_resultados.md](./07_analise_resultados.md) — Análise detalhada dos principais resultados obtidos nos 5 dashboards, recomendações para tomada de decisão e roteiro de interações ao vivo no Power BI.
- [Antes_Depois.md](./Antes_Depois.md) — Mapeamento direto Dado Bruto → Data Warehouse.
- [imagens/modelo_constelacao_dw.png](./imagens/modelo_constelacao_dw.png) — Diagrama visual do Modelo Constelação.
- [imagens/tabela_antes_depois_dw.png](./imagens/tabela_antes_depois_dw.png) — Imagem resumo do mapeamento para apresentação.
- [../dashboards/FrotasEntregaFinal.pbit](../dashboards/FrotasEntregaFinal.pbit) — Template do Power BI com os 5 dashboards.
- [../dashboards/tema_etapa1_slides.json](../dashboards/tema_etapa1_slides.json) — Tema customizável com a paleta de cores do `Slide etapa1 TEBD2.pdf`.
- [../data_warehouse/consultas_dw.sql](../data_warehouse/consultas_dw.sql) — 20 consultas SQL analíticas e de auditoria para PostgreSQL.

---

## Atendimento aos Requisitos do Trabalho

| Requisito | Como foi atendido |
| :--- | :--- |
| **1. Data Warehouse** | Estrutura multidimensional em `data_warehouse/dw/` e banco `dw_frota` no PostgreSQL. |
| **2. Fatos e Dimensões** | `fato_vendas`, `fato_tarifa` + `dim_tempo`, `dim_localidade`, `dim_motorizacao`, `dim_veiculo`, `dim_distribuidora`, `dim_estruturatarifaria`, `dim_resolucao`. |
| **3. Processo de ETL** | Pipeline modular em Python: `etl/00_convert_to_parquet.py` → `etl/01_staging.py` → `etl/02_load_dw.py` → `etl/export_to_postgres.py`. |
| **4. Extração** | Leitura automatizada de `.csv` (ANEEL) e `.xlsx` (Senatran) convertidos para Parquet. |
| **5. Transformação e padronização** | `snake_case`, normalização sem mojibake/acentos, conversão de decimais brasileiros, cálculo de `valorTarifaKWh` e UFs reais. |
| **6. Integração das fontes** | Unificação temporal (`dim_tempo`) e geográfica (`dim_localidade`) entre Senatran e ANEEL. |
| **7. Nulos, inconsistências e duplicidades** | Coalescência de colunas deslocadas, correção de escala `10x` (`2021-11`), remoção de total geral (`2026-08`) e tarifas `<= 0`, unificação de sinônimos. |
| **8. Carga no DW** | Carga idempotente em Parquet e PostgreSQL com `DROP ... CASCADE`, PKs, FKs e índices. |
| **9. Validação** | Checagem automática de FKs nulas (`0`), integridade referencial, faixa de frota mensal e consulta #20 em `data_warehouse/consultas_dw.sql`. |
| **10. Registro das transformações** | Logs em `data_warehouse/logs/staging_log.json` e `data_warehouse/logs/dw_load_log.json`. |

---

## Como Reexecutar o Pipeline

```powershell
# 1. (Opcional) Recriar Staging a partir dos Parquets brutos
python etl/01_staging.py

# 2. Gerar e validar o Data Warehouse (Parquet)
python etl/02_load_dw.py

# 3. Carregar/atualizar no PostgreSQL (cria o banco dw_frota, PKs, FKs e índices)
python etl/export_to_postgres.py
```
