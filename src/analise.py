"""Pipeline de análise de transações financeiras fictícias.

Os valores monetários são convertidos para centavos inteiros durante a
validação. Isso evita erros de ponto flutuante nos cálculos financeiros.
"""

import argparse
import sqlite3
from decimal import Decimal, InvalidOperation
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "transacoes.csv"
OUTPUT_DIR = BASE_DIR / "output"
DB_FILE = OUTPUT_DIR / "financeiro.db"

COLUNAS_OBRIGATORIAS = {
    "id",
    "data",
    "categoria",
    "tipo",
    "descricao",
    "valor",
    "forma_pagamento",
}
TIPOS_VALIDOS = {"Receita", "Despesa"}
CENTAVO = Decimal("0.01")
MAX_CENTAVOS = np.iinfo("int64").max


def _converter_para_centavos(valor: object, linha: int) -> int:
    """Converte um valor decimal em centavos inteiros sem arredondamento."""
    try:
        decimal = Decimal(str(valor).strip())
    except (InvalidOperation, ValueError):
        raise ValueError(
            f"Valor monetário inválido na linha {linha}: {valor!r}."
        ) from None

    if not decimal.is_finite():
        raise ValueError(f"Valores monetários inválidos na linha {linha}.")
    if decimal < 0:
        raise ValueError("A coluna 'valor' não pode conter valores negativos.")

    limite = Decimal(int(MAX_CENTAVOS)) / Decimal(100)
    if decimal > limite:
        raise ValueError(
            f"O valor monetário na linha {linha} excede o limite permitido."
        )

    try:
        valor_com_duas_casas = decimal.quantize(CENTAVO)
    except InvalidOperation:
        raise ValueError(
            f"O valor monetário na linha {linha} possui mais de duas casas decimais."
        ) from None

    if decimal != valor_com_duas_casas:
        raise ValueError(
            f"O valor monetário na linha {linha} possui mais de duas casas decimais."
        )

    return int(decimal * 100)


def _obter_centavos(df: pd.DataFrame) -> pd.Series:
    """Obtém centavos inteiros, inclusive para DataFrames criados em memória."""
    if "valor_centavos" in df.columns:
        valores = []
        limite = Decimal(int(MAX_CENTAVOS))
        for valor in df["valor_centavos"]:
            try:
                decimal = Decimal(str(valor).strip())
            except (InvalidOperation, TypeError, ValueError):
                raise ValueError(
                    "A coluna 'valor_centavos' contém valores inválidos."
                ) from None

            if (
                not decimal.is_finite()
                or decimal != decimal.to_integral_value()
                or decimal < 0
                or decimal > limite
            ):
                raise ValueError(
                    "A coluna 'valor_centavos' deve conter inteiros não negativos "
                    "dentro do limite de 64 bits."
                )
            valores.append(int(decimal))

        if sum(valores) > int(MAX_CENTAVOS):
            raise ValueError(
                "A soma dos valores monetários excede o limite de inteiros de 64 bits."
            )
        return pd.Series(valores, index=df.index, dtype="int64")

    if "valor" not in df.columns:
        raise ValueError("O DataFrame precisa conter a coluna 'valor'.")

    valores = [
        _converter_para_centavos(valor, indice + 1)
        for indice, valor in enumerate(df["valor"])
    ]
    if sum(valores) > int(MAX_CENTAVOS):
        raise ValueError(
            "A soma dos valores monetários excede o limite de inteiros de 64 bits."
        )
    return pd.Series(valores, index=df.index, dtype="int64")


def carregar_dados(data_file: Path = DATA_FILE) -> pd.DataFrame:
    """Carrega e valida as transações financeiras antes da análise."""
    data_file = Path(data_file)
    if not data_file.is_file():
        raise FileNotFoundError(f"Arquivo de dados não encontrado: {data_file}")

    df = pd.read_csv(data_file, dtype="string")

    missing = COLUNAS_OBRIGATORIAS - set(df.columns)
    if missing:
        raise ValueError(
            f"Colunas obrigatórias ausentes: {', '.join(sorted(missing))}"
        )

    if df.empty:
        raise ValueError("O arquivo não contém transações.")

    campos_texto = ["categoria", "tipo", "descricao", "forma_pagamento"]
    for coluna in campos_texto:
        df[coluna] = df[coluna].str.strip()
        invalidos = df[coluna].isna() | df[coluna].eq("")
        if invalidos.any():
            linhas = (df.index[invalidos] + 2).tolist()
            raise ValueError(
                f"Valores ausentes ou vazios na coluna '{coluna}' "
                f"(linhas do CSV: {linhas})."
            )

    ids = []
    for linha, valor_id in enumerate(df["id"], start=2):
        try:
            numero = Decimal(str(valor_id).strip())
        except (InvalidOperation, ValueError):
            raise ValueError(
                f"A coluna 'id' deve conter apenas números inteiros válidos (linha {linha})."
            ) from None

        if not numero.is_finite() or numero != numero.to_integral_value():
            raise ValueError(
                f"A coluna 'id' deve conter apenas números inteiros válidos (linha {linha})."
            )
        if numero < 0 or numero > MAX_CENTAVOS:
            raise ValueError(
                f"Os IDs devem estar dentro do intervalo de inteiros permitido (linha {linha})."
            )
        ids.append(int(numero))

    if len(ids) != len(set(ids)):
        raise ValueError("A coluna 'id' não pode conter valores duplicados.")
    df["id"] = pd.Series(ids, index=df.index, dtype="int64")

    datas = pd.to_datetime(df["data"], format="%Y-%m-%d", errors="coerce")
    if datas.isna().any():
        linhas = (df.index[datas.isna()] + 2).tolist()
        raise ValueError(
            f"Datas inválidas no CSV (linhas: {linhas}). "
            "Use o formato AAAA-MM-DD."
        )
    df["data"] = datas

    tipos_invalidos = sorted(set(df["tipo"].unique()) - TIPOS_VALIDOS)
    if tipos_invalidos:
        raise ValueError(f"Tipos de transação inválidos: {tipos_invalidos}")

    centavos = [
        _converter_para_centavos(valor, linha)
        for linha, valor in enumerate(df["valor"], start=2)
    ]
    df["valor_centavos"] = pd.Series(centavos, index=df.index, dtype="int64")
    df["valor"] = df["valor_centavos"].astype("float64") / 100

    df["mes"] = df["data"].dt.to_period("M").astype(str)
    return df


def _validar_tipos(df: pd.DataFrame) -> None:
    """Garante que as transações usem exclusivamente os tipos permitidos."""
    if "tipo" not in df.columns:
        raise ValueError("O DataFrame precisa conter a coluna 'tipo'.")
    if df["tipo"].isna().any():
        raise ValueError("A coluna 'tipo' não pode conter valores ausentes.")

    tipos = {str(valor) for valor in df["tipo"].unique()}
    invalidos = sorted(tipos - TIPOS_VALIDOS)
    if invalidos:
        raise ValueError(f"Tipos de transação inválidos: {invalidos}")


def calcular_indicadores(df: pd.DataFrame) -> tuple[float, float, float, float]:
    """Calcula receitas, despesas, saldo e taxa de poupança."""
    _validar_tipos(df)
    centavos = _obter_centavos(df)
    receitas_centavos = int(centavos[df["tipo"] == "Receita"].sum())
    despesas_centavos = int(centavos[df["tipo"] == "Despesa"].sum())
    saldo_centavos = receitas_centavos - despesas_centavos
    taxa_poupanca = (
        saldo_centavos / receitas_centavos * 100
        if receitas_centavos
        else 0.0
    )
    return (
        receitas_centavos / 100,
        despesas_centavos / 100,
        saldo_centavos / 100,
        float(taxa_poupanca),
    )


def calcular_resumo_mensal(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula receitas, despesas, saldo e taxa de poupança por mês."""
    _validar_tipos(df)
    if "mes" not in df.columns:
        raise ValueError("O DataFrame precisa conter a coluna 'mes'.")
    dados = df[["mes", "tipo"]].copy()
    dados["valor_centavos"] = _obter_centavos(df)
    mensal = (
        dados.pivot_table(
            index="mes",
            columns="tipo",
            values="valor_centavos",
            aggfunc="sum",
            fill_value=0,
        )
        .reindex(columns=["Receita", "Despesa"], fill_value=0)
        .sort_index()
    )

    receitas = mensal["Receita"].astype("int64")
    despesas = mensal["Despesa"].astype("int64")
    saldo = receitas - despesas
    taxa = (saldo.div(receitas.where(receitas != 0)) * 100).fillna(0.0)

    resumo = pd.DataFrame(
        {
            "mes": mensal.index,
            "receitas": receitas.to_numpy() / 100,
            "despesas": despesas.to_numpy() / 100,
            "saldo": saldo.to_numpy() / 100,
            "taxa_poupanca": taxa.to_numpy(),
        }
    )
    return resumo



def calcular_resumo_categorias(df: pd.DataFrame) -> pd.DataFrame:
    """Resume quantidade, total, média e participação por tipo e categoria."""
    _validar_tipos(df)
    if "categoria" not in df.columns:
        raise ValueError("O DataFrame precisa conter a coluna 'categoria'.")
    dados = df[["tipo", "categoria"]].copy()
    dados["valor_centavos"] = _obter_centavos(df)
    resumo = (
        dados.groupby(["tipo", "categoria"], as_index=False)
        .agg(
            quantidade_transacoes=("valor_centavos", "size"),
            total_centavos=("valor_centavos", "sum"),
            media_centavos=("valor_centavos", "mean"),
        )
    )
    totais_por_tipo = resumo.groupby("tipo")["total_centavos"].transform("sum")
    resumo["participacao_percentual"] = (
        resumo["total_centavos"].div(totais_por_tipo.where(totais_por_tipo != 0)) * 100
    ).fillna(0.0)
    resumo["total"] = resumo["total_centavos"] / 100
    resumo["valor_medio"] = resumo["media_centavos"] / 100
    return (
        resumo[
            [
                "tipo",
                "categoria",
                "quantidade_transacoes",
                "total",
                "valor_medio",
                "participacao_percentual",
            ]
        ]
        .sort_values(["tipo", "total"], ascending=[True, False])
        .reset_index(drop=True)
    )


def calcular_indicadores_detalhados(df: pd.DataFrame) -> dict:
    """Calcula indicadores complementares para enriquecer o relatório geral."""
    centavos = _obter_centavos(df)
    despesas = centavos[df["tipo"] == "Despesa"]
    receitas = centavos[df["tipo"] == "Receita"]
    resumo_categorias = calcular_resumo_categorias(df)
    categorias_despesas = resumo_categorias[
        resumo_categorias["tipo"] == "Despesa"
    ]
    return {
        "quantidade_transacoes": len(df),
        "quantidade_categorias": int(df["categoria"].nunique()),
        "ticket_medio_geral": float(centavos.mean() / 100) if len(centavos) else 0.0,
        "ticket_medio_despesas": float(despesas.mean() / 100) if len(despesas) else 0.0,
        "maior_despesa": float(despesas.max() / 100) if len(despesas) else 0.0,
        "maior_receita": float(receitas.max() / 100) if len(receitas) else 0.0,
        "categoria_com_maior_despesa": (
            str(categorias_despesas.iloc[0]["categoria"])
            if not categorias_despesas.empty
            else "Nenhuma"
        ),
    }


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
            consulta_atual += linha + "\\n"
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


def formatar_reais(valor: float, _posicao: int) -> str:
    """Formata valores monetários para os eixos dos gráficos."""
    return f"R$ {valor:,.0f}".replace(",", ".")


def gerar_graficos(df: pd.DataFrame, output_dir: Path = OUTPUT_DIR) -> None:
    """Gera gráficos de despesas por categoria e evolução financeira mensal."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    formatador = FuncFormatter(formatar_reais)

    dados = df.copy()
    dados["valor_centavos"] = _obter_centavos(df)
    dados["valor"] = dados["valor_centavos"] / 100

    despesas = (
        dados[dados["tipo"] == "Despesa"]
        .groupby("categoria")["valor"]
        .sum()
        .sort_values()
    )

    fig, ax = plt.subplots(figsize=(10, 6))
    if not despesas.empty:
        barras = ax.barh(despesas.index, despesas.values)
        ax.bar_label(
            barras,
            labels=[formatar_reais(v, 0) for v in despesas.values],
            padding=5,
            fontsize=9,
        )
    else:
        ax.text(
            0.5,
            0.5,
            "Nenhuma despesa registrada",
            ha="center",
            va="center",
            transform=ax.transAxes,
        )
    ax.set_title("Despesas por categoria", loc="left", fontsize=15, pad=14)
    ax.set_xlabel("Valor (R$)")
    ax.set_ylabel("")
    ax.xaxis.set_major_formatter(formatador)
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(output_dir / "despesas_por_categoria.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    mensal = (
        dados.groupby(["mes", "tipo"])["valor"]
        .sum()
        .unstack(fill_value=0)
        .reindex(columns=["Receita", "Despesa"], fill_value=0)
        .sort_index()
    )

    fig, ax = plt.subplots(figsize=(10, 6))
    mensal.plot(kind="bar", ax=ax, width=0.75)
    for container in ax.containers:
        ax.bar_label(
            container,
            labels=[formatar_reais(float(valor), 0) for valor in container.datavalues],
            padding=3,
            fontsize=8,
        )
    ax.set_title("Receitas x despesas por mês", loc="left", fontsize=15, pad=14)
    ax.set_xlabel("Mês")
    ax.set_ylabel("Valor (R$)")
    ax.yaxis.set_major_formatter(formatador)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    ax.legend(title="Tipo", frameon=False)
    ax.tick_params(axis="x", rotation=0)
    fig.tight_layout()
    fig.savefig(output_dir / "evolucao_mensal.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    resumo = calcular_resumo_mensal(dados).set_index("mes")
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(resumo.index, resumo["saldo"], marker="o", linewidth=2)
    for mes, valor in resumo["saldo"].items():
        ax.annotate(
            formatar_reais(float(valor), 0),
            (mes, valor),
            textcoords="offset points",
            xytext=(0, 9),
            ha="center",
            fontsize=8,
        )
    ax.axhline(0, linewidth=1, alpha=0.6)
    ax.set_title("Evolução do saldo mensal", loc="left", fontsize=15, pad=14)
    ax.set_xlabel("Mês")
    ax.set_ylabel("Saldo (R$)")
    ax.yaxis.set_major_formatter(formatador)
    ax.grid(axis="y", alpha=0.25)
    ax.tick_params(axis="x", rotation=0)
    fig.tight_layout()
    fig.savefig(output_dir / "saldo_mensal.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def salvar_resumo(
    receitas: float,
    despesas: float,
    saldo: float,
    taxa: float,
    output_dir: Path = OUTPUT_DIR,
) -> None:
    """Exporta os indicadores gerais para CSV."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    resumo = pd.DataFrame(
        {
            "indicador": [
                "Total de receitas",
                "Total de despesas",
                "Saldo",
                "Taxa de poupança",
            ],
            "valor": [receitas, despesas, saldo, taxa],
        }
    )
    resumo.to_csv(output_dir / "resumo.csv", index=False, float_format="%.2f")


def salvar_resumo_mensal(
    resumo_mensal: pd.DataFrame,
    output_dir: Path = OUTPUT_DIR,
) -> None:
    """Exporta os indicadores financeiros agrupados por mês."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    resumo_mensal.to_csv(
        output_dir / "resumo_mensal.csv",
        index=False,
        float_format="%.2f",
    )



def salvar_resumo_categorias(
    resumo_categorias: pd.DataFrame,
    output_dir: Path = OUTPUT_DIR,
) -> None:
    """Exporta os indicadores agrupados por tipo e categoria."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    resumo_categorias.to_csv(
        output_dir / "resumo_categorias.csv",
        index=False,
        float_format="%.2f",
    )



def salvar_indicadores_detalhados(
    indicadores: dict,
    output_dir: Path = OUTPUT_DIR,
) -> None:
    """Exporta os indicadores complementares para um relatório CSV."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    resumo = pd.DataFrame(
        [{"indicador": nome, "valor": valor} for nome, valor in indicadores.items()]
    )
    resumo.to_csv(
        output_dir / "indicadores_detalhados.csv",
        index=False,
        float_format="%.2f",
    )


def executar_analise(data_file: Path = DATA_FILE, output_dir: Path = OUTPUT_DIR) -> dict:
    """Executa o fluxo completo e retorna os principais resultados."""
    output_dir = Path(output_dir)
    df = carregar_dados(data_file)
    receitas, despesas, saldo, taxa = calcular_indicadores(df)
    resumo_mensal = calcular_resumo_mensal(df)
    resumo_categorias = calcular_resumo_categorias(df)
    indicadores_detalhados = calcular_indicadores_detalhados(df)

    banco = output_dir / "financeiro.db"
    salvar_sqlite(df, banco)
    consultas_executadas = executar_consultas_sql(banco)
    gerar_graficos(df, output_dir)
    salvar_resumo(receitas, despesas, saldo, taxa, output_dir)
    salvar_resumo_mensal(resumo_mensal, output_dir)
    salvar_resumo_categorias(resumo_categorias, output_dir)
    salvar_indicadores_detalhados(indicadores_detalhados, output_dir)

    return {
        "quantidade_transacoes": len(df),
        "receitas": receitas,
        "despesas": despesas,
        "saldo": saldo,
        "taxa_poupanca": taxa,
        "meses_analisados": len(resumo_mensal),
        "consultas_sql_executadas": consultas_executadas,
        "indicadores_detalhados": indicadores_detalhados,
        "diretorio_saida": output_dir,
    }


def main(argv: list[str] | None = None) -> None:
    """Ponto de entrada da aplicação de linha de comando."""
    parser = argparse.ArgumentParser(
        description="Analisa transações financeiras fictícias em CSV."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=DATA_FILE,
        help="Caminho do CSV de transações (padrão: data/transacoes.csv).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=OUTPUT_DIR,
        help="Diretório para salvar banco, relatórios e gráficos.",
    )
    args = parser.parse_args(argv)

    try:
        resultado = executar_analise(args.input, args.output_dir)
    except (FileNotFoundError, ValueError) as erro:
        parser.error(str(erro))

    print("=== RESUMO FINANCEIRO ===")
    print(f"Transações analisadas: {resultado['quantidade_transacoes']}")
    print(f"Receitas: R$ {resultado['receitas']:,.2f}")
    print(f"Despesas: R$ {resultado['despesas']:,.2f}")
    print(f"Saldo: R$ {resultado['saldo']:,.2f}")
    print(f"Taxa de poupança: {resultado['taxa_poupanca']:.2f}%")
    print(f"Meses analisados: {resultado['meses_analisados']}")
    print(f"Consultas SQL executadas: {resultado['consultas_sql_executadas']}")
    print("Indicadores complementares:")
    for nome, valor in resultado["indicadores_detalhados"].items():
        print(f"  {nome.replace('_', ' ').capitalize()}: {valor}")
    print(f"Arquivos gerados em: {resultado['diretorio_saida']}")


if __name__ == "__main__":
    main()
