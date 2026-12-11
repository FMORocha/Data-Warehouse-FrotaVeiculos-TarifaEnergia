# Mapeamento Antes (Dado Bruto) → Depois (Data Warehouse)

Modelo multidimensional (**Constelação / Galaxy Schema**) alinhado ao objetivo de analisar a relação entre o crescimento de **veículos elétricos/híbridos** e o **preço da energia elétrica (tarifas)** no Brasil, com integração temporal (**`DIM_TEMPO`**) e geográfica (**`DIM_LOCALIDADE`**).

---

## 1. Tabelas Dimensão (`DIM_*`)

| Tabela DW | Dado Bruto (Origem) | Novo Dado (DW) | Regra de Transformação |
| :--- | :--- | :--- | :--- |
| **`DIM_TEMPO`** | Ano/Mês da pasta (Senatran) e `DatInicioVigencia` (ANEEL) | `idTempo`, `data`, `ano`, `semestre`, `trimestre`, `mesNumero`, `mesNome`, `anoMes` | Calendário contínuo de `2016-01` a `2026-12` (132 meses) para Time Intelligence no Power BI. |
| **`DIM_LOCALIDADE`** | `UF` (Senatran) e `SigAgente` (ANEEL) | `idLocalidade`, `uf`, `nomeEstado`, `regiao` | Padronização das 27 UFs brasileiras (+ `NI`), ligando estados da frota às UFs reais das distribuidoras. |
| **`DIM_MOTORIZACAO`** | `Combustível Veículo` (Senatran) | `idMotorizacao`, `tipoMotorizacao`, `grupoEnergetico` | Limpeza de mojibake, unificação de sinônimos e classificação em **ELETRIFICADO**, **COMBUSTAO** e **OUTROS**. |
| **`DIM_VEICULO`** | *(agregado da frota)* | `idVeiculo`, `categoria` | Categoria única `FROTA GERAL`, 100% coesa com `FATO_VENDAS`. |
| **`DIM_DISTRIBUIDORA`** | `SigAgente` (ANEEL Tarifas) + `NomAgenteDistribuidora` (ANEEL Mercado) | `idDistribuidora`, `siglaDistribuidora`, `nomeDistribuidora`, `uf`, `regiao` | Enriquecimento com razão social, mapeamento da UF e Região reais de cada uma das 115 distribuidoras (sem `uf = BR`). |
| **`DIM_ESTRUTURATARIFARIA`** | `DscSubGrupo`, `DscClasse`, `DscSubClasse`, `DscDetalhe`, `DscModalidadeTarifaria`, `NomPostoTarifario`, `DscBaseTarifaria`, `SigAgenteAcessante`, `DscUnidadeTerciaria` (ANEEL) | `idEstruturaTarifaria`, `subgrupo`, `classe`, `subclasse`, `detalhe`, `modalidade`, `postoTarifario`, `baseTarifaria`, `acessante`, `unidadeTerciaria` | Combinação única das características tarifárias sem acentos/mojibake. |
| **`DIM_RESOLUCAO`** | `DscREH` (ANEEL) | `idResolucao`, `NumeroResolucao` | Extração e limpeza das resoluções homologatórias distintas. |

---

## 2. Tabelas Fato (`FATO_*`)

| Tabela DW | Dado Bruto (Origem) | Chaves (`FK`) | Métricas | Regra de Transformação |
| :--- | :--- | :--- | :--- | :--- |
| **`FATO_VENDAS`** | Ano/Mês, `UF`, `Combustível Veículo`, `Qtd. Veículos` (Senatran) | `idTempo`, `idLocalidade`, `idVeiculo`, `idMotorizacao` | `qtdVendas` (`int64`) | Coalescência de colunas deslocadas, remoção de linha de total geral (`2026-08`), correção de escala `10x` (`2021-11`) e agregação por mês/UF/motorização. |
| **`FATO_TARIFA`** | `DatInicioVigencia`, `SigAgente`, `DscREH`, Estrutura Tarifária, `VlrTUSD`, `VlrTE` (ANEEL) | `idTempo`, `idLocalidade`, `idDistribuidora`, `idEstruturaTarifaria`, `idResolucao` | `valorTUSD`, `valorTE`, `valorTarifaTotal`, `valorTarifaKWh` | Filtro `2016–2026`, remoção de tarifas `<= 0`, cálculo de `valorTarifaTotal = TUSD + TE` e `valorTarifaKWh = valorTarifaTotal / 1000` (para `MWH`). |
