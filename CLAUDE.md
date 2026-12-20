# mirante-dos-dados-br

Plataforma de dados públicos do Brasil (medallion no Databricks, catálogo `mirante_prd`; site em GitHub Pages, deploy no merge em main).

- Databricks só leitura nas auditorias: SELECT/DESCRIBE/SHOW. Credencial vem de `~/mirante-dos-dados-br/.env.local` (`DATABRICKS_TOKEN`), nunca em git.
- Testes das auditorias: `conda activate dev-env && python -m pytest tests/audit -q`.
- Fábrica: `export CVG_HOME=/home/leochalhoub/fabrica/.agents`; medidor em `factory/runs.jsonl`.
- Versão: sem regra.
