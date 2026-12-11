# Veículos Eletrificados & Tarifas de Energia Elétrica no Brasil (2016–2026)

Projeto de **Data Warehouse, ETL e Business Intelligence** para analisar a evolução da frota de veículos eletrificados (**Senatran**) e o comportamento das tarifas de energia elétrica (**ANEEL**) no Brasil no período de **2016 a 2026**.

> **Premissa metodológica:** O projeto compara tendências, variações percentuais e associação temporal/regional entre as séries — **sem inferir causalidade direta** (*associação ≠ causalidade*).

---

## Objetivos do Projeto

1. Construir um **pipeline de ETL reexecutável** em Python para extração, saneamento, padronização e carga de bases públicas heterogêneas.
2. Estruturar um **Data Warehouse multidimensional (Modelo Constelação)** integrando frota veicular e tarifas de energia por **Tempo** (`dim_tempo`) e **Geografia** (`dim_localidade`).
3. Disponibilizar o DW em **Parquet** e **PostgreSQL** (`dw_frota`) com integridade referencial (`PRIMARY KEY`, `FOREIGN KEY` e índices).
4. Responder às KPIs e perguntas analíticas por meio de consultas SQL e **5 dashboards interativos no Power BI** ([FrotasEntregaFinal.pbit](./dashboards/FrotasEntregaFinal.pbit)).

---

## Bases de Dados Utilizadas

- **Senatran (Ministério dos Transportes):** Frota mensal de veículos por UF, Município e Combustível (`2016-01` a `2026-09`).
- **ANEEL (Dados Abertos):**
  - *Tarifas Homologadas das Distribuidoras (`tarifas_homologadas_distribuidoras.csv`):* valores de `TUSD`, `TE`, vigências, resoluções homologatórias, subgrupos (`A1`–`B4`), classes, modalidades, postos tarifários e unidades (`MWh` / `kW`).
  - *Mercado (`samp_2016.csv` a `samp_2026.csv`):* utilizado para enriquecer a razão social oficial das 115 distribuidoras.

---

## Arquitetura da Solução

```text
[Fontes Brutas: CSV / XLSX]
        │  etl/00_convert_to_parquet.py
        ▼
[Parquet Bruto (dados_parquet/)]
        │  etl/01_staging.py
        ▼
[Camada Staging (data_warehouse/staging/)]  ──► staging_log.json
        │  etl/02_load_dw.py
        ▼
[Data Warehouse - Parquet (data_warehouse/dw/)] ──► dw_load_log.json
        │  etl/export_to_postgres.py
        ▼
[PostgreSQL (dw_frota: 2 Fatos + 7 Dimensões)]
        │
        ├──► Consultas SQL (data_warehouse/consultas_dw.sql)
        └──► Power BI Desktop (dashboards/FrotasEntregaFinal.pbit)
```

### Modelo Multidimensional (Constelação)

- **Tabelas Fato (2):**
  - `fato_vendas` (`67.608` linhas): estoque mensal da frota por `idTempo`, `idLocalidade`, `idVeiculo`, `idMotorizacao` (`qtdVendas`).
  - `fato_tarifa` (`220.479` linhas): tarifas homologadas (`2016–2026`) por `idTempo`, `idLocalidade`, `idDistribuidora`, `idEstruturaTarifaria`, `idResolucao` (`valorTUSD`, `valorTE`, `valorTarifaTotal`, `valorTarifaKWh`).
- **Tabelas Dimensão (7):** `dim_tempo` (conformada), `dim_localidade` (conformada — 27 UFs + `NI`), `dim_motorizacao` (`ELETRIFICADO`, `COMBUSTAO`, `OUTROS`), `dim_veiculo`, `dim_distribuidora` (115 distribuidoras com UF, região e razão social reais), `dim_estruturatarifaria`, `dim_resolucao`.

![Modelo Constelação](./docs/imagens/modelo_constelacao_dw.png)

---

## KPIs e Perguntas Analíticas (5 Dashboards)

| Dashboard | Pergunta de Negócio | Principais KPIs / Métricas |
| :--- | :--- | :--- |
| **1. Visão Executiva** | Como evoluíram a frota eletrificada e a tarifa de energia no Brasil de 2016 a 2026? | `Frota Eletrificada`, `% Participacao Eletrificados`, `Tarifa Media Residencial B1 (R$/kWh)`, `Variacao YoY Frota Eletrificada %` |
| **2. Transição da Frota** | Qual a velocidade de crescimento dos eletrificados frente aos veículos a combustão? | `Frota Total (Snapshot)`, `Frota Eletrificada`, `Frota Combustao`, abertura por `tipoMotorizacao` |
| **3. Estrutura Tarifária** | O aumento da tarifa veio mais da energia (`TE`) ou da distribuição (`TUSD`), e como varia por subgrupo? | `Tarifa Media (R$/kWh)`, `Media TE (R$/MWh)`, `Media TUSD (R$/MWh)`, `% TE na Tarifa`, `% TUSD na Tarifa` |
| **4. Mapa e Distribuidoras** | Quais estados, regiões e distribuidoras concentram mais eletrificados e maiores tarifas? | Mapa coroplético por UF, Top 10 Distribuidoras (`R$/kWh`), Matriz `Região → UF` |
| **5. Variação e Associação** | As variações percentuais da frota e da tarifa apresentam associação temporal? | `Variacao YoY Frota Eletrificada %` vs. `Variacao YoY Tarifa B1 %`, Dispersão + Linha de tendência |

---

## Tecnologias Empregadas

- **Linguagem & ETL:** Python 3, `pandas`, `pyarrow`, `openpyxl`, `sqlalchemy`, `pg8000`, `matplotlib`
- **Armazenamento Colunar:** Apache Parquet (`snappy`)
- **Banco de Dados Relacional / DW:** PostgreSQL (`dw_frota`) + SQL (`data_warehouse/consultas_dw.sql`)
- **Business Intelligence:** Microsoft Power BI Desktop (DAX, Modelagem Constelação, Tema JSON customizado)

---

## Estrutura das Pastas

```text
FrotaVeiculos1/
├── README.md                                  # Visão geral, arquitetura, KPIs e instruções
├── requirements.txt                           # Dependências Python do projeto
├── .gitignore                                 # Regras para ignorar dados brutos (>100 MB)
├── dados/
│   └── README.md                              # Documentação das fontes oficiais (ANEEL e Senatran)
├── etl/
│   ├── 00_convert_to_parquet.py               # Conversão de CSV/XLSX brutos para Parquet
│   ├── 01_staging.py                          # Limpeza, padronização e consolidação (Staging)
│   ├── 02_load_dw.py                          # Saneamento, modelagem dimensional e carga do DW
│   └── export_to_postgres.py                  # Carga idempotente no PostgreSQL (PKs, FKs e índices)
├── data_warehouse/
│   ├── dw/                                    # Tabelas finais do DW em Parquet (~2,8 MB)
│   ├── logs/                                  # Logs de auditoria (staging_log.json, dw_load_log.json)
│   └── consultas_dw.sql                       # 20 consultas SQL analíticas e de integridade
├── dashboards/
│   ├── FrotasEntregaFinal.pbit                # Template do Power BI com os 5 dashboards e medidas DAX
│   └── tema_etapa1_slides.json                # Tema visual customizado (identidade Etapa 1)
├── docs/
│   ├── README.md                              # Índice da documentação técnica e requisitos
│   ├── Antes_Depois.md                        # Mapeamento Dado Bruto → Data Warehouse
│   ├── 01_modelo_multidimensional.md          # Especificação do Modelo Constelação
│   ├── 02_processo_etl_e_transformacoes.md    # Detalhamento do pipeline de ETL e saneamento
│   └── imagens/
│       ├── modelo_constelacao_dw.png          # Diagrama visual do Modelo Constelação
│       └── tabela_antes_depois_dw.png         # Tabela visual Antes → Depois
├── apresentacoes/
│   └── Slide etapa1 TEBD2.pdf                 # Apresentação da Etapa 1
└── referencias/
    └── README.md                              # Fontes oficiais e referências bibliográficas
```

---

## Como Reproduzir o Projeto (Passo a Passo)

### 1. Clonar o repositório e instalar dependências
```powershell
git clone <URL_DO_REPOSITORIO>
cd FrotaVeiculos1
pip install -r requirements.txt
```

### 2. Modo Rápido — Carregar o DW pronto no PostgreSQL *(recomendado para quem acabou de clonar)*
Como os arquivos consolidados do Data Warehouse já estão em `data_warehouse/dw/`, basta ter o **PostgreSQL** rodando localmente (ajuste usuário/senha em `etl/export_to_postgres.py` se não for `postgres` / `123`) e executar:
```powershell
python etl/export_to_postgres.py
```
O script cria automaticamente o banco `dw_frota`, carrega as 9 tabelas com `if_exists="replace"` (sem duplicidades) e aplica `PRIMARY KEY`, `FOREIGN KEY` e índices.

### 3. Abrir os Dashboards no Power BI (`dashboards/FrotasEntregaFinal.pbit`)
1. Abra o arquivo [dashboards/FrotasEntregaFinal.pbit](./dashboards/FrotasEntregaFinal.pbit) no **Power BI Desktop**.
2. Quando solicitado, informe o servidor (`localhost:5432`) e banco (`dw_frota`) do PostgreSQL e clique em **Carregar**.
3. Para consultar o guia detalhado ou editar o tema visual, consulte [docs/05_guia_pratico_power_bi.md](./docs/05_guia_pratico_power_bi.md).

### 4. Modo Completo — Reexecutar o ETL desde os dados brutos *(opcional)*
Caso possua as pastas `dados aneel/` e `dados senatran/` na raiz:
```powershell
python etl/00_convert_to_parquet.py
python etl/01_staging.py
python etl/02_load_dw.py
python etl/export_to_postgres.py
```

### 5. Rodar consultas SQL no pgAdmin
- Abra [data_warehouse/consultas_dw.sql](./data_warehouse/consultas_dw.sql) conectado ao banco `dw_frota`.
