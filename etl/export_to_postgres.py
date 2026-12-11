from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

BASE_DIR = Path(__file__).resolve().parent.parent
DW_DIR = BASE_DIR / "data_warehouse" / "dw"

DB_NAME = "dw_frota"
ADMIN_URL = "postgresql+pg8000://postgres:123@localhost:5432/postgres"
DB_URL = f"postgresql+pg8000://postgres:123@localhost:5432/{DB_NAME}"

LOAD_ORDER = [
    "dim_tempo",
    "dim_localidade",
    "dim_motorizacao",
    "dim_veiculo",
    "dim_distribuidora",
    "dim_estruturatarifaria",
    "dim_resolucao",
    "fato_vendas",
    "fato_tarifa",
]


def ensure_database() -> None:
    admin_engine = create_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        exists = conn.execute(
            text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": DB_NAME}
        ).scalar()
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{DB_NAME}"'))
            print(f"[OK] Banco '{DB_NAME}' criado automaticamente.")


def main() -> None:
    ensure_database()
    engine = create_engine(DB_URL)

    missing = [name for name in LOAD_ORDER if not (DW_DIR / f"{name}.parquet").exists()]
    if missing:
        print(f"Arquivos faltando em data_warehouse/dw/: {missing}. Execute python etl/02_load_dw.py primeiro.")
        return

    with engine.begin() as conn:
        conn.execute(
            text(
                "DROP TABLE IF EXISTS fato_vendas, fato_tarifa, dim_tempo, dim_localidade, "
                "dim_motorizacao, dim_veiculo, dim_distribuidora, dim_estruturatarifaria, "
                "dim_resolucao CASCADE;"
            )
        )

    for table_name in LOAD_ORDER:
        df = pd.read_parquet(DW_DIR / f"{table_name}.parquet")
        df.to_sql(table_name, engine, if_exists="replace", index=False, chunksize=10_000)
        print(f"[OK] {table_name} carregada no PostgreSQL ({len(df):,} linhas)")

    ddl_statements = [
        # Primary Keys nas 7 dimensoes
        'ALTER TABLE dim_tempo ADD PRIMARY KEY ("idTempo");',
        'ALTER TABLE dim_localidade ADD PRIMARY KEY ("idLocalidade");',
        'ALTER TABLE dim_motorizacao ADD PRIMARY KEY ("idMotorizacao");',
        'ALTER TABLE dim_veiculo ADD PRIMARY KEY ("idVeiculo");',
        'ALTER TABLE dim_distribuidora ADD PRIMARY KEY ("idDistribuidora");',
        'ALTER TABLE dim_estruturatarifaria ADD PRIMARY KEY ("idEstruturaTarifaria");',
        'ALTER TABLE dim_resolucao ADD PRIMARY KEY ("idResolucao");',
        # Foreign Keys em fato_vendas
        'ALTER TABLE fato_vendas ADD CONSTRAINT fk_fv_tempo FOREIGN KEY ("idTempo") REFERENCES dim_tempo ("idTempo");',
        'ALTER TABLE fato_vendas ADD CONSTRAINT fk_fv_localidade FOREIGN KEY ("idLocalidade") REFERENCES dim_localidade ("idLocalidade");',
        'ALTER TABLE fato_vendas ADD CONSTRAINT fk_fv_veiculo FOREIGN KEY ("idVeiculo") REFERENCES dim_veiculo ("idVeiculo");',
        'ALTER TABLE fato_vendas ADD CONSTRAINT fk_fv_motorizacao FOREIGN KEY ("idMotorizacao") REFERENCES dim_motorizacao ("idMotorizacao");',
        # Foreign Keys em fato_tarifa
        'ALTER TABLE fato_tarifa ADD CONSTRAINT fk_ft_tempo FOREIGN KEY ("idTempo") REFERENCES dim_tempo ("idTempo");',
        'ALTER TABLE fato_tarifa ADD CONSTRAINT fk_ft_localidade FOREIGN KEY ("idLocalidade") REFERENCES dim_localidade ("idLocalidade");',
        'ALTER TABLE fato_tarifa ADD CONSTRAINT fk_ft_distribuidora FOREIGN KEY ("idDistribuidora") REFERENCES dim_distribuidora ("idDistribuidora");',
        'ALTER TABLE fato_tarifa ADD CONSTRAINT fk_ft_estrutura FOREIGN KEY ("idEstruturaTarifaria") REFERENCES dim_estruturatarifaria ("idEstruturaTarifaria");',
        'ALTER TABLE fato_tarifa ADD CONSTRAINT fk_ft_resolucao FOREIGN KEY ("idResolucao") REFERENCES dim_resolucao ("idResolucao");',
        # Indices nas FKs das tabelas fato
        'CREATE INDEX IF NOT EXISTS idx_fato_vendas_tempo ON fato_vendas ("idTempo");',
        'CREATE INDEX IF NOT EXISTS idx_fato_vendas_loc ON fato_vendas ("idLocalidade");',
        'CREATE INDEX IF NOT EXISTS idx_fato_vendas_mot ON fato_vendas ("idMotorizacao");',
        'CREATE INDEX IF NOT EXISTS idx_fato_tarifa_tempo ON fato_tarifa ("idTempo");',
        'CREATE INDEX IF NOT EXISTS idx_fato_tarifa_loc ON fato_tarifa ("idLocalidade");',
        'CREATE INDEX IF NOT EXISTS idx_fato_tarifa_dist ON fato_tarifa ("idDistribuidora");',
        'CREATE INDEX IF NOT EXISTS idx_fato_tarifa_est ON fato_tarifa ("idEstruturaTarifaria");',
        'CREATE INDEX IF NOT EXISTS idx_fato_tarifa_res ON fato_tarifa ("idResolucao");',
    ]
    with engine.begin() as conn:
        for stmt in ddl_statements:
            conn.execute(text(stmt))
    print("[OK] Chaves primarias, chaves estrangeiras e indices criados no PostgreSQL.")


if __name__ == "__main__":
    main()
