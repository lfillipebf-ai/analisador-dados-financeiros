# Arquitetura e fluxo de dados

## Objetivo

O projeto é um pipeline local e reproduzível para transformar transações fictícias em indicadores, relatórios, gráficos e consultas SQL. O ponto de entrada é `src/analise.py`, que orquestra módulos separados em `src/`: `validacao.py`, `indicadores.py`, `persistencia.py`, `relatorios.py`, `visualizacao.py` e `config.py`. O notebook é complementar e reutiliza as funções do pipeline.

## Fluxo

1. **Entrada:** o CSV é lido como texto para evitar conversões implícitas de IDs e valores monetários.
2. **Validação:** são verificadas as colunas obrigatórias, campos textuais, IDs únicos e inteiros, datas no formato ISO, tipos permitidos e valores monetários finitos e não negativos.
3. **Normalização monetária:** cada valor é convertido com `Decimal` para centavos inteiros. Valores com mais de duas casas decimais são rejeitados, não arredondados silenciosamente.
4. **Transformação:** o pipeline calcula indicadores gerais, mensais, por categoria e indicadores complementares.
5. **Persistência:** as transações são gravadas em SQLite, incluindo a coluna `valor_centavos`.
6. **Saídas:** são gerados quatro CSVs, um banco SQLite e três gráficos PNG.
7. **Consulta:** o pipeline executa as consultas de `sql/consultas.sql` no banco recém-gerado e valida que todas foram processadas.

## Diagrama

```mermaid
flowchart TD
    CSV["data/transacoes.csv"] --> LOAD["carregar_dados"]
    LOAD --> VALIDATE["Validação estrutural e semântica"]
    VALIDATE --> MONEY["Decimal → centavos inteiros"]
    MONEY --> CALC["Indicadores e agregações"]
    CALC --> DB["output/financeiro.db"]
    CALC --> REPORTS["Relatórios CSV"]
    CALC --> CHARTS["Gráficos PNG"]
    DB --> SQL["Execução das 13 consultas SQL"]
    NOTEBOOK["Notebook Jupyter"] --> LOAD
    TESTS["Pytest"] --> PIPELINE["Pipeline validado na CI"]
    LINT["Ruff"] --> PIPELINE
    CALC --> TESTS
```

## Decisões técnicas

### Centavos inteiros

Valores financeiros não são somados como `float`. A entrada é interpretada com `Decimal`, convertida para centavos inteiros e validada contra o limite de 64 bits. Isso evita erros clássicos de representação binária, como a soma imprecisa de 0,10 e 0,20.

`valor_centavos` é a representação monetária canônica nos cálculos de totais e na persistência. A coluna `valor` em reais é mantida como campo de apresentação/compatibilidade com relatórios e gráficos; portanto, existem conversões para ponto flutuante nas saídas, mas elas não são usadas para somas financeiras.

### SQLite

SQLite foi escolhido por ser simples de reproduzir localmente, sem servidor externo. É adequado ao escopo didático do projeto. Para múltiplos usuários simultâneos, controle de acesso e operação contínua, seria necessário avaliar um banco servidor e uma camada de aplicação.

### Separação de responsabilidades

Cada módulo mantém uma responsabilidade específica: validação e normalização, cálculos, persistência e consultas SQL, exportação, gráficos e orquestração. Essa separação permite testar cada etapa e executar o fluxo completo pela função `executar_analise` ou pela CLI (`python -m src.analise`).

## Contrato do CSV

| Coluna | Regra |
|---|---|
| `id` | Inteiro não negativo e único |
| `data` | Data válida em `AAAA-MM-DD` |
| `categoria` | Texto obrigatório |
| `tipo` | `Receita` ou `Despesa` |
| `descricao` | Texto obrigatório |
| `valor` | Número finito, não negativo e com até duas casas decimais |
| `forma_pagamento` | Texto obrigatório |

## Limitações conhecidas

- O armazenamento é local e não implementa autenticação ou autorização.
- Não existe API ou interface web; a execução é por CLI e notebook.
- O dataset é pequeno, fictício e voltado à demonstração.
- A tabela é criada com chave primária, restrições e índices. A cada execução, os registros são substituídos dentro de uma transação para manter o banco de saída reproduzível; o banco continua sendo um artefato local, não uma base operacional de longo prazo.
