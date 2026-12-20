---
id: T-20261220-pbf-audit-b-runner-d
title: "Runner: guarda como propriedade de segurança, SHOW/DESCRIBE, SMALLINT e redação"
status: ready
format_version: 3
profile: standard
effort: S
budget_iterations: 2
agent: claude
parent: (none)
depends_on: []

touches_paths:
  - pipelines/audit/pbf_estados_df/run_audit.py
  - tests/audit/
creates_paths: []
tests:
  paths:
    - tests/audit/
source_note: "(none)"
created: 2026-12-20T17:37:39Z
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
signed_off_at: 2026-12-20T17:37:50Z
accepted: false
accepted_by: (none)
accepted_at: (none)
evidence_refs: []
signed_off_sig: hmac-sha256-v3:2190ab3e:bd7e771bf2894d587d7c049e5c068f4d5e8476c329e84c9d7e167177e56a0f2e
---

# "Runner: guarda como propriedade de segurança, SHOW/DESCRIBE, SMALLINT e redação"

> **Why:** o juiz Codex achou furos reais na guarda de somente-leitura e na serialização.

Papel: worker Bruno | agentspec:test:data-quality-analyst; leia a definição dele em `/home/leochalhoub/.claude/plugins/marketplaces/agentspec/plugin/agents/test/data-quality-analyst.md` e atue como tal.
**Sua primeira linha de saída, literal:** `Papel: agentspec:test:data-quality-analyst · fonte: AgentSpec · modelo: claude-sonnet-5-5 · esforço: medium` (o painel lê esta linha).

---

## Papéis

- supervisor: Sonia | agentspec:architect:genai-architect
- worker: Bruno | agentspec:test:data-quality-analyst
- juiz: Juca | agentspec:python:code-reviewer
- juiz: Dara | agentspec:test:data-quality-analyst

## Goal

Ajustar `pipelines/audit/pbf_estados_df/run_audit.py` para passar `tests/audit/test_run_audit_mutants.py` e continuar passando `tests/audit/test_run_audit.py`.

---

## Context

Contrato (revisado no ciclo d): `coerce(tipo:str, valor)` converte pela coluna (INT/BIGINT/LONG/SHORT/TINYINT→int, DOUBLE/FLOAT/DECIMAL(...)→float, demais→valor como veio, None→None; `type(got) is type(esperado)`); `EXPECTED_CHECKS` = as 10 checagens do contrato; `run_checks(texto_sql, execute, generated_at, secrets=())`; `assert_read_only` rejeita instrução incompleta, CTE sem SELECT final, duas instruções sem `;`, comentário aninhado escondendo escrita. O executor real usa `manifest.schema.columns[].type_name` com `coerce`.
## Ciclo anterior

- causa: o juiz Codex refutou o c2 (Sonnet low): a guarda tentou ser parser SQL e ficou sem fim (sintaxe incompleta, adjacência de comandos); SHOW/DESCRIBE, permitidos pelo pedido, eram recusados; `coerce` sem SMALLINT; redação do segredo depois de minusculizar o nome da coluna. Antes, o ciclo 1 foi refutado por: guarda aceita `WITH x AS (SELECT 1)`, `SELECT 1 SELECT 2` e é burlada por comentário de bloco aninhado; valores saem como string (JSON_ARRAY); `checks.sql` vazio ou incompleto gera results.json com 0 checagens; segredo não é redigido de linhas, SQL e stderr.
- correcao (muda o desenho, não o modelo): a guarda é uma propriedade de SEGURANÇA, não um parser: ignora comentários (aninhados) e literais, exige UMA instrução que comece por SELECT, WITH, SHOW ou DESCRIBE e nenhuma palavra de escrita/DDL; sintaxe quebrada é problema do servidor. Evals em `tests/audit/test_run_audit_mutants.py` (revistos); `run_audit.py` ganha `coerce(tipo, valor)` (tipos da manifest), `EXPECTED_CHECKS` (as 10 checagens, `run_checks` levanta RuntimeError se faltar ou sobrar), `secrets=` em `run_checks` (substitui por `[REDIGIDO]` em linhas e SQL) e guarda que entende comentários aninhados e exige SELECT final.
- skill: fabrica-licoes, "guarda de SQL somente leitura: testar comentário aninhado, CTE sem SELECT e duas instruções".
- escada: este é a folha `-d` em Sonnet 5.5 medium (c1 Haiku high, c2 Sonnet low).

Só leitura no Databricks (SELECT/WITH). Nunca escreva em tabela, rode job ou imprima o token. NÃO altere os arquivos de `tests/audit/` (são o eval, escritos pelo supervisor).

---

## Pedido do dono

"Só leitura: SELECT, DESCRIBE e SHOW." e "Token e credenciais nunca vão para git, PR, relatório ou log."
"Só leitura: SELECT, DESCRIBE e SHOW."

---

## Behavior

- **B-1** [pedido: "Só leitura: SELECT, DESCRIBE e SHOW."] — GIVEN escrita, DDL, múltiplas instruções ou escrita escondida em comentário aninhado WHEN passa pela guarda THEN `ValueError`; SELECT/WITH/SHOW/DESCRIBE (mesmo mal formados) passam.
- **B-2** [pedido: "Token e credenciais nunca vão para git, PR, relatório ou log."] — GIVEN um segredo em linha ou SQL WHEN `run_checks(secrets=[...])` THEN ele não aparece no resultado.
- **B-3** [pedido: "Só leitura: SELECT, DESCRIBE e SHOW."] — GIVEN colunas tipadas e checks.sql incompleto WHEN roda THEN números saem numéricos e faltar checagem é RuntimeError.

---

## Bordas

- entrada: eval_1 (SQL malformado e aninhado)
- legado: eval_2 (testes do ciclo 1 seguem verdes)
- colisao: n/a — mesmo arquivo do ciclo 1
- tempo: n/a — sem relógio
- falha: eval_1 (checks.sql vazio ou parcial)
- real: eval_2 roda o CLI contra o Databricks

---

## Success Criteria

```bash
# eval_1: mutantes do runner
eval_1() {
  cd "$(git rev-parse --show-toplevel)" && "$HOME/miniconda3/envs/dev-env/bin/python" -m pytest tests/audit/test_run_audit_mutants.py -q
}

# eval_2: testes do ciclo 1 e CLI real
eval_2() {
  cd "$(git rev-parse --show-toplevel)" && "$HOME/miniconda3/envs/dev-env/bin/python" -m pytest tests/audit/test_run_audit.py -q
}
```

---

## Validation Card

```yaml
success_criteria:
  - id: eval_1
    description: mutantes do runner
    runnable: bash
    check_type: deterministic
    verifies: [B-1, B-2, B-3]
    terminal: true
    expected_duration_sec: 120
  - id: eval_2
    description: testes do ciclo 1 e CLI real
    runnable: bash
    check_type: deterministic
    verifies: [B-1, B-3]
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
