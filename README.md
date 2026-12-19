# Analisador de Dados Financeiros

![CI](https://github.com/lfillipebf-ai/analisador-dados-financeiros/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-3776AB?logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-an%C3%A1lise%20de%20dados-150458?logo=pandas&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-banco%20local-003B57?logo=sqlite&logoColor=white)

Pipeline de análise de dados financeiros desenvolvido em **Python**, com validação de arquivos CSV, tratamento monetário preciso, indicadores, persistência SQLite, consultas SQL, gráficos e relatórios.

O projeto demonstra um fluxo reproduzível de dados — da entrada à geração de resultados — com testes automatizados e integração contínua.

> **Dados demonstrativos:** todas as transações versionadas neste repositório são fictícias. O projeto tem finalidade educacional e não oferece aconselhamento financeiro.

## Visão geral

A aplicação lê um CSV, valida sua estrutura e conteúdo, calcula indicadores e gera artefatos para análise posterior. Os valores monetários são convertidos para **centavos inteiros** durante o processamento, evitando erros de representação binária de ponto flutuante nos cálculos de soma.

| Indicador do conjunto de exemplo | Resultado |
|---|---:|
| Transações | 30 |
| Período | Janeiro a março de 2026 |
| Receitas | R$ 14.900,00 |
| Despesas | R$ 6.583,70 |
| Saldo | R$ 8.316,30 |
| Taxa de poupança | 55,81% |

Esses números são reproduzíveis com o arquivo `data/transacoes.csv`.

## Funcionalidades

- Importação de transações por CSV.
- Validação de colunas obrigatórias, IDs únicos, datas ISO, campos textuais, tipos e valores monetários.
- Rejeição de valores negativos, não finitos, com mais de duas casas decimais ou fora do limite suportado.
- Cálculo de receitas, despesas, saldo e taxa de poupança.
- Resumos mensais e por categoria, com quantidades, médias e participações percentuais.
- Indicadores complementares: ticket médio, maiores movimentações e categoria de maior despesa.
- Persistência local em SQLite, com chave primária, restrições, índices e valor exato em centavos.
- Execução integrada de 13 consultas SQL com agregações, CTEs e funções de janela.
- Três gráficos gerados com Matplotlib.
- Exportação de relatórios CSV.
- Notebook Jupyter que reutiliza as funções do pipeline principal.
- Testes automatizados e CI nas versões Python 3.11, 3.12 e 3.13.

## Demonstração dos resultados

### Despesas por categoria

![Despesas por categoria](assets/despesas_por_categoria.png)

### Receitas e despesas por mês

![Receitas e despesas por mês](assets/evolucao_mensal.png)

### Evolução do saldo mensal

![Evolução do saldo mensal](assets/saldo_mensal.png)

## Tecnologias

| Tecnologia | Responsabilidade |
|---|---|
| Python 3.11+ | Linguagem e execução do pipeline |
| Pandas | Leitura, validação, transformação e agregação |
| NumPy | Tipos numéricos e limites de inteiros |
| Decimal | Conversão monetária sem arredondamento implícito |
| SQLite | Persistência local e execução das consultas |
| SQL | Consultas analíticas |
| Matplotlib | Visualizações |
| Pytest | Testes automatizados |
| Ruff | Análise estática e padronização |
| Jupyter | Exploração complementar |
| GitHub Actions | Integração contínua |

## Arquitetura

O fluxo principal está documentado em [docs/architecture.md](docs/architecture.md). O código está dividido por responsabilidade: configuração, validação, indicadores, persistência, relatórios, visualização e orquestração da CLI.

```mermaid
flowchart TD
    A["CSV de transações"] --> B["Leitura e validação"]
    B --> C["Normalização monetária em centavos"]
    C --> D["Indicadores e agregações"]
    D --> E["Banco SQLite"]
    D --> F["Relatórios CSV"]
    D --> G["Gráficos PNG"]
    E --> H["Consultas SQL"]
    I["Pytest + Ruff + Notebook"] --> J["GitHub Actions"]
    B --> I
    D --> I
```

## Como executar

### 1. Clonar o repositório

```bash
git clone https://github.com/lfillipebf-ai/analisador-dados-financeiros.git
cd analisador-dados-financeiros
```

### 2. Criar e ativar o ambiente virtual

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar dependências

Para executar a aplicação:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Para executar também as ferramentas de desenvolvimento:

```bash
pip install -r requirements-dev.txt
```

### 4. Executar a análise

```bash
python -m src.analise
```

É possível informar um CSV e uma pasta de saída diferentes:

```bash
python -m src.analise --input data/transacoes.csv --output-dir output
```

Para consultar os argumentos:

```bash
python -m src.analise --help
```

## Arquivos gerados

A execução cria a pasta de saída (por padrão, `output/`) com:

| Arquivo | Conteúdo |
|---|---|
| `financeiro.db` | Tabela SQLite `transacoes`, incluindo `valor_centavos` |
| `resumo.csv` | Indicadores financeiros gerais |
| `resumo_mensal.csv` | Indicadores agrupados por mês |
| `resumo_categorias.csv` | Totais, médias e participações por tipo e categoria |
| `indicadores_detalhados.csv` | Tickets médios, maiores valores e contagens |
| `despesas_por_categoria.png` | Distribuição de despesas por categoria |
| `evolucao_mensal.png` | Comparação de receitas e despesas |
| `saldo_mensal.png` | Evolução do saldo mensal |

A pasta de saída não é versionada.

## Consultas SQL

O arquivo [sql/consultas.sql](sql/consultas.sql) contém 13 consultas para SQLite:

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
12. Histórico completo.
13. Análise por tipo e categoria.

As consultas usam `GROUP BY`, agregações, CTEs, `NULLIF`, `LAG` e funções de janela. Execute-as no banco gerado pelo pipeline, pois ele contém a coluna `valor_centavos`.

## Testes e qualidade

Instale as dependências de desenvolvimento e execute:

```bash
pytest -v --cov=src.analise --cov-report=term-missing
ruff check .
```

A suíte verifica cálculos, precisão monetária, validação de entradas, persistência SQLite (incluindo chave primária e índices), consultas SQL, notebook e execução completa pela linha de comando. O pipeline também executa as 13 consultas antes de finalizar a geração dos artefatos.

A integração contínua executa, em Python 3.11, 3.12 e 3.13:

1. Instalação das dependências de desenvolvimento.
2. Verificação estática com Ruff.
3. Compilação dos módulos.
4. Testes com relatório de cobertura.
5. Execução do notebook.
6. Execução integral do pipeline em diretório limpo.
7. Execução das 13 consultas analíticas sobre o banco gerado.\n8. Publicação dos relatórios como artefato da execução.

## Estrutura do projeto

```text
analisador-dados-financeiros/
├── .github/
│   ├── dependabot.yml
│   └── workflows/
│       └── ci.yml
├── assets/
├── data/
│   └── transacoes.csv
├── docs/
│   └── architecture.md
├── notebooks/
│   └── analise_financeira.ipynb
├── sql/
│   └── consultas.sql
├── src/
│   └── analise.py
├── tests/
│   ├── test_analise.py
│   ├── test_consultas_sql.py
│   ├── test_notebook.py
│   └── test_pipeline.py
├── .gitignore
├── pyproject.toml
├── README.md
├── requirements-dev.txt
└── requirements.txt
```

## Escopo e limitações

- O banco SQLite é local e destinado a demonstração; não há serviço multiusuário ou sincronização entre máquinas.
- O CSV de exemplo é fictício e pequeno; não representa um sistema contábil ou bancário.
- Os indicadores descrevem os registros fornecidos e não fazem projeções ou recomendações financeiras.
- A aplicação não substitui controles de acesso, auditoria ou infraestrutura de produção.

## Autor

**Luis Fillipe Backer Faria**

- [GitHub](https://github.com/lfillipebf-ai)
- [LinkedIn](https://www.linkedin.com/in/luis-fillipe-backer-faria)
