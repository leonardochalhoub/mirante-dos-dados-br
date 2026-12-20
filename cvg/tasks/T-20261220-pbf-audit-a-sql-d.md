---
id: T-20261220-pbf-audit-a-sql-d
title: "Detectar chave duplicada nas tabelas silver nas checagens da auditoria"
status: ready
format_version: 3
profile: standard
effort: S
budget_iterations: 2
agent: claude
parent: (none)
depends_on: []

touches_paths:
  - pipelines/audit/pbf_estados_df/checks.sql
  - tests/audit/
creates_paths: []
tests:
  paths:
    - tests/audit/
source_note: "(none)"
created: 2026-12-20T17:20:26Z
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
signed_off_at: 2026-12-20T17:22:26Z
accepted: false
accepted_by: (none)
accepted_at: (none)
evidence_refs: []
signed_off_sig: hmac-sha256-v3:2190ab3e:e6da75af1efd9195c056a7689eb8fd184f3f94a03b4bfe69948670fd7347407b
---

# "Detectar chave duplicada nas tabelas silver nas checagens da auditoria"

> **Why:** o juiz Codex achou checagens que reportam 0 divergências com dado faltante ou duplicado.

Papel: worker Sofia | agentspec:data-engineering:sql-optimizer; leia a definição dele em `/home/leochalhoub/.claude/plugins/marketplaces/agentspec/plugin/agents/data-engineering/sql-optimizer.md` e atue como tal.
**Sua primeira linha de saída, literal:** `Papel: agentspec:data-engineering:sql-optimizer · fonte: AgentSpec · modelo: claude-sonnet-5-5 · esforço: medium` (o painel lê esta linha).

---

## Papéis

- supervisor: Sonia | agentspec:architect:genai-architect
- worker: Sofia | agentspec:data-engineering:sql-optimizer
- juiz: Juca | agentspec:python:code-reviewer
- juiz: Dara | agentspec:test:data-quality-analyst

## Goal

Ajustar (ciclo d, Sonnet 5.5 medium) `pipelines/audit/pbf_estados_df/checks.sql` para passar `tests/audit/test_checks_mutants.py` (e continuar passando `test_checks_sql.py`), sem mudar nomes de consultas nem colunas do contrato.

---

## Context

Contrato de colunas: o mesmo do ciclo 1 (ver `tests/audit/oracle.json` e `test_checks_sql.py`). Leia `tests/audit/test_checks_mutants.py`: cada mutante planta NULL, denominador zero, grupo silver com NULL misturado ou chave duplicada e exige `n_mismatch >= 1` (ou `missing_pairs == 26`). Regra: divergência inclui NULL de um lado e valor do outro; `<=>`/`IS DISTINCT FROM` ou COALESCE explícito.
## Ciclo anterior

- causa: o juiz Codex refutou o c2 (Haiku): `recon_populacao`, `recon_deflator`, `recon_valor` e `recon_n_benef` aceitam chave duplicada idêntica nas silver (COUNT(DISTINCT)/MIN/SUM escondem a repetição); o ciclo 1 já tinha sido refutado por:  as checagens `recon_*` e `ratios` contam divergência com comparação que vira NULL (COUNT_IF ignora), `coverage` calcula `missing_pairs` pela contagem bruta de linhas (chave duplicada esconde par faltante) e `recon_n_benef`/`recon_populacao`/`recon_deflator` usam MIN/COUNT(DISTINCT) que ignoram NULL.
- correcao: acrescentados mutantes de chave duplicada em `tests/audit/test_checks_mutants.py`; o `checks.sql` passa a contar como divergência a chave duplicada nas silver (Ano,Mes,uf), (Ano,uf) e (Ano), além de que NULL onde deveria haver valor, denominador zero, grupo com NULL misturado e chave duplicada sejam divergência. `missing_pairs` = 27 × n_anos − pares DISTINTOS (Ano, uf).
- skill: fabrica-licoes, "rodar o juiz antes do aceite; eval com mutantes (NULL e duplicata) para checagem SQL; escada: c2 em Sonnet low".

Só leitura no Databricks (SELECT/WITH). Nunca escreva em tabela, rode job ou imprima o token. NÃO altere os arquivos de `tests/audit/` (são o eval, escritos pelo supervisor).

---

## Pedido do dono

"Auditoria de uma tabela gold do mirante_prd que alimenta o site: frescor, nulos, duplicatas e reconciliação gold × silver"
"Só leitura: SELECT, DESCRIBE e SHOW."

---

## Behavior

- **B-1** [pedido: "frescor, nulos, duplicatas e reconciliação gold × silver"] — GIVEN dado sintético com NULL, zero ou chave duplicada WHEN a checagem roda THEN a divergência é contada.
- **B-2** [pedido: "Só leitura: SELECT, DESCRIBE e SHOW."] — GIVEN o checks.sql corrigido WHEN roda contra o gold real THEN os valores do oráculo continuam iguais e só há SELECT/WITH.

---

## Bordas

- entrada: eval_1 (NULL, zero, duplicata)
- legado: eval_2 (oráculo do ciclo 1 segue passando)
- colisao: n/a — mesmo arquivo do ciclo 1
- tempo: n/a — sem relógio
- falha: eval_1 (cada mutante nomeia a consulta)
- real: eval_2 roda contra o Databricks real

---

## Success Criteria

```bash
# eval_1: mutantes e duplicatas detectados
eval_1() {
  cd "$(git rev-parse --show-toplevel)" && "$HOME/miniconda3/envs/dev-env/bin/python" -m pytest tests/audit/test_checks_mutants.py -q
}

# eval_2: oráculo e só leitura
eval_2() {
  cd "$(git rev-parse --show-toplevel)" && "$HOME/miniconda3/envs/dev-env/bin/python" -m pytest tests/audit/test_checks_sql.py -q
}
```

---

## Validation Card

```yaml
success_criteria:
  - id: eval_1
    description: mutantes e duplicatas detectados
    runnable: bash
    check_type: deterministic
    verifies: [B-1]
    terminal: true
    expected_duration_sec: 120
  - id: eval_2
    description: oráculo e só leitura
    runnable: bash
    check_type: deterministic
    verifies: [B-2]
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
    model: sonnet
    effort: medium
```

---

## Exit Check

```bash
eval_1 && eval_2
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
