# Fontes de Dados

Os arquivos brutos originais (`dados aneel/`, `dados senatran/`), os arquivos Parquet brutos (`dados_parquet/`) e a camada intermediária (`data_warehouse/staging/`) não são versionados no GitHub por ultrapassarem o limite de tamanho por arquivo (100 MB) e totalizaram vários gigabytes.

Para **reproduzir imediatamente** o Data Warehouse no PostgreSQL e abrir os dashboards no Power BI, o repositório já inclui a camada final consolidada do DW em **`../data_warehouse/dw/`** (~2,8 MB no total).

## Fontes Originais Utilizadas (2016–2026)

1. **Senatran (Secretaria Nacional de Trânsito — Ministério dos Transportes)**
   - Frota mensal de veículos por UF, município e tipo de combustível (`dados senatran/combustivel/`) e por tipo/espécie/eixos (`dados senatran/tipo_especie_eixos/`).
   - Formato original: planilhas `.xlsx` e `.csv` organizadas por categoria, ano e mês.

2. **ANEEL (Agência Nacional de Energia Elétrica — Dados Abertos)**
   - **Tarifas Homologadas das Distribuidoras (`tarifas_homologadas_distribuidoras.csv`):** componentes `TUSD` e `TE`, vigências, resoluções homologatórias, subgrupos, classes, modalidades, postos tarifários e unidades (`MWh` / `kW`).
   - **Mercado / Distribuidoras (`samp_2016.csv` a `samp_2026.csv`):** utilizado para enriquecer a razão social oficial das 115 distribuidoras.
