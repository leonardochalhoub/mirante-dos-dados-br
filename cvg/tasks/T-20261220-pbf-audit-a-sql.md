---
id: T-20261220-pbf-audit-a-sql
title: "Escrever as checagens SQL da auditoria de pbf_estados_df"
status: ready
format_version: 3
profile: standard  # lite | standard | full — scales required zones to effort/blast-radius (see docs/concepts/profiles.md)
effort: S  # LEAF: XS|S|M|L. NODE: XL|XXL (must declare children; never delegated directly).
budget_iterations: 2
agent: claude
parent: (none)  # FEATURE-altitude PRD/SDD this task decomposes from (path or url); the task DISTILLS it, never embeds it
depends_on: []

touches_paths:
  - tests/audit/
creates_paths:
  - pipelines/audit/pbf_estados_df/checks.sql
tests:
  paths:
    - tests/audit/
source_note: "(none)"
created: 2026-12-20T17:01:28Z
tags: []
owner: (none)
priority: P2
severity: feature  # cosmetic | refactor | feature | bugfix | security | financial-critical
due_date: (none)
precondition: (none)
blocked_reason: (none)
security_class: (none)
source_action_item: (none)
tracker_ref: (none)  # optional vendor-neutral backlink: <tracker>:<reference>
execution_backend: claude  # OPEN STRING naming the executor. L must use a backend listed in TASKSPEC_LONG_HORIZON_BACKENDS.
signed_off: false  # flipped true by safe-to-delegate.sh — the autonomy contract; nothing runs unattended without it
signed_off_by: (none)  # who/what signed off (e.g. luan, safe-to-delegate.sh)
signed_off_at: (none)  # ISO-8601 timestamp of sign-off
accepted: false  # flipped true by accept-task.sh AFTER execution — closes the loop (evals re-run from clean checkout + blast-radius + envelope)
accepted_by: (none)
accepted_at: (none)
evidence_refs: []

---

# "Escrever as checagens SQL da auditoria de pbf_estados_df"

> **Why:** o site publica números do PBF por UF/ano; ninguém confere frescor, cobertura e reconciliação com a silver.

Papel: worker Sofia | agentspec:data-engineering:sql-optimizer; leia a definição dele em `/home/leochalhoub/.claude/plugins/marketplaces/agentspec/plugin/agents/data-engineering/sql-optimizer.md` e atue como tal.
**Sua primeira linha de saída, literal:** `Papel: agentspec:data-engineering:sql-optimizer · fonte: AgentSpec · modelo: claude-haiku-5-5 · esforço: high` (o painel lê esta linha).

---

## Papéis

- supervisor: Sonia | agentspec:architect:genai-architect
- worker: Sofia | agentspec:data-engineering:sql-optimizer
- juiz: Juca | agentspec:python:code-reviewer
- juiz: Dara | agentspec:test:data-quality-analyst

## Goal

Criar `pipelines/audit/pbf_estados_df/checks.sql`: 10 consultas nomeadas (somente SELECT/WITH) que auditam `mirante_prd.gold.pbf_estados_df`; cada uma devolve exatamente 1 linha com as colunas de contrato abaixo.

---

## Context

Gold: `mirante_prd.gold.pbf_estados_df` (Ano, uf, n_benef, valor_nominal em **R$ bilhões**, valor_2021, populacao, pbfPerBenef, pbfPerCapita, _gold_built_ts); build em `pipelines/notebooks/gold/pbf_estados_df.py` (valor_nominal = sum(total_estado)/1e9 da `silver.pbf_total_uf_mes`; n_benef = n_ano da silver; populacao de `silver.populacao_uf_ano`; valor_2021 = valor_nominal × `silver.ipca_deflators_2021.deflator_to_2021`; pbfPerBenef = valor_2021×1e9/n_benef; pbfPerCapita = valor_2021×1e9/populacao). Silver tem `_silver_built_ts` e `mes_competencia` (YYYYMM).
Formato do arquivo: cada consulta precedida por uma linha `-- name: <id>` e terminada por UM `;` (sem outro `;`, nem em comentário). Nomes e colunas (1 linha cada; nomes de coluna em minúsculas via alias):
- `freshness`: gold_built_ts, silver_built_ts, silver_max_competencia (max mes_competencia da silver), gold_max_ano
- `nulls`: n_rows, null_ano, null_uf, null_n_benef, null_valor_nominal, null_valor_2021, null_populacao, null_pbfperbenef, null_pbfpercapita
- `duplicates`: dup_keys (chaves (Ano,uf) com mais de 1 linha)
- `coverage`: n_rows, n_ufs, n_anos, min_ano, max_ano, missing_pairs (27 × n_anos − n_rows)
- `silver_gold_coverage`: anos_only_in_silver (anos da silver ausentes no gold), max_ano_only_in_silver, meses_silver_nesse_ano (meses distintos desse ano na silver)
- `recon_valor`: n_pairs, n_mismatch, max_abs_diff_rs (gold.valor_nominal×1e9 contra soma de total_estado da silver; divergência = diferença > R$ 1 ou par sem correspondente)
- `recon_n_benef`: n_pairs, n_mismatch (gold.n_benef contra n_ano da silver)
- `recon_populacao`: n_pairs, n_mismatch (contra silver.populacao_uf_ano)
- `recon_deflator`: n_pairs, n_mismatch (valor_2021 contra valor_nominal × deflator, tolerância relativa 1e-9)
- `ratios`: n_mismatch_perbenef, n_mismatch_percapita (recalculo das duas razões, tolerância relativa 1e-6)
Só leitura no Databricks (SELECT/WITH). Nunca escreva em tabela, rode job ou imprima o token. NÃO altere os arquivos de `tests/audit/` (são o eval, escritos pelo supervisor).

---

## Pedido do dono

"Auditoria de uma tabela gold do mirante_prd que alimenta o site: frescor, nulos, duplicatas e reconciliação gold × silver" [pedido: "frescor, nulos, duplicatas e reconciliação gold × silver"]
"Só leitura: SELECT, DESCRIBE e SHOW."

---

## Behavior

- **B-1** [pedido: "frescor, nulos, duplicatas e reconciliação gold × silver"] — GIVEN o gold atual WHEN cada consulta de checks.sql roda no warehouse THEN devolve 1 linha com as colunas do contrato e os valores do oráculo.
- **B-2** [pedido: "Só leitura"] — GIVEN checks.sql WHEN lido THEN só contém SELECT/WITH, 1 `;` por consulta e nenhuma palavra de escrita.

---

## Bordas

- entrada: n/a — sem entrada externa
- legado: n/a — arquivo novo
- colisao: n/a — caminho novo
- tempo: eval_1 (warehouse pode demorar a ligar; o teste aguarda)
- falha: eval_1 (coluna faltando falha com nome da coluna)
- real: eval_1 roda contra o Databricks real

---

## Success Criteria

```bash
# eval_1: nomes, só leitura e valores contra o oráculo
eval_1() {
  source ~/miniconda3/etc/profile.d/conda.sh && conda activate dev-env && cd "$(git rev-parse --show-toplevel)" && python -m pytest tests/audit/test_checks_sql.py -q
}
```

---

## Validation Card

```yaml
success_criteria:
  - id: eval_1
    description: nomes, só leitura e valores contra o oráculo
    runnable: bash
    check_type: deterministic
    verifies: [B-1, B-2]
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
