# Modelo Multidimensional (Constelação / Galaxy Schema)

O Data Warehouse (`dw_frota`) segue o modelo **Constelação** com **2 tabelas Fato** (`fato_vendas` e `fato_tarifa`) conectadas por duas dimensões conformadas (**`dim_tempo`** e **`dim_localidade`**) e mais **5 tabelas Dimensão** específicas.

---

## 1. Tabelas Dimensão (7)

### `dim_tempo` *(Conformada)*
- **Chave Primária:** `idTempo` (`YYYYMM`, ex.: `202604`)
- **Colunas:** `idTempo`, `data`, `ano`, `semestre`, `trimestre`, `mesNumero`, `mesNome`, `anoMes`
- **Detalhe:** Calendário contínuo mensal de `2016-01` a `2026-12` (132 linhas), permitindo funções de *Time Intelligence* no Power BI.

### `dim_localidade` *(Conformada)*
- **Chave Primária:** `idLocalidade`
- **Colunas:** `idLocalidade`, `uf`, `nomeEstado`, `regiao`
- **Detalhe:** Contém as 27 UFs brasileiras + `NI` (`NAO INFORMADO`), ligando a frota por estado (Senatran) às distribuidoras por UF/região (ANEEL).

### `dim_motorizacao`
- **Chave Primária:** `idMotorizacao`
- **Colunas:** `idMotorizacao`, `tipoMotorizacao`, `grupoEnergetico`
- **Regra:** Textos higienizados (sem mojibake e sem sinônimos duplicados) e classificados em `ELETRIFICADO`, `COMBUSTAO` ou `OUTROS`.

### `dim_veiculo`
- **Chave Primária:** `idVeiculo`
- **Colunas:** `idVeiculo`, `categoria` (`FROTA GERAL`)
- **Detalhe:** Totalmente coesa com a granularidade da `fato_vendas`.

### `dim_distribuidora`
- **Chave Primária:** `idDistribuidora`
- **Colunas:** `idDistribuidora`, `siglaDistribuidora`, `nomeDistribuidora`, `uf`, `regiao`
- **Detalhe:** Todas as 115 distribuidoras com UF, região e razão social reais (incluindo `NAO INFORMADO` resolvido para `CRERAL` / `RS`).

### `dim_estruturatarifaria`
- **Chave Primária:** `idEstruturaTarifaria`
- **Colunas:** `idEstruturaTarifaria`, `subgrupo`, `classe`, `subclasse`, `detalhe`, `modalidade`, `postoTarifario`, `baseTarifaria`, `acessante`, `unidadeTerciaria`
- **Observação:** Permite filtrar `baseTarifaria = 'TARIFA DE APLICACAO'` e `unidadeTerciaria = 'MWH'` no Power BI e SQL.

### `dim_resolucao`
- **Chave Primária:** `idResolucao`
- **Colunas:** `idResolucao`, `NumeroResolucao`

---

## 2. Tabelas Fato (2)

### `fato_vendas` *(Estoque mensal da frota)*
- **Chaves Estrangeiras:** `idTempo`, `idLocalidade`, `idVeiculo`, `idMotorizacao`
- **Métrica:** `qtdVendas` (`int64`)
- **Granularidade:** Mensal por UF e motorização. Como representa fotografia mensal acumulada, análises anuais/regionais devem usar o último mês do período selecionado.

### `fato_tarifa` *(Tarifas homologadas 2016–2026)*
- **Chaves Estrangeiras:** `idTempo`, `idLocalidade`, `idDistribuidora`, `idEstruturaTarifaria`, `idResolucao`
- **Métricas:** `valorTUSD`, `valorTE`, `valorTarifaTotal`, `valorTarifaKWh`
- **Granularidade:** Por vigência (`2016–2026`), UF/distribuidora, estrutura tarifária e resolução, apenas com tarifas positivas (`valorTarifaTotal > 0`).
