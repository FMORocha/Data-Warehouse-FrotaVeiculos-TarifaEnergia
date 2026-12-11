# Processo de ETL, Transformações e Validação

## 1. Conversão para Parquet (`convert_to_parquet.py`)
- Lê os arquivos brutos de `dados aneel/` (`.csv`) e `dados senatran/` (`.xlsx` e `.csv`).
- Detecta automaticamente encoding (`utf-8`, `latin1`, `cp1252`) e separador (`;` ou `,`).
- Grava em `dados_parquet/` com compressão `snappy`.

## 2. Camada Staging (`etl/01_staging.py`)
- Consolida os arquivos por entidade em `data_warehouse/staging/`:
  - `stg_aneel_mercado.parquet`
  - `stg_aneel_tarifas.parquet`
  - `stg_senatran_<categoria>.parquet`
- Padroniza colunas em `snake_case`, trata nulos textualizados, converte decimais brasileiros (`,` → `.`) e datas, extrai `ano_referencia`/`mes_referencia` das pastas e remove duplicidades exatas.
- **Log gerado:** `data_warehouse/logs/staging_log.json`.

## 3. Saneamento, Integração e Carga do Data Warehouse (`etl/02_load_dw.py`)
- **Correção de encoding e textos (`clean_text`):** corrige mojibake UTF-8/Latin1 (`NÃ£O` → `NAO`), remove soft-hyphens (`\xad`) e acentos, padronizando em maiúsculas.
- **Coalescência de colunas deslocadas no Senatran:** unifica colunas com nomes alternativos/deslocados (`combustiovel_veiculos`, `combustao_veiculo`, `qtd_veaiculos`, `column1`..`column4`) recuperando 7 meses completos (`2017-08`, `2017-09`, `2018-04`, `2018-07`, `2019-04`, `2019-08`, `2019-09`) e removendo cabeçalhos repetidos e a linha de total geral de `2026-08`.
- **Correção de escala em `2021-11`:** detecta e divide por 10 o mês de novembro/2021 que estava 10x inflado (`1.135.327.360` → `113.532.736`).
- **Enriquecimento geográfico:** cria `dim_localidade` (27 UFs + `NI`) e mapeia todas as 115 distribuidoras para sua UF, região e razão social reais (resolvendo `NAO INFORMADO` para `CRERAL`).
- **Saneamento tarifário:** alinha `fato_tarifa` ao período `2016–2026`, remove 1.076 registros com `valorTarifaTotal <= 0` e calcula `valorTarifaKWh`.
- **Validação automática:** confirma `0` FKs nulas, `0` distribuidoras com `uf = 'BR'`, `0` mojibakes e frota mensal consistente entre `93,2M` e `136,4M`.
- **Log gerado:** `data_warehouse/logs/dw_load_log.json`.

## 4. Carga no PostgreSQL (`etl/export_to_postgres.py`)
- Cria automaticamente o banco `dw_frota` caso não exista e executa `DROP TABLE ... CASCADE` para carga 100% reexecutável.
- Carrega as 7 dimensões e depois as 2 tabelas fato.
- Cria `PRIMARY KEY` nas 7 dimensões, `FOREIGN KEY` constraints reais nas 2 tabelas fato e índices nas FKs para detecção automática no Power BI.
