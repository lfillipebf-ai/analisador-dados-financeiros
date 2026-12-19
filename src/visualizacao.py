"""Geração dos gráficos financeiros."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import FuncFormatter

from src.config import OUTPUT_DIR
from src.indicadores import calcular_resumo_mensal
from src.validacao import _obter_centavos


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
