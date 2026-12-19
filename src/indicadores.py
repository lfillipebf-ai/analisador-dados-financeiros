"""Cálculo dos indicadores financeiros."""
import pandas as pd

from src.validacao import _obter_centavos, _validar_tipos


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
