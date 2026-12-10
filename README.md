# Analisador de Dados Financeiros

![CI](https://github.com/lfillipebf-ai/analisador-dados-financeiros/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.11--3.13-blue)
![License](https://img.shields.io/badge/License-Educational-lightgrey)

Projeto de portfólio em **Python** que transforma transações financeiras fictícias em indicadores, relatórios CSV, consultas SQL e visualizações.

O objetivo é demonstrar um fluxo completo de análise de dados: entrada, validação, transformação, cálculo, persistência, consulta e apresentação dos resultados.

> **Aviso:** todos os registros incluídos no repositório são fictícios. O projeto tem finalidade educacional e não fornece aconselhamento financeiro.

## Funcionalidades

- Importação de transações a partir de CSV.
- Validação de colunas, identificadores, datas, categorias, tipos e valores.
- Conversão de valores monetários para centavos inteiros, evitando imprecisão de ponto flutuante nos cálculos.
- Cálculo de receitas, despesas, saldo e taxa de poupança.
- Resumo mensal dos indicadores.
- Análise por categoria com quantidade, valor total, média e participação percentual por tipo.
- Indicadores complementares: ticket médio geral e de despesas, maiores movimentações e categoria de maior despesa.
- Persistência dos dados em SQLite.
- 13 consultas SQL com agregações, CTEs e funções de janela.
- Geração de três gráficos com Matplotlib, incluindo rótulos de valores para facilitar a leitura.
- Exportação dos indicadores complementares em relatório CSV próprio.
- Exportação de relatórios em CSV.
- Testes automatizados com Pytest.
- Integração contínua com GitHub Actions.

## Tecnologias

| Tecnologia | Utilização |
|---|---|
| Python 3.11–3.13 | Linguagem principal e versões verificadas na integração contínua |
| Pandas | Leitura, validação e transformação dos dados |
| NumPy | Operações numéricas e tipos inteiros |
| SQLite | Persistência local das transações |
| SQL | Consultas e indicadores analíticos |
| Matplotlib | Geração dos gráficos |
| Pytest | Testes automatizados |
| GitHub Actions | Integração contínua |
| Jupyter Notebook | Exploração complementar dos dados |

## Estrutura do projeto

```text
analisador-dados-financeiros/
├── .github/
│   └── workflows/
│       └── ci.yml
├── assets/
│   ├── despesas_por_categoria.png
│   ├── evolucao_mensal.png
│   └── saldo_mensal.png
├── data/
│   └── transacoes.csv
├── notebooks/
│   └── analise_financeira.ipynb
├── sql/
│   └── consultas.sql
├── src/
│   └── analise.py
├── tests/
│   ├── test_analise.py
│   ├── test_consultas_sql.py
│   └── test_notebook.py
├── .gitignore
├── README.md
└── requirements.txt
```

Os arquivos produzidos durante a execução são gravados em `output/` por padrão. Essa pasta não é versionada.

## Como executar

### 1. Clonar o repositório

```bash
git clone https://github.com/lfillipebf-ai/analisador-dados-financeiros.git
cd analisador-dados-financeiros
```

### 2. Criar um ambiente virtual

Windows:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar as dependências

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Executar a análise completa

```bash
python src/analise.py
```

O comando utiliza `data/transacoes.csv` e grava os resultados em `output/`.

Também é possível informar outro arquivo CSV e outro diretório de saída:

```bash
python src/analise.py --input data/transacoes.csv --output-dir output
```

Para consultar as opções disponíveis:

```bash
python src/analise.py --help
```

### 5. Executar os testes

```bash
pytest -v
```

Os testes verificam cálculos gerais, mensais e por categoria, indicadores complementares, validações de entrada, precisão monetária, persistência SQLite, geração dos gráficos e execução das consultas SQL.

## Arquivos gerados

| Arquivo | Conteúdo |
|---|---|
| `financeiro.db` | Banco SQLite com as transações e valores em centavos |
| `resumo.csv` | Indicadores financeiros gerais |
| `resumo_mensal.csv` | Indicadores agrupados por mês |
| `resumo_categorias.csv` | Quantidade, total, média e participação por categoria e tipo |
| `indicadores_detalhados.csv` | Indicadores complementares, como tickets médios e maiores movimentações |
| `despesas_por_categoria.png` | Distribuição das despesas por categoria |
| `evolucao_mensal.png` | Comparação entre receitas e despesas mensais |
| `saldo_mensal.png` | Evolução do saldo mensal |

## Resultados do conjunto de dados de exemplo

O CSV incluído possui 30 transações fictícias distribuídas entre janeiro e março de 2026. A execução reproduz os seguintes indicadores:

| Indicador | Resultado |
|---|---:|
| Receitas | R$ 14.900,00 |
| Despesas | R$ 6.583,70 |
| Saldo | R$ 8.316,30 |
| Taxa de poupança | 55,81% |

Resumo mensal:

| Mês | Receitas | Despesas | Saldo |
|---|---:|---:|---:|
| 2026-01 | R$ 4.850,00 | R$ 2.130,10 | R$ 2.719,90 |
| 2026-02 | R$ 5.100,00 | R$ 2.185,30 | R$ 2.914,70 |
| 2026-03 | R$ 4.950,00 | R$ 2.268,30 | R$ 2.681,70 |

Os resultados são reproduzíveis a partir de `data/transacoes.csv`.

## Visualizações

Os gráficos abaixo são exemplos gerados pelo pipeline:

### Despesas por categoria

![Despesas por categoria](assets/despesas_por_categoria.png)

### Receitas e despesas por mês

![Receitas e despesas por mês](assets/evolucao_mensal.png)

### Evolução do saldo mensal

![Evolução do saldo mensal](assets/saldo_mensal.png)

## Consultas SQL

O arquivo `sql/consultas.sql` contém 13 consultas para SQLite:

1. Total de receitas.
2. Total de despesas.
3. Saldo geral.
4. Despesas por categoria e participação percentual.
5. Receitas por categoria.
6. Resumo mensal de receitas, despesas e saldo.
7. Taxa de poupança mensal.
8. Cinco maiores despesas.
9. Despesas por forma de pagamento.
10. Variação das despesas em relação ao mês anterior.
11. Quantidade de transações e valor médio por categoria.
12. Histórico completo de transações.
13. Análise por tipo e categoria, com quantidade, valor médio e participação percentual.

As consultas usam `GROUP BY`, agregações, CTEs (`WITH`), `NULLIF`, `LAG` e funções de janela. Elas devem ser executadas no banco `output/financeiro.db`, criado pelo pipeline, pois ele contém a coluna `valor_centavos`.

## Estrutura dos dados de entrada

O arquivo `data/transacoes.csv` contém:

| Coluna | Descrição |
|---|---|
| `id` | Identificador inteiro e único |
| `data` | Data no formato `AAAA-MM-DD` |
| `categoria` | Categoria da movimentação |
| `tipo` | `Receita` ou `Despesa` |
| `descricao` | Descrição da transação |
| `valor` | Valor não negativo, com até duas casas decimais |
| `forma_pagamento` | Meio utilizado na movimentação |

Durante o processamento, o programa cria as colunas derivadas `mes` e `valor_centavos`. A segunda armazena o valor monetário como inteiro para preservar a precisão dos cálculos e das consultas SQL.

## Integração contínua

O GitHub Actions executa automaticamente:

1. Instalação das dependências nas versões Python 3.11, 3.12 e 3.13.
2. Compilação dos módulos e testes.
3. Execução da suíte de testes.
4. Execução de todas as células do notebook para verificar seu funcionamento.
5. Execução completa da análise em um diretório limpo.
6. Publicação dos relatórios gerados como artefato da execução.

## Autor

**Luis Fillipe Backer Faria**

- GitHub: [lfillipebf-ai](https://github.com/lfillipebf-ai)
- Repositório: [analisador-dados-financeiros](https://github.com/lfillipebf-ai/analisador-dados-financeiros)
