from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
INPUT_DIRS = [BASE_DIR / "dados aneel", BASE_DIR / "dados senatran"]
OUTPUT_DIR = BASE_DIR / "dados_parquet"


def read_csv_auto(path: Path) -> pd.DataFrame:
    """Read a CSV file trying common Brazilian encodings and separators."""
    for encoding in ("utf-8", "latin1", "cp1252"):
        for sep in (";", ","):
            try:
                return pd.read_csv(
                    path,
                    sep=sep,
                    encoding=encoding,
                    low_memory=False,
                )
            except (UnicodeDecodeError, pd.errors.ParserError):
                continue
    raise ValueError(f"Could not parse CSV: {path}")


def convert_file(src: Path, dst: Path) -> None:
    """Convert a single CSV or XLSX file to Parquet."""
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return

    dst.parent.mkdir(parents=True, exist_ok=True)
    suffix = src.suffix.lower()

    if suffix == ".csv":
        df = read_csv_auto(src)
    elif suffix == ".xlsx":
        df = pd.read_excel(src, engine="openpyxl")
    else:
        print(f"[SKIP] Unsupported format: {src}")
        return

    # Normalize object columns to string to avoid mixed-type Arrow errors
    for col in df.select_dtypes(include=["object"]).columns:
        df[col] = df[col].astype(str)

    df.to_parquet(dst, index=False, compression="snappy")
    print(f"[OK] {src.relative_to(BASE_DIR)} -> {dst.relative_to(BASE_DIR)}")


def main() -> None:
    for folder in INPUT_DIRS:
        if not folder.exists():
            print(f"[WARN] Folder not found: {folder}")
            continue

        for src in folder.rglob("*"):
            if not src.is_file():
                continue
            if src.suffix.lower() not in {".csv", ".xlsx"}:
                print(f"[SKIP] {src.relative_to(BASE_DIR)}")
                continue

            rel = src.relative_to(BASE_DIR).with_suffix(".parquet")
            dst = OUTPUT_DIR / rel
            try:
                convert_file(src, dst)
            except Exception as exc:
                print(f"[ERR] {src.relative_to(BASE_DIR)}: {exc}")


if __name__ == "__main__":
    main()
