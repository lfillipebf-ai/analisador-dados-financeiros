import sqlite3

import pandas as pd
import pytest

from src.analise import (
    calcular_indicadores,
    calcular_indicadores_detalhados,
    calcular_resumo_categorias,
    calcular_resumo_mensal,
    carregar_dados,
    gerar_graficos,
    salvar_indicadores_detalhados,
    salvar_resumo_categorias,
    salvar_sqlite,
)


def criar_csv(tmp_path, conteudo):
    arquivo = tmp_path / "transacoes.csv"
    arquivo.write_text(conteudo, encoding="utf-8")
    return arquivo


def test_calcular_indicadores():
    df = pd.DataFrame(
        {
            "tipo": ["Receita", "Receita", "Despesa", "Despesa"],
            "valor": [1000.0, 500.0, 300.0, 200.0],
        }
    )

    receitas, despesas, saldo, taxa = calcular_indicadores(df)

    assert receitas == 1500.0
    assert despesas == 500.0
    assert saldo == 1000.0
    assert taxa == pytest.approx((1000 / 1500) * 100)


def test_calcular_indicadores_sem_receita():
    df = pd.DataFrame({"tipo": ["Despesa"], "valor": [100.0]})

    receitas, despesas, saldo, taxa = calcular_indicadores(df)

    assert receitas == 0.0
    assert despesas == 100.0
    assert saldo == -100.0
    assert taxa == 0.0


def test_calcular_resumo_mensal():
    df = pd.DataFrame(
        {
            "mes": ["2026-01", "2026-01", "2026-02"],
            "tipo": ["Receita", "Despesa", "Despesa"],
            "valor": [1000.0, 400.0, 200.0],
        }
    )

    resumo = calcular_resumo_mensal(df)

    assert resumo["mes"].tolist() == ["2026-01", "2026-02"]
    assert resumo.loc[0, "receitas"] == 1000.0
    assert resumo.loc[0, "despesas"] == 400.0
    assert resumo.loc[0, "saldo"] == 600.0
    assert resumo.loc[0, "taxa_poupanca"] == pytest.approx(60.0)
    assert resumo.loc[1, "receitas"] == 0.0
    assert resumo.loc[1, "despesas"] == 200.0
    assert resumo.loc[1, "saldo"] == -200.0
    assert resumo.loc[1, "taxa_poupanca"] == 0.0


def test_gerar_graficos_cria_tres_arquivos(tmp_path):
    df = pd.DataFrame(
        {
            "mes": ["2026-01", "2026-01", "2026-02"],
            "tipo": ["Receita", "Despesa", "Despesa"],
            "categoria": ["Salário", "Moradia", "Alimentação"],
            "valor": [1000.0, 400.0, 200.0],
        }
    )

    gerar_graficos(df, tmp_path)

    assert (tmp_path / "despesas_por_categoria.png").is_file()
    assert (tmp_path / "evolucao_mensal.png").is_file()
    assert (tmp_path / "saldo_mensal.png").is_file()
    assert all(
        (tmp_path / nome).stat().st_size > 0
        for nome in [
            "despesas_por_categoria.png",
            "evolucao_mensal.png",
            "saldo_mensal.png",
        ]
    )


def test_carregar_dados_valida_e_cria_coluna_mes(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,2026-01-03,Alimentação,Despesa,Supermercado,120.50,Pix\n",
    )

    df = carregar_dados(arquivo)

    assert len(df) == 1
    assert df.loc[0, "mes"] == "2026-01"
    assert df.loc[0, "valor"] == 120.50
    assert pd.api.types.is_datetime64_any_dtype(df["data"])


def test_carregar_dados_rejeita_coluna_ausente(tmp_path):
    arquivo = criar_csv(tmp_path, "id,data,tipo,valor\n1,2026-01-03,Receita,100\n")

    with pytest.raises(ValueError, match="Colunas obrigatórias ausentes"):
        carregar_dados(arquivo)


def test_carregar_dados_rejeita_tipo_invalido(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,2026-01-03,Alimentação,Investimento,Aplicação,100,Pix\n",
    )

    with pytest.raises(ValueError, match="Tipos de transação inválidos"):
        carregar_dados(arquivo)


def test_carregar_dados_rejeita_valor_negativo(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,2026-01-03,Alimentação,Despesa,Compra,-10,Pix\n",
    )

    with pytest.raises(ValueError, match="não pode conter valores negativos"):
        carregar_dados(arquivo)


def test_carregar_dados_rejeita_data_invalida(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,data-invalida,Alimentação,Despesa,Compra,10,Pix\n",
    )

    with pytest.raises(ValueError, match="Datas inválidas"):
        carregar_dados(arquivo)


def test_carregar_dados_rejeita_ids_duplicados(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,2026-01-03,Alimentação,Despesa,Compra,10,Pix\n"
        "1,2026-01-04,Alimentação,Despesa,Outra compra,20,Pix\n",
    )

    with pytest.raises(ValueError, match="duplicados"):
        carregar_dados(arquivo)


def test_carregar_dados_rejeita_campo_textual_vazio(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,2026-01-03,,Despesa,Compra,10,Pix\n",
    )

    with pytest.raises(ValueError, match="ausentes ou vazios"):
        carregar_dados(arquivo)


def test_carregar_dados_rejeita_arquivo_vazio(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n",
    )

    with pytest.raises(ValueError, match="não contém transações"):
        carregar_dados(arquivo)


def test_carregar_dados_rejeita_valor_infinito(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,2026-01-03,Alimentação,Despesa,Compra,inf,Pix\n",
    )

    with pytest.raises(ValueError, match="Valores monetários inválidos"):
        carregar_dados(arquivo)


def test_carregar_dados_rejeita_id_fracionario(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1.5,2026-01-03,Alimentação,Despesa,Compra,10,Pix\n",
    )

    with pytest.raises(ValueError, match="números inteiros válidos"):
        carregar_dados(arquivo)


def test_carregar_dados_preserva_ids_inteiros_grandes(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "9007199254740993,2026-01-03,Alimentação,Despesa,Compra,10,Pix\n",
    )

    df = carregar_dados(arquivo)

    assert df.loc[0, "id"] == 9007199254740993


def test_carregar_dados_rejeita_id_fora_do_intervalo(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "9223372036854775808,2026-01-03,Alimentação,Despesa,Compra,10,Pix\n",
    )

    with pytest.raises(ValueError, match="intervalo de inteiros"):
        carregar_dados(arquivo)


def test_salvar_sqlite_persiste_transacoes(tmp_path):
    df = pd.DataFrame(
        {
            "id": [1, 2],
            "data": pd.to_datetime(["2026-01-03", "2026-01-04"]),
            "categoria": ["Alimentação", "Salário"],
            "tipo": ["Despesa", "Receita"],
            "descricao": ["Compra", "Pagamento"],
            "valor": [10.50, 100.00],
            "forma_pagamento": ["Pix", "Transferência"],
            "mes": ["2026-01", "2026-01"],
        }
    )
    banco = tmp_path / "dados" / "financeiro.db"

    salvar_sqlite(df, banco)

    with sqlite3.connect(banco) as conexao:
        quantidade = conexao.execute(
            "SELECT COUNT(*) FROM transacoes"
        ).fetchone()[0]
        total = conexao.execute(
            "SELECT SUM(valor) FROM transacoes"
        ).fetchone()[0]

    assert quantidade == 2
    assert total == pytest.approx(110.50)



def test_carregar_dados_rejeita_arquivo_sem_coluna_id(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "2026-01-03,Alimentação,Despesa,Compra,10,Pix\n",
    )

    with pytest.raises(ValueError, match="Colunas obrigatórias ausentes"):
        carregar_dados(arquivo)



def test_carregar_dados_rejeita_precisao_decimal_extrema(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,2026-01-03,Alimentação,Despesa,Compra,0.0000000000000000000000000000000000000001,Pix\n",
    )

    with pytest.raises(ValueError, match="mais de duas casas decimais"):
        carregar_dados(arquivo)


def test_calcular_indicadores_preserva_centavos_exatos():
    df = pd.DataFrame(
        {
            "tipo": ["Receita", "Despesa", "Despesa"],
            "valor": [0.30, 0.10, 0.20],
        }
    )

    receitas, despesas, saldo, taxa = calcular_indicadores(df)

    assert receitas == 0.30
    assert despesas == 0.30
    assert saldo == 0.0
    assert taxa == 0.0


def test_carregar_dados_rejeita_mais_de_duas_casas_decimais(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,2026-01-03,Alimentação,Despesa,Compra,10.999,Pix\n",
    )

    with pytest.raises(ValueError, match="mais de duas casas decimais"):
        carregar_dados(arquivo)



def test_carregar_dados_rejeita_valor_acima_do_limite_de_centavos(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,2026-01-03,Alimentação,Despesa,Compra,999999999999999999999999999999999999999.00,Pix\n",
    )

    with pytest.raises(ValueError, match="excede o limite permitido"):
        carregar_dados(arquivo)


@pytest.mark.parametrize(
    "valor",
    [-1, 1.5, float("inf"), 9223372036854775808, "valor-invalido"],
)
def test_calcular_indicadores_rejeita_centavos_invalidos(valor):
    df = pd.DataFrame({"tipo": ["Receita"], "valor_centavos": [valor]})

    with pytest.raises(ValueError, match="valor_centavos"):
        calcular_indicadores(df)


def test_calcular_indicadores_rejeita_soma_centavos_acima_do_limite():
    df = pd.DataFrame(
        {
            "tipo": ["Receita", "Receita"],
            "valor_centavos": [9223372036854775807, 1],
        }
    )

    with pytest.raises(ValueError, match="soma dos valores monetários"):
        calcular_indicadores(df)


def test_calcular_indicadores_rejeita_soma_de_valores_acima_do_limite():
    df = pd.DataFrame(
        {
            "tipo": ["Receita", "Receita"],
            "valor": ["92233720368547758.07", "0.01"],
        }
    )

    with pytest.raises(ValueError, match="soma dos valores monetários"):
        calcular_indicadores(df)

def test_carregar_dados_cria_valor_em_centavos(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,2026-01-03,Alimentação,Despesa,Compra,10.10,Pix\n",
    )

    df = carregar_dados(arquivo)

    assert df.loc[0, "valor_centavos"] == 1010
    assert df.loc[0, "valor"] == 10.10


def test_carregar_dados_rejeita_data_fora_do_formato_iso(tmp_path):
    arquivo = criar_csv(
        tmp_path,
        "id,data,categoria,tipo,descricao,valor,forma_pagamento\n"
        "1,03/01/2026,Alimentação,Despesa,Compra,10.00,Pix\n",
    )

    with pytest.raises(ValueError, match="AAAA-MM-DD"):
        carregar_dados(arquivo)


def test_salvar_sqlite_persiste_centavos_exatos(tmp_path):
    df = pd.DataFrame(
        {
            "id": [1, 2],
            "data": pd.to_datetime(["2026-01-03", "2026-01-04"]),
            "categoria": ["Alimentação", "Salário"],
            "tipo": ["Despesa", "Receita"],
            "descricao": ["Compra", "Pagamento"],
            "valor": [0.10, 0.20],
            "forma_pagamento": ["Pix", "Transferência"],
            "mes": ["2026-01", "2026-01"],
        }
    )
    banco = tmp_path / "dados" / "financeiro.db"

    salvar_sqlite(df, banco)

    with sqlite3.connect(banco) as conexao:
        total_centavos = conexao.execute(
            "SELECT SUM(valor_centavos) FROM transacoes"
        ).fetchone()[0]

    assert total_centavos == 30


def test_carregar_dados_informa_arquivo_inexistente(tmp_path):
    arquivo = tmp_path / "nao-existe.csv"

    with pytest.raises(FileNotFoundError, match="Arquivo de dados não encontrado"):
        carregar_dados(arquivo)



def test_calcular_resumo_categorias_calcula_participacao_por_tipo():
    df = pd.DataFrame(
        {
            "tipo": ["Receita", "Receita", "Despesa", "Despesa", "Despesa"],
            "categoria": ["Salário", "Freelance", "Moradia", "Alimentação", "Moradia"],
            "valor": [1000.00, 500.00, 400.00, 100.00, 200.00],
        }
    )

    resumo = calcular_resumo_categorias(df)
    despesas = resumo[resumo["tipo"] == "Despesa"].set_index("categoria")

    assert despesas.loc["Moradia", "quantidade_transacoes"] == 2
    assert despesas.loc["Moradia", "total"] == 600.00
    assert despesas.loc["Moradia", "valor_medio"] == 300.00
    assert despesas.loc["Moradia", "participacao_percentual"] == pytest.approx(600 / 700 * 100)
    assert resumo[resumo["tipo"] == "Receita"]["participacao_percentual"].sum() == pytest.approx(100.0)
    assert despesas["participacao_percentual"].sum() == pytest.approx(100.0)


def test_calcular_indicadores_detalhados():
    df = pd.DataFrame(
        {
            "tipo": ["Receita", "Despesa", "Despesa"],
            "categoria": ["Salário", "Moradia", "Alimentação"],
            "valor": [1000.00, 400.00, 100.00],
        }
    )

    indicadores = calcular_indicadores_detalhados(df)

    assert indicadores["quantidade_transacoes"] == 3
    assert indicadores["quantidade_categorias"] == 3
    assert indicadores["ticket_medio_geral"] == 500.00
    assert indicadores["ticket_medio_despesas"] == 250.00
    assert indicadores["maior_despesa"] == 400.00
    assert indicadores["maior_receita"] == 1000.00
    assert indicadores["categoria_com_maior_despesa"] == "Moradia"


def test_salvar_resumo_categorias_cria_csv(tmp_path):
    df = pd.DataFrame(
        {
            "tipo": ["Despesa", "Despesa"],
            "categoria": ["Moradia", "Alimentação"],
            "valor": [400.00, 100.00],
        }
    )

    resumo = calcular_resumo_categorias(df)
    salvar_resumo_categorias(resumo, tmp_path)

    arquivo = tmp_path / "resumo_categorias.csv"
    assert arquivo.is_file()
    assert len(pd.read_csv(arquivo)) == 2



def test_salvar_indicadores_detalhados_cria_csv(tmp_path):
    indicadores = {
        "quantidade_transacoes": 30,
        "ticket_medio_geral": 716.12,
        "categoria_com_maior_despesa": "Moradia",
    }

    salvar_indicadores_detalhados(indicadores, tmp_path)

    arquivo = tmp_path / "indicadores_detalhados.csv"
    assert arquivo.is_file()
    resultado = pd.read_csv(arquivo).set_index("indicador")
    assert resultado.loc["quantidade_transacoes", "valor"] == "30"
    assert float(resultado.loc["ticket_medio_geral", "valor"]) == pytest.approx(716.12)
    assert resultado.loc["categoria_com_maior_despesa", "valor"] == "Moradia"



def test_calcular_indicadores_rejeita_tipo_de_transacao_invalido():
    df = pd.DataFrame({"tipo": ["Transferência"], "valor": [100.00]})

    with pytest.raises(ValueError, match="Tipos de transação inválidos"):
        calcular_indicadores(df)


def test_calcular_indicadores_rejeita_coluna_tipo_ausente():
    df = pd.DataFrame({"valor": [100.00]})

    with pytest.raises(ValueError, match="coluna 'tipo'"):
        calcular_indicadores(df)


def test_calcular_resumo_mensal_rejeita_coluna_mes_ausente():
    df = pd.DataFrame({"tipo": ["Receita"], "valor": [100.00]})

    with pytest.raises(ValueError, match="coluna 'mes'"):
        calcular_resumo_mensal(df)


def test_calcular_resumo_categorias_rejeita_coluna_categoria_ausente():
    df = pd.DataFrame({"tipo": ["Receita"], "valor": [100.00]})

    with pytest.raises(ValueError, match="coluna 'categoria'"):
        calcular_resumo_categorias(df)
