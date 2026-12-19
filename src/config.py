"""Configurações e constantes compartilhadas pelo projeto."""
from pathlib import Path

import numpy as np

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
MAX_CENTAVOS = np.iinfo("int64").max
