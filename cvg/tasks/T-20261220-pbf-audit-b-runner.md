---
id: T-20261220-pbf-audit-b-runner
title: "Rodar as checagens da auditoria no Databricks, só leitura, e gravar results.json"
status: ready
format_version: 3
profile: standard
effort: S
budget_iterations: 2
agent: claude
parent: (none)
depends_on: []

touches_paths:
  - tests/audit/
creates_paths:
  - pipelines/audit/pbf_estados_df/run_audit.py
tests:
  paths:
    - tests/audit/
source_note: "(none)"
created: 2026-12-20T17:29:34Z
tags: []
owner: (none)
priority: P2
severity: feature
due_date: (none)
precondition: (none)
blocked_reason: (none)
security_class: (none)
source_action_item: (none)
tracker_ref: (none)
execution_backend: claude
signed_off: true
signed_off_by: leochalhoub
signed_off_at: 2026-12-20T17:29:51Z
accepted: false
accepted_by: (none)
accepted_at: (none)
evidence_refs: []
signed_off_sig: hmac-sha256-v3:2190ab3e:0f4cf93e90c3cca0e21764410c33f1e7f560beba8de9435750a5b59b92090489
---

# "Rodar as checagens da auditoria no Databricks, só leitura, e gravar results.json"

> **Why:** sem um runner repetível a auditoria vira SQL colado à mão.

Papel: worker Bruno | agentspec:test:data-quality-analyst; leia a definição dele em `/home/leochalhoub/.claude/plugins/marketplaces/agentspec/plugin/agents/test/data-quality-analyst.md` e atue como tal.
**Sua primeira linha de saída, literal:** `Papel: agentspec:test:data-quality-analyst · fonte: AgentSpec · modelo: claude-haiku-5-5 · esforço: high` (o painel lê esta linha).

---

## Papéis

- supervisor: Sonia | agentspec:architect:genai-architect
- worker: Bruno | agentspec:test:data-quality-analyst
- juiz: Juca | agentspec:python:code-reviewer
- juiz: Dara | agentspec:test:data-quality-analyst

## Goal

Criar `pipelines/audit/pbf_estados_df/run_audit.py` (Python 3.12 stdlib, sem dependência nova) que lê `checks.sql`, executa cada consulta no warehouse do Databricks e grava `results.json`.

---

## Context

Contrato (testado em `tests/audit/test_run_audit.py`): funções `parse_checks(texto)->dict[nome,sql]` (blocos `-- name: <id>`, sem o `;` final), `assert_read_only(sql)` (levanta `ValueError` para qualquer coisa que não seja UMA instrução SELECT/WITH: escrita, DDL, OPTIMIZE, múltiplas instruções, comentário na frente de escrita, vazio; ignore comentários `--` e `/* */` e literais entre aspas ao procurar palavras), `run_checks(texto_sql, execute, generated_at)->dict` onde `execute(sql)->list[dict]` e cada consulta deve devolver EXATAMENTE 1 linha (senão `RuntimeError`); resultado `{"generated_at", "table": "mirante_prd.gold.pbf_estados_df", "checks": {nome: {"sql": ..., "row": {coluna: valor}}}}` com nomes de coluna em minúsculas. CLI: `python run_audit.py --out <results.json>`; o executor real usa a API de statements do Databricks (`databricks api post /api/2.0/sql/statements`, warehouse `9e9a68644c51f277`, host `https://dbc-cafe0a5f-07e3.cloud.databricks.com`) pelo CLI `~/bin/databricks` ou `databricks` do PATH, com o token lido de `DATABRICKS_TOKEN_2` (ou `DATABRICKS_TOKEN`) do ambiente ou de `~/mirante-dos-dados-br/.env.local`; o token NUNCA é impresso, gravado ou posto em argv (use variável de ambiente do subprocesso). Espere o statement terminar (poll). Leia `tests/audit/dbx.py` só como referência do formato da API; não importe dele.

Só leitura no Databricks (SELECT/WITH). Nunca escreva em tabela, rode job ou imprima o token. NÃO altere os arquivos de `tests/audit/` (são o eval, escritos pelo supervisor).

---

## Pedido do dono

"Só leitura: SELECT, DESCRIBE e SHOW." e "Token e credenciais nunca vão para git, PR, relatório ou log."
"Só leitura: SELECT, DESCRIBE e SHOW."

---

## Behavior

- **B-1** [pedido: "Só leitura: SELECT, DESCRIBE e SHOW."] — GIVEN qualquer SQL que não seja uma única instrução SELECT/WITH WHEN passa pela guarda THEN `ValueError`, e a guarda roda antes de cada execução.
- **B-2** [pedido: "Token e credenciais nunca vão para git, PR, relatório ou log."] — GIVEN o runner WHEN roda THEN stdout, stderr e results.json não contêm o token.
- **B-3** [pedido: "Só leitura: SELECT, DESCRIBE e SHOW."] — GIVEN o gold real WHEN o CLI roda THEN results.json tem as 10 checagens com os valores do oráculo.

---

## Bordas

- entrada: eval_1 (SQL de escrita, vários comandos, comentário na frente)
- legado: n/a — arquivo novo
- colisao: n/a — caminho novo
- tempo: eval_1 (poll do statement)
- falha: eval_1 (linha a mais vira RuntimeError)
- real: eval_1 inclui o CLI contra o Databricks

---

## Success Criteria

```bash
# eval_1: guarda, parse, executor falso e CLI real
eval_1() {
  cd "$(git rev-parse --show-toplevel)" && "$HOME/miniconda3/envs/dev-env/bin/python" -m pytest tests/audit/test_run_audit.py -q
}
```

---

## Validation Card

```yaml
success_criteria:
  - id: eval_1
    description: guarda, parse, executor falso e CLI real
    runnable: bash
    check_type: deterministic
    verifies: [B-1, B-2, B-3]
    terminal: true
    expected_duration_sec: 120

retry_policy:
  max_iterations: 2
  circuit_breaker_no_progress: 2
  on_terminal_failure: park_with_context

agent_contract:
  version: 2
  read: [intent, behavior, contract, guardrails, operations]
  produce:
    - code
  required_tools: [git, bash, python]
  timeout_minutes: 20
  sandbox_type: host
  output_artifacts: []
  mcp_dependencies: []
  emit:
    - pass
    - fail
    - retry_with_reason
    - parked_with_context
  backend_metadata:
    model: haiku
    effort: high
```

---

## Exit Check

```bash
eval_1
```

---

## Do-Not-Touch

- `tests/audit/**`, `.cvg/**`, `.github/**`, `pipelines/notebooks/**`, `app/**`

---

## Open Questions

(none)

---

## Rollback Plan

Descartar os arquivos criados em creates_paths.

---

## Observability Hooks

(none — sem observabilidade em runtime)

---

## Anti-Patterns

- **Don't alterar tests/audit** — é o eval. Faça o código passar nele.
- **Don't escrever no Databricks** — só SELECT/WITH.
- **Don't imprimir ou gravar o token** — ele só vive em `~/mirante-dos-dados-br/.env.local`.

---
