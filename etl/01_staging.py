from __future__ import annotations

import json
import unicodedata
from datetime import datetime
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PARQUET_DIR = BASE_DIR / "dados_parquet"
STAGING_DIR = BASE_DIR / "data_warehouse" / "staging"
LOG_DIR = BASE_DIR / "data_warehouse" / "logs"

MESES_PT = {
    "janeiro": 1,
    "fevereiro": 2,
    "marco": 3,
    "março": 3,
    "abril": 4,
    "maio": 5,
    "junho": 6,
    "julho": 7,
    "agosto": 8,
    "setembro": 9,
    "outubro": 10,
    "novembro": 11,
    "dezembro": 12,
}


def normalize_text(value: str) -> str:
    """Remove accents, trim whitespace, and convert to uppercase."""
    if not isinstance(value, str):
        return value
    nfkd = unicodedata.normalize("NFKD", value)
    ascii_str = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return " ".join(ascii_str.strip().upper().split())


def to_snake_case(col: str) -> str:
    """Convert column name to clean snake_case without accents."""
    clean = normalize_text(col).lower()
    for ch in (".", "-", "/", "(", ")"):
        clean = clean.replace(ch, " ")
    return "_".join(clean.split())


def clean_null_strings(series: pd.Series) -> pd.Series:
    """Replace common stringified nulls with pd.NA."""
    return series.replace({"nan": pd.NA, "None": pd.NA, "": pd.NA, "-": pd.NA})


def parse_br_decimal(series: pd.Series) -> pd.Series:
    """Convert Brazilian decimal strings (comma) to float64."""
    cleaned = clean_null_strings(series.astype(str)).str.replace(",", ".", regex=False)
    return pd.to_numeric(cleaned, errors="coerce")


def standardize_dataframe(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Apply common staging standardization and return (df, metrics)."""
    rows_in = len(df)
    df = df.copy()
    df.columns = [to_snake_case(c) for c in df.columns]
    df = df.loc[:, ~df.columns.duplicated()]

    for col in df.select_dtypes(include=["object", "string"]).columns:
        s = clean_null_strings(df[col].astype("string"))
        df[col] = s.str.strip().str.upper()

    if rows_in <= 20_000_000:
        df = df.drop_duplicates()
    rows_out = len(df)

    return df, {
        "rows_in": rows_in,
        "rows_out": rows_out,
        "duplicates_removed": rows_in - rows_out,
    }


def process_aneel_mercado(logs: list[dict]) -> None:
    files = sorted((PARQUET_DIR / "dados aneel").glob("samp_*.parquet"))
    if not files:
        return

    frames = []
    for f in files:
        df = pd.read_parquet(f)
        frames.append(df)

    df_all = pd.concat(frames, ignore_index=True)
    df_all, metrics = standardize_dataframe(df_all)

    for col in ("vlrmercado",):
        if col in df_all.columns:
            df_all[col] = parse_br_decimal(df_all[col])

    for col in ("datcompetencia", "datgeracaoconjuntodados"):
        if col in df_all.columns:
            df_all[col] = pd.to_datetime(df_all[col], errors="coerce")

    out_path = STAGING_DIR / "stg_aneel_mercado.parquet"
    df_all.to_parquet(out_path, index=False, compression="snappy")
    logs.append({"table": "stg_aneel_mercado", "files": len(files), **metrics})
    print(f"[STAGING] stg_aneel_mercado: {metrics['rows_out']} linhas ({len(files)} arquivos)")


def process_aneel_tarifas(logs: list[dict]) -> None:
    src = PARQUET_DIR / "dados aneel" / "tarifas_homologadas_distribuidoras.parquet"
    if not src.exists():
        return

    df = pd.read_parquet(src)
    df, metrics = standardize_dataframe(df)

    for col in ("vlrtusd", "vlrte"):
        if col in df.columns:
            df[col] = parse_br_decimal(df[col])

    for col in ("datiniciovigencia", "datfimvigencia", "datgeracaoconjuntodados"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    out_path = STAGING_DIR / "stg_aneel_tarifas.parquet"
    df.to_parquet(out_path, index=False, compression="snappy")
    logs.append({"table": "stg_aneel_tarifas", "files": 1, **metrics})
    print(f"[STAGING] stg_aneel_tarifas: {metrics['rows_out']} linhas")


def process_senatran_category(category: str, logs: list[dict]) -> None:
    cat_dir = PARQUET_DIR / "dados senatran" / category
    if not cat_dir.exists():
        return

    files = sorted(cat_dir.rglob("*.parquet"))
    if not files:
        return

    frames = []
    for f in files:
        df = pd.read_parquet(f)
        # Extract ano and mes from path: .../category/YYYY/mes_nome/file.parquet
        parts = f.relative_to(cat_dir).parts
        ano = int(parts[0]) if len(parts) >= 2 and parts[0].isdigit() else pd.NA
        mes = MESES_PT.get(parts[1].lower(), pd.NA) if len(parts) >= 3 else pd.NA
        df["ano_referencia"] = ano
        df["mes_referencia"] = mes
        frames.append(df)

    df_all = pd.concat(frames, ignore_index=True)
    df_all, metrics = standardize_dataframe(df_all)

    out_name = f"stg_senatran_{category}.parquet"
    out_path = STAGING_DIR / out_name
    if out_path.exists():
        print(f"[SKIP] {out_name} ja existe")
        return
    df_all.to_parquet(out_path, index=False, compression="snappy")
    logs.append({"table": out_name.replace(".parquet", ""), "files": len(files), **metrics})
    print(f"[STAGING] {out_name}: {metrics['rows_out']} linhas ({len(files)} arquivos)")


def main() -> None:
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    started_at = datetime.now().isoformat()
    logs: list[dict] = []

    process_aneel_mercado(logs)
    process_aneel_tarifas(logs)

    senatran_dir = PARQUET_DIR / "dados senatran"
    if senatran_dir.exists():
        for sub in sorted(senatran_dir.iterdir()):
            if sub.is_dir():
                process_senatran_category(sub.name, logs)

    report = {
        "stage": "01_staging",
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(),
        "tables": logs,
    }
    log_path = LOG_DIR / "staging_log.json"
    log_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[LOG] Salvo em {log_path}")


if __name__ == "__main__":
    main()
