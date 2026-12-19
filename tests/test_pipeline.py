from pathlib import Path
import sqlite3

import pandas as pd

from src.analise import main


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "transacoes.csv"


def test_execucao_completa_pela_cli_gera_todos_os_artefatos(tmp_path, capsys):
    output_dir = tmp_path / "resultado"

    main(["--input", str(DATA_FILE), "--output-dir", str(output_dir)])

    saida = capsys.readouterr().out
    assert "Transações analisadas: 30" in saida
    assert "Receitas: R$ 14,900.00" in saida
    assert "Despesas: R$ 6,583.70" in saida
    assert "Saldo: R$ 8,316.30" in saida
    assert "Taxa de poupança: 55.81%" in saida
    assert "Consultas SQL executadas: 13" in saida

    arquivos = {
        "financeiro.db",
        "resumo.csv",
        "resumo_mensal.csv",
        "resumo_categorias.csv",
        "indicadores_detalhados.csv",
        "despesas_por_categoria.png",
        "evolucao_mensal.png",
        "saldo_mensal.png",
    }
    assert arquivos == {arquivo.name for arquivo in output_dir.iterdir()}

    for nome in (
        "despesas_por_categoria.png",
        "evolucao_mensal.png",
        "saldo_mensal.png",
    ):
        assert (output_dir / nome).read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

    resumo = pd.read_csv(output_dir / "resumo.csv").set_index("indicador")
    assert resumo.loc["Total de receitas", "valor"] == 14900.00
    assert resumo.loc["Total de despesas", "valor"] == 6583.70
    assert resumo.loc["Saldo", "valor"] == 8316.30

    with sqlite3.connect(output_dir / "financeiro.db") as conexao:
        quantidade, total_centavos = conexao.execute(
            "SELECT COUNT(*), SUM(valor_centavos) FROM transacoes"
        ).fetchone()
        chave_primaria = conexao.execute(
            "PRAGMA table_info(transacoes)"
        ).fetchall()
        indices = conexao.execute(
            "PRAGMA index_list(transacoes)"
        ).fetchall()
        receitas_centavos, despesas_centavos = conexao.execute(
            """
            SELECT
                SUM(CASE WHEN tipo = 'Receita' THEN valor_centavos ELSE 0 END),
                SUM(CASE WHEN tipo = 'Despesa' THEN valor_centavos ELSE 0 END)
            FROM transacoes
            """
        ).fetchone()

    assert quantidade == 30
    assert total_centavos == 2148370
    assert next(coluna for coluna in chave_primaria if coluna[1] == "id")[5] == 1
    assert {indice[1] for indice in indices} >= {
        "idx_transacoes_data",
        "idx_transacoes_tipo_categoria",
        "idx_transacoes_forma_pagamento",
    }
    assert receitas_centavos == 1490000
    assert despesas_centavos == 658370


def test_cli_aceita_caminhos_personalizados(tmp_path, capsys):
    arquivo_csv = tmp_path / "entrada.csv"
    arquivo_csv.write_text(
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,2026-01-01,Salário,Receita,Pagamento,100.00,Pix\n"
        "2,2026-01-02,Moradia,Despesa,Aluguel,40.00,Pix\n",
        encoding="utf-8",
    )
    output_dir = tmp_path / "saida-personalizada"

    main(["--input", str(arquivo_csv), "--output-dir", str(output_dir)])

    saida = capsys.readouterr().out
    assert "Transações analisadas: 2" in saida
    assert (output_dir / "financeiro.db").is_file()
    assert (output_dir / "resumo.csv").is_file()


def test_cli_apresenta_erro_claro_para_arquivo_invalido(tmp_path, capsys):
    arquivo_invalido = tmp_path / "invalido.csv"
    arquivo_invalido.write_text("id,data\n1,2026-01-01\n", encoding="utf-8")

    try:
        main(["--input", str(arquivo_invalido), "--output-dir", str(tmp_path / "saida")])
    except SystemExit as erro:
        assert erro.code == 2
    else:
        raise AssertionError("A CLI deveria encerrar com código 2 para entrada inválida.")

    erro = capsys.readouterr().err
    assert "Colunas obrigatórias ausentes" in erro
    assert not (tmp_path / "saida").exists()
