"""Leitura, validação e normalização das transações."""
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

from src.config import COLUNAS_OBRIGATORIAS, DATA_FILE, MAX_CENTAVOS, TIPOS_VALIDOS

CENTAVO = Decimal("0.01")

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
