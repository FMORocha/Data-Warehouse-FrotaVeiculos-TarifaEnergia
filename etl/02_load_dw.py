from __future__ import annotations

import json
import os
import re
import unicodedata
from datetime import datetime
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
STAGING_DIR = BASE_DIR / "data_warehouse" / "staging"
DW_DIR = BASE_DIR / "data_warehouse" / "dw"
LOG_DIR = BASE_DIR / "data_warehouse" / "logs"

MESES_NOME = {
    1: "JANEIRO",
    2: "FEVEREIRO",
    3: "MARCO",
    4: "ABRIL",
    5: "MAIO",
    6: "JUNHO",
    7: "JULHO",
    8: "AGOSTO",
    9: "SETEMBRO",
    10: "OUTUBRO",
    11: "NOVEMBRO",
    12: "DEZEMBRO",
}

UF_INFO: dict[str, tuple[str, str]] = {
    "AC": ("ACRE", "NORTE"),
    "AL": ("ALAGOAS", "NORDESTE"),
    "AP": ("AMAPA", "NORTE"),
    "AM": ("AMAZONAS", "NORTE"),
    "BA": ("BAHIA", "NORDESTE"),
    "CE": ("CEARA", "NORDESTE"),
    "DF": ("DISTRITO FEDERAL", "CENTRO-OESTE"),
    "ES": ("ESPIRITO SANTO", "SUDESTE"),
    "GO": ("GOIAS", "CENTRO-OESTE"),
    "MA": ("MARANHAO", "NORDESTE"),
    "MT": ("MATO GROSSO", "CENTRO-OESTE"),
    "MS": ("MATO GROSSO DO SUL", "CENTRO-OESTE"),
    "MG": ("MINAS GERAIS", "SUDESTE"),
    "PA": ("PARA", "NORTE"),
    "PB": ("PARAIBA", "NORDESTE"),
    "PR": ("PARANA", "SUL"),
    "PE": ("PERNAMBUCO", "NORDESTE"),
    "PI": ("PIAUI", "NORDESTE"),
    "RJ": ("RIO DE JANEIRO", "SUDESTE"),
    "RN": ("RIO GRANDE DO NORTE", "NORDESTE"),
    "RS": ("RIO GRANDE DO SUL", "SUL"),
    "RO": ("RONDONIA", "NORTE"),
    "RR": ("RORAIMA", "NORTE"),
    "SC": ("SANTA CATARINA", "SUL"),
    "SP": ("SAO PAULO", "SUDESTE"),
    "SE": ("SERGIPE", "NORDESTE"),
    "TO": ("TOCANTINS", "NORTE"),
    "NI": ("NAO INFORMADO", "NAO INFORMADO"),
}

NOME_ESTADO_TO_UF: dict[str, str] = {
    nome: uf for uf, (nome, _) in UF_INFO.items() if uf != "NI"
}

DISTRIBUIDORA_UF: dict[str, str] = {
    # PR
    "CASTRO-DIS": "PR",
    "CERAL-DIS": "PR",
    "CFLO": "PR",
    "COCEL": "PR",
    "COPEL-DIS": "PR",
    "PACTO ENERGIA PR": "PR",
    # AP
    "CEA": "AP",
    # SP
    "CEDRAP": "SP",
    "CEDRI": "SP",
    "CEMIRIM": "SP",
    "CERIM": "SP",
    "CERIPA": "SP",
    "CERIS": "SP",
    "CERMC": "SP",
    "CERNHE": "SP",
    "CERPRO": "SP",
    "CERRP": "SP",
    "CERVAM": "SP",
    "CETRIL": "SP",
    "CNEE": "SP",
    "CPFL JAGUARI": "SP",
    "CPFL LESTE PAULI": "SP",
    "CPFL MOCOCA": "SP",
    "CPFL SANTA CRUZ": "SP",
    "CPFL SUL PAULIST": "SP",
    "CPFL-PAULISTA": "SP",
    "CPFL-PIRATINING": "SP",
    "EDEVP": "SP",
    "EDP SP": "SP",
    "EEB": "SP",
    "ELEKTRO": "SP",
    "ELETROPAULO": "SP",
    "ESS": "SP",
    # RS
    "CEEE-D": "RS",
    "CELETRO": "RS",
    "CERACA": "RS",
    "CERFOX": "RS",
    "CERILUZ": "RS",
    "CERMISSOES": "RS",
    "CERTAJA": "RS",
    "CERTEL ENERGIA": "RS",
    "CERTHIL": "RS",
    "COOPERLUZ": "RS",
    "COOPERNORTE": "RS",
    "COOPERSUL": "RS",
    "COPREL": "RS",
    "CRELUZ-D": "RS",
    "CRERAL": "RS",
    "DEMEI": "RS",
    "ELETROCAR": "RS",
    "HIDROPAN": "RS",
    "MUXENERGIA": "RS",
    "RGE": "RS",
    "RGE SUL": "RS",
    "UHENPAL": "RS",
    # SC
    "CEGERO": "SC",
    "CEJAMA": "SC",
    "CELESC": "SC",
    "CEPRAG": "SC",
    "CERAL ANITAPOLIS": "SC",
    "CERBRANORTE": "SC",
    "CEREJ": "SC",
    "CERGAL": "SC",
    "CERGAPA": "SC",
    "CERGRAL": "SC",
    "CERMOFUL": "SC",
    "CERPALO": "SC",
    "CERSAD DISTRIBUI": "SC",
    "CERSUL": "SC",
    "CERTREL": "SC",
    "CODESAM": "SC",
    "COOPERA": "SC",
    "COOPERALIANCA": "SC",
    "COOPERCOCAL": "SC",
    "COOPERMILA": "SC",
    "COOPERZEM": "SC",
    "COORSEL": "SC",
    "DCELT": "SC",
    "EFLJC": "SC",
    "EFLUL": "SC",
    # MG
    "CEMIG-D": "MG",
    "DMED": "MG",
    "EMR": "MG",
    # RJ
    "CERAL ARARUAMA": "RJ",
    "CERCI": "RJ",
    "CERES": "RJ",
    "ENEL RJ": "RJ",
    "ENF": "RJ",
    "LIGHT SESA": "RJ",
    # SE
    "CERCOS": "SE",
    "ESE": "SE",
    "SULGIPE": "SE",
    # RR
    "CERR": "RR",
    "AMBAR RORAIMA": "RR",
    # GO
    "CHESP": "GO",
    "EQUATORIAL GO": "GO",
    # BA
    "COELBA": "BA",
    # RN
    "COSERN": "RN",
    # AC
    "EAC": "AC",
    # PB
    "EBO": "PB",
    "EPB": "PB",
    # ES
    "EDP ES": "ES",
    "ELFSM": "ES",
    # MS
    "EMS": "MS",
    # MT
    "EMT": "MT",
    # CE
    "ENEL CE": "CE",
    # AL
    "EQUATORIAL AL": "AL",
    # MA
    "EQUATORIAL MA": "MA",
    # PA
    "EQUATORIAL PA": "PA",
    # PI
    "EQUATORIAL PI": "PI",
    # RO
    "ERO": "RO",
    # TO
    "ETO": "TO",
    # DF
    "NEOENERGIA BRASILIA": "DF",
    # PE
    "NEOENERGIA PE": "PE",
    # AM
    "AMBAR AMAZONAS": "AM",
}

COMBUSTIVEL_SINONIMOS = {
    "NAO IDENTIFICADO": "NAO INFORMADO",
    "SEM INFORMACAO": "NAO INFORMADO",
    "NAO INFORMADO": "NAO INFORMADO",
}

_MOJIBAKE_RE = re.compile(r"Ã[\x80-\xBF]|Ã[£§­©³¡ªº]")


def clean_text(value: object) -> str:
    """Fix mojibake UTF-8/Latin1, strip soft-hyphens/accents, collapse spaces, uppercase."""
    if value is None or (isinstance(value, float) and pd.isna(value)) or pd.isna(value):
        return "NAO INFORMADO"
    s = str(value).replace("\xad", "").strip()
    if not s or s.upper() in {"NAN", "NONE", "<NA>", "-"}:
        return "NAO INFORMADO"
    if _MOJIBAKE_RE.search(s) or "Ã" in s:
        try:
            fixed = s.encode("latin1").decode("utf-8")
            s = fixed
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    nfkd = unicodedata.normalize("NFKD", s)
    ascii_str = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    cleaned = " ".join(ascii_str.strip().upper().split())
    return cleaned if cleaned else "NAO INFORMADO"


def clean_series(series: pd.Series) -> pd.Series:
    """Vectorized clean_text over unique values for fast processing on millions of rows."""
    s = series.astype("string").fillna("NAO INFORMADO")
    mapping = {val: clean_text(val) for val in s.unique()}
    return s.map(mapping)


def classify_grupo_energetico(combustivel: str) -> str:
    """Classify fuel type into ELETRIFICADO, COMBUSTAO, or OUTROS."""
    if not isinstance(combustivel, str):
        return "OUTROS"
    c = combustivel.upper()
    if any(k in c for k in ("ELETRIC", "HIBRID", "PLUG", "CELULA COMBUSTIVEL")):
        return "ELETRIFICADO"
    if any(k in c for k in ("GASOLINA", "ALCOOL", "ETANOL", "DIESEL", "FLEX", "GAS", "GNV")):
        return "COMBUSTAO"
    return "OUTROS"


def build_dim_tempo(min_year: int = 2016, max_year: int = 2026) -> pd.DataFrame:
    """Continuous monthly calendar dimension from min_year-01 to max_year-12."""
    dates = pd.date_range(f"{min_year}-01-01", f"{max_year}-12-01", freq="MS")
    df = pd.DataFrame({"data": dates})
    df["ano"] = df["data"].dt.year.astype("int64")
    df["mesNumero"] = df["data"].dt.month.astype("int64")
    df["idTempo"] = (df["ano"] * 100 + df["mesNumero"]).astype("int64")
    df["semestre"] = (((df["mesNumero"] - 1) // 6) + 1).astype("int64")
    df["trimestre"] = (((df["mesNumero"] - 1) // 3) + 1).astype("int64")
    df["mesNome"] = df["mesNumero"].map(MESES_NOME)
    df["anoMes"] = df["data"].dt.strftime("%Y-%m")
    return df[["idTempo", "data", "ano", "semestre", "trimestre", "mesNumero", "mesNome", "anoMes"]]


def build_dim_localidade() -> pd.DataFrame:
    """Build 27 Brazilian UFs + NI dimension."""
    ufs = sorted([uf for uf in UF_INFO if uf != "NI"]) + ["NI"]
    rows = [
        {
            "idLocalidade": idx + 1,
            "uf": uf,
            "nomeEstado": UF_INFO[uf][0],
            "regiao": UF_INFO[uf][1],
        }
        for idx, uf in enumerate(ufs)
    ]
    return pd.DataFrame(rows)


def load_senatran_combustivel() -> tuple[pd.DataFrame, list[dict]]:
    """Load, coalesce shifted/misspelled columns, and fix scale anomalies in Senatran fuel data."""
    comb = pd.read_parquet(STAGING_DIR / "stg_senatran_combustivel.parquet")

    def col_or_na(name: str) -> pd.Series:
        return comb[name] if name in comb.columns else pd.Series(pd.NA, index=comb.index)

    uf_raw = col_or_na("uf").combine_first(col_or_na("column1"))
    comb_raw = (
        col_or_na("combustivel_veiculo")
        .combine_first(col_or_na("combustiovel_veiculos"))
        .combine_first(col_or_na("combusta\xadvel_vea\xadculo"))
        .combine_first(col_or_na("combusta\xadvel_veiculo"))
        .combine_first(col_or_na("combustao_veiculo"))
        .combine_first(col_or_na("column3"))
    )
    qtd_raw = (
        pd.to_numeric(col_or_na("qtd_veiculos"), errors="coerce")
        .combine_first(pd.to_numeric(col_or_na("qtd_vea\xadculos"), errors="coerce"))
        .combine_first(pd.to_numeric(col_or_na("qtd_veaiculos"), errors="coerce"))
        .combine_first(pd.to_numeric(col_or_na("column4"), errors="coerce"))
    )

    df = pd.DataFrame(
        {
            "ano": pd.to_numeric(comb["ano_referencia"], errors="coerce"),
            "mes": pd.to_numeric(comb["mes_referencia"], errors="coerce"),
            "uf_raw": clean_series(uf_raw),
            "combustivel": clean_series(comb_raw),
            "qtd": qtd_raw.fillna(0),
        }
    )

    # Remove repeated header rows (column1 == 'UF') and grand-total summary rows (both uf & combustivel missing)
    df = df[
        (df["uf_raw"] != "UF")
        & ~((df["uf_raw"] == "NAO INFORMADO") & (df["combustivel"] == "NAO INFORMADO"))
        & df["ano"].notna()
        & df["mes"].notna()
    ].copy()
    df["ano"] = df["ano"].astype("int64")
    df["mes"] = df["mes"].astype("int64")
    df["qtd"] = df["qtd"].round().astype("int64")

    # Map full state name to UF code (non-state labels become 'NI')
    df["uf"] = df["uf_raw"].map(NOME_ESTADO_TO_UF).fillna("NI")

    # Unify missing/unidentified synonyms
    df["combustivel"] = df["combustivel"].replace(COMBUSTIVEL_SINONIMOS)

    # Detect and fix 10x scale anomaly (e.g., 2021-11 where every value is multiple of 10 and sum > 500M)
    anomalies: list[dict] = []
    for (ano, mes), grp in df.groupby(["ano", "mes"]):
        total = int(grp["qtd"].sum())
        all_div10 = bool((grp["qtd"] % 10 == 0).all())
        if all_div10 and total > 500_000_000:
            mask = (df["ano"] == ano) & (df["mes"] == mes)
            df.loc[mask, "qtd"] = (df.loc[mask, "qtd"] // 10).astype("int64")
            anomalies.append(
                {
                    "ano": int(ano),
                    "mes": int(mes),
                    "soma_original": total,
                    "soma_corrigida": int(df.loc[mask, "qtd"].sum()),
                    "acao": "dividido_por_10",
                }
            )

    return df[["ano", "mes", "uf", "combustivel", "qtd"]], anomalies


def build_dw() -> tuple[dict[str, pd.DataFrame], dict]:
    df_comb, scale_anomalies = load_senatran_combustivel()
    stg_tarifas = pd.read_parquet(STAGING_DIR / "stg_aneel_tarifas.parquet")
    stg_mercado = pd.read_parquet(
        STAGING_DIR / "stg_aneel_mercado.parquet",
        columns=["sigagentedistribuidora", "nomagentedistribuidora"],
    )

    # 1. DIM_TEMPO (continuo 2016-2026)
    dim_tempo = build_dim_tempo(2016, 2026)

    # 2. DIM_LOCALIDADE (27 UFs + NI)
    dim_localidade = build_dim_localidade()

    # 3. DIM_MOTORIZACAO (limpa, sem mojibake nem sinonimos duplicados)
    dim_motorizacao = (
        df_comb[["combustivel"]]
        .drop_duplicates()
        .sort_values("combustivel")
        .reset_index(drop=True)
        .rename(columns={"combustivel": "tipoMotorizacao"})
    )
    dim_motorizacao["idMotorizacao"] = (dim_motorizacao.index + 1).astype("int64")
    dim_motorizacao["grupoEnergetico"] = dim_motorizacao["tipoMotorizacao"].map(
        classify_grupo_energetico
    )
    dim_motorizacao = dim_motorizacao[["idMotorizacao", "tipoMotorizacao", "grupoEnergetico"]]

    # 4. DIM_VEICULO (100% coesa com fato_vendas)
    dim_veiculo = pd.DataFrame({"idVeiculo": pd.Series([1], dtype="int64"), "categoria": ["FROTA GERAL"]})

    # 5. DIM_DISTRIBUIDORA (UF, regiao e razao social reais)
    merc_names = stg_mercado.copy()
    merc_names["sigla"] = clean_series(merc_names["sigagentedistribuidora"]).replace(
        {"NAO INFORMADO": "CRERAL"}
    )
    merc_names["razao"] = clean_series(merc_names["nomagentedistribuidora"])
    merc_names = (
        merc_names[merc_names["razao"] != "NAO INFORMADO"]
        .drop_duplicates(subset=["sigla"])
        .set_index("sigla")["razao"]
        .to_dict()
    )
    merc_names.setdefault("CERR", "COMPANHIA ENERGETICA DE RORAIMA")

    siglas_tarifa = sorted(
        clean_series(stg_tarifas["sigagente"]).replace({"NAO INFORMADO": "CRERAL"}).unique().tolist()
    )
    missing_ufs = [s for s in siglas_tarifa if s not in DISTRIBUIDORA_UF]
    assert not missing_ufs, f"Distribuidoras sem UF mapeada: {missing_ufs}"

    dist_rows = []
    for idx, sigla in enumerate(siglas_tarifa, start=1):
        uf = DISTRIBUIDORA_UF[sigla]
        _, regiao = UF_INFO[uf]
        razao = merc_names.get(sigla, sigla)
        dist_rows.append(
            {
                "idDistribuidora": idx,
                "siglaDistribuidora": sigla,
                "nomeDistribuidora": razao,
                "uf": uf,
                "regiao": regiao,
            }
        )
    dim_distribuidora = pd.DataFrame(dist_rows)
    dim_distribuidora["idDistribuidora"] = dim_distribuidora["idDistribuidora"].astype("int64")

    # 6. DIM_ESTRUTURATARIFARIA (limpa e normalizada)
    est_cols = {
        "dscsubgrupo": "subgrupo",
        "dscclasse": "classe",
        "dscsubclasse": "subclasse",
        "dscdetalhe": "detalhe",
        "dscmodalidadetarifaria": "modalidade",
        "nompostotarifario": "postoTarifario",
        "dscbasetarifaria": "baseTarifaria",
        "sigagenteacessante": "acessante",
        "dscunidadeterciaria": "unidadeTerciaria",
    }
    tf = stg_tarifas.copy()
    dt_vig = pd.to_datetime(tf["datiniciovigencia"], errors="coerce")
    tf["ano_vig"] = dt_vig.dt.year
    tf["mes_vig"] = dt_vig.dt.month
    tf = tf[tf["ano_vig"].between(2016, 2026) & tf["mes_vig"].between(1, 12)].copy()

    tf["sigagente_clean"] = clean_series(tf["sigagente"]).replace({"NAO INFORMADO": "CRERAL"})
    tf["dscreh_clean"] = clean_series(tf["dscreh"])
    for src_col in est_cols:
        tf[src_col] = clean_series(tf[src_col])

    tf["valorTUSD"] = pd.to_numeric(tf["vlrtusd"], errors="coerce").fillna(0.0)
    tf["valorTE"] = pd.to_numeric(tf["vlrte"], errors="coerce").fillna(0.0)
    tf["valorTarifaTotal"] = tf["valorTUSD"] + tf["valorTE"]

    tarifas_antes_filtro = len(tf)
    tf = tf[tf["valorTarifaTotal"] > 0].copy()
    tarifas_removidas_nao_positivas = tarifas_antes_filtro - len(tf)

    dim_estrutura = (
        tf[list(est_cols.keys())]
        .drop_duplicates()
        .sort_values(list(est_cols.keys()))
        .reset_index(drop=True)
        .rename(columns=est_cols)
    )
    dim_estrutura["idEstruturaTarifaria"] = (dim_estrutura.index + 1).astype("int64")
    dim_estrutura = dim_estrutura[["idEstruturaTarifaria", *est_cols.values()]]

    # 7. DIM_RESOLUCAO
    dim_resolucao = (
        tf[["dscreh_clean"]]
        .drop_duplicates()
        .sort_values("dscreh_clean")
        .reset_index(drop=True)
        .rename(columns={"dscreh_clean": "NumeroResolucao"})
    )
    dim_resolucao["idResolucao"] = (dim_resolucao.index + 1).astype("int64")
    dim_resolucao = dim_resolucao[["idResolucao", "NumeroResolucao"]]

    # 8. FATO_VENDAS (idTempo x idLocalidade x idVeiculo x idMotorizacao)
    fv = (
        df_comb.groupby(["ano", "mes", "uf", "combustivel"], as_index=False)["qtd"]
        .sum()
    )
    fv["idTempo"] = (fv["ano"] * 100 + fv["mes"]).astype("int64")
    fv = fv.merge(dim_localidade[["idLocalidade", "uf"]], on="uf", how="left")
    fv = fv.merge(
        dim_motorizacao[["idMotorizacao", "tipoMotorizacao"]],
        left_on="combustivel",
        right_on="tipoMotorizacao",
        how="left",
    )
    fv["idVeiculo"] = pd.Series(1, index=fv.index, dtype="int64")
    fv["qtdVendas"] = fv["qtd"].astype("int64")
    fato_vendas = fv[["idTempo", "idLocalidade", "idVeiculo", "idMotorizacao", "qtdVendas"]]

    # 9. FATO_TARIFA (idTempo x idLocalidade x idDistribuidora x idEstruturaTarifaria x idResolucao)
    tf["idTempo"] = (tf["ano_vig"].astype("int64") * 100 + tf["mes_vig"].astype("int64")).astype("int64")
    tf = tf.merge(
        dim_distribuidora[["idDistribuidora", "siglaDistribuidora", "uf"]],
        left_on="sigagente_clean",
        right_on="siglaDistribuidora",
        how="left",
    )
    tf = tf.merge(dim_localidade[["idLocalidade", "uf"]], on="uf", how="left")
    tf = tf.merge(
        dim_resolucao[["idResolucao", "NumeroResolucao"]],
        left_on="dscreh_clean",
        right_on="NumeroResolucao",
        how="left",
    )
    tf = tf.merge(
        dim_estrutura,
        left_on=list(est_cols.keys()),
        right_on=list(est_cols.values()),
        how="left",
    )
    tf["valorTarifaKWh"] = tf["valorTarifaTotal"] / 1000.0
    tf.loc[tf["unidadeTerciaria"] != "MWH", "valorTarifaKWh"] = float("nan")

    fato_tarifa = tf[
        [
            "idTempo",
            "idLocalidade",
            "idDistribuidora",
            "idEstruturaTarifaria",
            "idResolucao",
            "valorTUSD",
            "valorTE",
            "valorTarifaTotal",
            "valorTarifaKWh",
        ]
    ]

    tables = {
        "dim_tempo": dim_tempo,
        "dim_localidade": dim_localidade,
        "dim_motorizacao": dim_motorizacao,
        "dim_veiculo": dim_veiculo,
        "dim_distribuidora": dim_distribuidora,
        "dim_estruturatarifaria": dim_estrutura,
        "dim_resolucao": dim_resolucao,
        "fato_vendas": fato_vendas,
        "fato_tarifa": fato_tarifa,
    }

    # Validacoes de integridade e qualidade
    fv_null_fks = int(
        fato_vendas[["idTempo", "idLocalidade", "idVeiculo", "idMotorizacao"]].isna().sum().sum()
    )
    ft_null_fks = int(
        fato_tarifa[
            ["idTempo", "idLocalidade", "idDistribuidora", "idEstruturaTarifaria", "idResolucao"]
        ]
        .isna()
        .sum()
        .sum()
    )
    assert fv_null_fks == 0, f"fato_vendas possui {fv_null_fks} FKs nulas!"
    assert ft_null_fks == 0, f"fato_tarifa possui {ft_null_fks} FKs nulas!"
    assert not (dim_distribuidora["uf"] == "BR").any(), "dim_distribuidora ainda contem uf=BR!"

    mensal_totais = fato_vendas.groupby("idTempo")["qtdVendas"].sum()
    assert int(mensal_totais.min()) >= 90_000_000, f"Mes com frota abaixo de 90M: {mensal_totais.min()}"
    assert int(mensal_totais.max()) <= 200_000_000, f"Mes com frota acima de 200M: {mensal_totais.max()}"

    validations = {
        "fato_vendas_null_fks": fv_null_fks,
        "fato_tarifa_null_fks": ft_null_fks,
        "distribuidoras_uf_br": int((dim_distribuidora["uf"] == "BR").sum()),
        "meses_fato_vendas": int(len(mensal_totais)),
        "frota_mensal_min": int(mensal_totais.min()),
        "frota_mensal_max": int(mensal_totais.max()),
        "anomalias_escala_corrigidas": scale_anomalies,
        "tarifas_removidas_nao_positivas": int(tarifas_removidas_nao_positivas),
        "media_tarifa_aplicacao_kwh": float(
            fato_tarifa.merge(
                dim_estrutura[["idEstruturaTarifaria", "baseTarifaria", "unidadeTerciaria"]],
                on="idEstruturaTarifaria",
            )
            .query("baseTarifaria == 'TARIFA DE APLICACAO' and unidadeTerciaria == 'MWH'")[
                "valorTarifaKWh"
            ]
            .mean()
        ),
    }
    return tables, validations


def save_to_postgres(tables: dict[str, pd.DataFrame]) -> bool:
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        return False
    from sqlalchemy import create_engine, text

    engine = create_engine(db_url)
    with engine.begin() as conn:
        conn.execute(
            text(
                "DROP TABLE IF EXISTS fato_vendas, fato_tarifa, dim_tempo, dim_localidade, "
                "dim_motorizacao, dim_veiculo, dim_distribuidora, dim_estruturatarifaria, "
                "dim_resolucao CASCADE;"
            )
        )
    for name, df in tables.items():
        df.to_sql(name, engine, if_exists="replace", index=False, chunksize=10_000)
        print(f"[POSTGRES] Tabela {name} carregada ({len(df)} linhas)")
    return True


def main() -> None:
    DW_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    started_at = datetime.now().isoformat()
    tables, validations = build_dw()

    row_counts = {}
    for name, df in tables.items():
        out_path = DW_DIR / f"{name}.parquet"
        df.to_parquet(out_path, index=False, compression="snappy")
        row_counts[name] = len(df)
        print(f"[DW] {name}.parquet: {len(df):,} linhas")

    pg_loaded = save_to_postgres(tables)

    report = {
        "stage": "02_load_dw",
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(),
        "postgres_loaded": pg_loaded,
        "row_counts": row_counts,
        "validations": validations,
    }
    log_path = LOG_DIR / "dw_load_log.json"
    log_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[VALIDACAO] {json.dumps(validations, ensure_ascii=False)}")
    print(f"[LOG] Salvo em {log_path}")


if __name__ == "__main__":
    main()
