"""Exportação dos relatórios CSV."""
from pathlib import Path

import pandas as pd

from src.config import OUTPUT_DIR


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
