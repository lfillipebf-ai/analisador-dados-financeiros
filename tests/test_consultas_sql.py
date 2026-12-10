import sqlite3
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "transacoes.csv"
SQL_FILE = BASE_DIR / "sql" / "consultas.sql"


def test_consultas_sql_executam_e_retornam_resultados_esperados():
    dados = pd.read_csv(DATA_FILE, dtype={"valor": "string"})
    dados["valor_centavos"] = dados["valor"].map(
        lambda valor: int(Decimal(valor) * 100)
    ).astype("int64")
    dados = pd.concat(
        [
            dados,
            pd.DataFrame(
                [{
                    "id": 31,
                    "data": "2026-04-10",
                    "categoria": "Salário",
                    "tipo": "Receita",
                    "descricao": "Receita sem despesas no mês",
                    "valor": "1000.00",
                    "forma_pagamento": "Transferência",
                    "valor_centavos": 100000,
                }]
            ),
        ],
        ignore_index=True,
    )
    script = SQL_FILE.read_text(encoding="utf-8")

    with sqlite3.connect(":memory:") as conexao:
        dados.to_sql("transacoes", conexao, index=False)

        consulta_atual = ""
        resultados = []

        for linha in script.splitlines():
            consulta_atual += linha + "\n"

            if sqlite3.complete_statement(consulta_atual):
                if consulta_atual.strip():
                    cursor = conexao.execute(consulta_atual)
                    resultados.append(cursor.fetchall())
                consulta_atual = ""

        assert len(resultados) == 13
        assert not consulta_atual.strip()

        assert resultados[0][0][0] == pytest.approx(14900.00)
        assert resultados[1][0][0] == pytest.approx(6583.70)
        assert resultados[2][0][0] == pytest.approx(8316.30)

        assert resultados[5] == [
            ("2026-01", 4850.0, 2130.1, 2719.9),
            ("2026-02", 5100.0, 2185.3, 2914.7),
            ("2026-03", 4950.0, 2268.3, 2681.7),
            ("2026-04", 1000.0, 0.0, 1000.0),
        ]

        assert len(resultados[3]) > 0
        assert sum(linha[2] for linha in resultados[3]) == pytest.approx(100.0)
        assert len(resultados[7]) == 5
        assert len(resultados[9]) == 4
        assert resultados[9][-1] == ("2026-04", 0.0, 2268.3, -100.0)
        assert len(resultados[11]) == 31
        assert len(resultados[12]) == 7
        for tipo in {linha[0] for linha in resultados[12]}:
            participacao = sum(linha[5] for linha in resultados[12] if linha[0] == tipo)
            assert participacao == pytest.approx(100.0)
