"""Orquestração do pipeline e interface de linha de comando."""
import argparse
from pathlib import Path

from src.config import (
    BASE_DIR,
    COLUNAS_OBRIGATORIAS,
    DATA_FILE,
    DB_FILE,
    MAX_CENTAVOS,
    OUTPUT_DIR,
    TIPOS_VALIDOS,
)
from src.indicadores import (
    calcular_indicadores,
    calcular_indicadores_detalhados,
    calcular_resumo_categorias,
    calcular_resumo_mensal,
)
from src.persistencia import executar_consultas_sql, salvar_sqlite
from src.relatorios import (
    salvar_indicadores_detalhados,
    salvar_resumo,
    salvar_resumo_categorias,
    salvar_resumo_mensal,
)
from src.validacao import CENTAVO, carregar_dados
from src.visualizacao import gerar_graficos

__all__ = [
    "BASE_DIR",
    "CENTAVO",
    "COLUNAS_OBRIGATORIAS",
    "DATA_FILE",
    "DB_FILE",
    "MAX_CENTAVOS",
    "OUTPUT_DIR",
    "TIPOS_VALIDOS",
    "calcular_indicadores",
    "calcular_indicadores_detalhados",
    "calcular_resumo_categorias",
    "calcular_resumo_mensal",
    "carregar_dados",
    "executar_analise",
    "executar_consultas_sql",
    "gerar_graficos",
    "main",
    "salvar_indicadores_detalhados",
    "salvar_resumo",
    "salvar_resumo_categorias",
    "salvar_resumo_mensal",
    "salvar_sqlite",
]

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
