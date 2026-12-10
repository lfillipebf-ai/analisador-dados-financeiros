-- Consultas SQL do projeto
-- Banco: SQLite
-- Tabela: transacoes
-- O pipeline grava valor_centavos como inteiro para preservar precisão monetária.
-- Execute as consultas individualmente no SQLite.

-- 1. Total de receitas
SELECT ROUND(COALESCE(SUM(valor_centavos), 0) / 100.0, 2) AS total_receitas
FROM transacoes
WHERE tipo = 'Receita';

-- 2. Total de despesas
SELECT ROUND(COALESCE(SUM(valor_centavos), 0) / 100.0, 2) AS total_despesas
FROM transacoes
WHERE tipo = 'Despesa';

-- 3. Saldo geral
SELECT ROUND(
    COALESCE(SUM(CASE WHEN tipo = 'Receita' THEN valor_centavos ELSE -valor_centavos END), 0)
    / 100.0,
    2
) AS saldo
FROM transacoes;

-- 4. Despesas por categoria e participação no total
WITH totais AS (
    SELECT categoria, SUM(valor_centavos) AS total_categoria_centavos
    FROM transacoes
    WHERE tipo = 'Despesa'
    GROUP BY categoria
)
SELECT
    categoria,
    ROUND(total_categoria_centavos / 100.0, 2) AS total_despesas,
    ROUND(
        total_categoria_centavos * 100.0
        / NULLIF(SUM(total_categoria_centavos) OVER (), 0),
        2
    ) AS participacao_percentual
FROM totais
ORDER BY total_categoria_centavos DESC;

-- 5. Receitas por categoria
SELECT
    categoria,
    ROUND(SUM(valor_centavos) / 100.0, 2) AS total_receitas
FROM transacoes
WHERE tipo = 'Receita'
GROUP BY categoria
ORDER BY SUM(valor_centavos) DESC;

-- 6. Resumo mensal: receitas, despesas e saldo
SELECT
    strftime('%Y-%m', data) AS mes,
    ROUND(SUM(CASE WHEN tipo = 'Receita' THEN valor_centavos ELSE 0 END) / 100.0, 2) AS receitas,
    ROUND(SUM(CASE WHEN tipo = 'Despesa' THEN valor_centavos ELSE 0 END) / 100.0, 2) AS despesas,
    ROUND(SUM(CASE WHEN tipo = 'Receita' THEN valor_centavos ELSE -valor_centavos END) / 100.0, 2) AS saldo
FROM transacoes
GROUP BY strftime('%Y-%m', data)
ORDER BY mes;

-- 7. Taxa de poupança mensal
WITH resumo AS (
    SELECT
        strftime('%Y-%m', data) AS mes,
        SUM(CASE WHEN tipo = 'Receita' THEN valor_centavos ELSE 0 END) AS receitas_centavos,
        SUM(CASE WHEN tipo = 'Receita' THEN valor_centavos ELSE -valor_centavos END) AS saldo_centavos
    FROM transacoes
    GROUP BY strftime('%Y-%m', data)
)
SELECT
    mes,
    ROUND(receitas_centavos / 100.0, 2) AS receitas,
    ROUND(saldo_centavos / 100.0, 2) AS saldo,
    ROUND(saldo_centavos * 100.0 / NULLIF(receitas_centavos, 0), 2) AS taxa_poupanca_percentual
FROM resumo
ORDER BY mes;

-- 8. Cinco maiores despesas
SELECT
    date(data) AS data,
    descricao,
    categoria,
    ROUND(valor_centavos / 100.0, 2) AS valor
FROM transacoes
WHERE tipo = 'Despesa'
ORDER BY valor_centavos DESC, id
LIMIT 5;

-- 9. Despesas por forma de pagamento
SELECT
    forma_pagamento,
    ROUND(SUM(valor_centavos) / 100.0, 2) AS total_despesas
FROM transacoes
WHERE tipo = 'Despesa'
GROUP BY forma_pagamento
ORDER BY SUM(valor_centavos) DESC;

-- 10. Variação das despesas em relação ao mês anterior
WITH meses AS (
    SELECT DISTINCT strftime('%Y-%m', data) AS mes
    FROM transacoes
),
despesas_mensais AS (
    SELECT
        strftime('%Y-%m', data) AS mes,
        SUM(valor_centavos) AS total_despesas_centavos
    FROM transacoes
    WHERE tipo = 'Despesa'
    GROUP BY strftime('%Y-%m', data)
),
serie_mensal AS (
    SELECT
        meses.mes,
        COALESCE(despesas_mensais.total_despesas_centavos, 0) AS total_despesas_centavos
    FROM meses
    LEFT JOIN despesas_mensais ON despesas_mensais.mes = meses.mes
),
comparativo AS (
    SELECT
        mes,
        total_despesas_centavos,
        LAG(total_despesas_centavos) OVER (ORDER BY mes) AS despesas_mes_anterior_centavos
    FROM serie_mensal
)
SELECT
    mes,
    ROUND(total_despesas_centavos / 100.0, 2) AS despesas,
    ROUND(despesas_mes_anterior_centavos / 100.0, 2) AS despesas_mes_anterior,
    ROUND(
        (total_despesas_centavos - despesas_mes_anterior_centavos) * 100.0
        / NULLIF(despesas_mes_anterior_centavos, 0),
        2
    ) AS variacao_percentual
FROM comparativo
ORDER BY mes;

-- 11. Quantidade de transações e valor médio por categoria
SELECT
    categoria,
    COUNT(*) AS quantidade_transacoes,
    ROUND(AVG(valor_centavos) / 100.0, 2) AS valor_medio
FROM transacoes
WHERE tipo = 'Despesa'
GROUP BY categoria
ORDER BY quantidade_transacoes DESC, valor_medio DESC;

-- 12. Histórico completo de transações
SELECT
    date(data) AS data,
    tipo,
    categoria,
    descricao,
    ROUND(valor_centavos / 100.0, 2) AS valor,
    forma_pagamento
FROM transacoes
ORDER BY date(data), id;


-- 13. Análise por tipo e categoria: quantidade, total, média e participação
WITH totais AS (
    SELECT
        tipo,
        categoria,
        COUNT(*) AS quantidade_transacoes,
        SUM(valor_centavos) AS total_centavos
    FROM transacoes
    GROUP BY tipo, categoria
)
SELECT
    tipo,
    categoria,
    quantidade_transacoes,
    ROUND(total_centavos / 100.0, 2) AS total,
    ROUND(total_centavos / 100.0 / quantidade_transacoes, 2) AS valor_medio,
    ROUND(
        total_centavos * 100.0
        / NULLIF(SUM(total_centavos) OVER (PARTITION BY tipo), 0),
        2
    ) AS participacao_percentual
FROM totais
ORDER BY tipo, total_centavos DESC;
