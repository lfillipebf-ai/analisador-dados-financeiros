"""Persistência SQLite e execução das consultas SQL."""
import sqlite3
from pathlib import Path

import pandas as pd

from src.config import BASE_DIR, DB_FILE
from src.validacao import _obter_centavos


def salvar_sqlite(df: pd.DataFrame, db_file: Path = DB_FILE) -> None:
    """Persiste as transações no SQLite, incluindo o valor exato em centavos."""
    db_file = Path(db_file)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    dados = df.copy()
    dados["valor_centavos"] = _obter_centavos(df)
    if pd.api.types.is_datetime64_any_dtype(dados["data"]):
        dados["data"] = dados["data"].dt.strftime("%Y-%m-%d")

    with sqlite3.connect(db_file) as conn:
        conn.execute("DROP TABLE IF EXISTS transacoes")
        conn.execute(
            """
            CREATE TABLE transacoes (
                id INTEGER PRIMARY KEY,
                data TEXT NOT NULL,
                categoria TEXT NOT NULL,
                tipo TEXT NOT NULL CHECK (tipo IN ('Receita', 'Despesa')),
                descricao TEXT NOT NULL,
                valor REAL NOT NULL CHECK (valor >= 0),
                forma_pagamento TEXT NOT NULL,
                valor_centavos INTEGER NOT NULL CHECK (valor_centavos >= 0),
                mes TEXT NOT NULL
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_transacoes_data ON transacoes(data)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_transacoes_tipo_categoria "
            "ON transacoes(tipo, categoria)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_transacoes_forma_pagamento "
            "ON transacoes(forma_pagamento)"
        )
        conn.execute("DELETE FROM transacoes")
        dados.to_sql("transacoes", conn, if_exists="append", index=False)


def executar_consultas_sql(
    db_file: Path,
    sql_file: Path = BASE_DIR / "sql" / "consultas.sql",
) -> int:
    """Executa todas as consultas analíticas documentadas no arquivo SQL."""
    db_file = Path(db_file)
    sql_file = Path(sql_file)
    if not sql_file.is_file():
        raise FileNotFoundError(f"Arquivo de consultas SQL não encontrado: {sql_file}")

    script = sql_file.read_text(encoding="utf-8")
    consulta_atual = ""
    quantidade = 0

    with sqlite3.connect(db_file) as conn:
        for linha in script.splitlines():
            consulta_atual += linha + "\n"
            if sqlite3.complete_statement(consulta_atual):
                if consulta_atual.strip():
                    cursor = conn.execute(consulta_atual)
                    if cursor.description is not None:
                        cursor.fetchall()
                        quantidade += 1
                consulta_atual = ""

    if consulta_atual.strip():
        raise ValueError("O arquivo SQL contém uma consulta incompleta.")
    return quantidade
