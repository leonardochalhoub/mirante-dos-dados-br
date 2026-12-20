---
id: T-20261220-pbf-audit-c-relatorio-c2
title: "Relatório: validar campos obrigatórios e SQL não vazio"
status: ready
format_version: 3
profile: standard
effort: S
budget_iterations: 2
agent: claude
parent: (none)
depends_on: []

touches_paths:
  - pipelines/audit/pbf_estados_df/build_report.py
  - tests/audit/
creates_paths: []
tests:
  paths:
    - tests/audit/
source_note: "(none)"
created: 2026-12-20T17:42:10Z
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
signed_off_at: 2026-12-20T17:42:13Z
accepted: false
accepted_by: (none)
accepted_at: (none)
evidence_refs: []
signed_off_sig: hmac-sha256-v3:2190ab3e:48aee639d40eb566926a61157c0c30ccb325299c41431978bce884747d2482bf
---

# "Relatório: validar campos obrigatórios e SQL não vazio"

> **Why:** o dono precisa de um relatório legível com os números e o SQL de cada checagem.

Papel: worker Clara | agentspec:python:code-documenter; leia a definição dele em `/home/leochalhoub/.claude/plugins/marketplaces/agentspec/plugin/agents/python/code-documenter.md` e atue como tal.
**Sua primeira linha de saída, literal:** `Papel: agentspec:python:code-documenter · fonte: AgentSpec · modelo: claude-sonnet-5-5 · esforço: low` (o painel lê esta linha).

---

## Papéis

- supervisor: Sonia | agentspec:architect:genai-architect
- worker: Clara | agentspec:python:code-documenter
- juiz: Juca | agentspec:python:code-reviewer
- juiz: Dara | agentspec:test:data-quality-analyst

## Goal

Ajustar `pipelines/audit/pbf_estados_df/build_report.py` (já criado no ciclo 1) para validar o que lê de um `results.json` (formato do runner) e grava um relatório Markdown em pt-BR.

---

## Context

CLI: `python build_report.py --results <results.json> --out <relatorio.md>`. Falha (exit != 0, sem criar o arquivo) se faltar qualquer das 10 checagens: freshness, nulls, duplicates, coverage, silver_gold_coverage, recon_valor, recon_n_benef, recon_populacao, recon_deflator, ratios. O relatório tem: título, data de `generated_at` (AAAA-MM-DD), uma tabela-resumo com uma linha por checagem `| `nome` | PASS|WARN|FAIL | resumo |`, uma seção por checagem com TODOS os números do `row` e o SQL literal em bloco ```sql, e uma seção `Achados` que explica em português cada WARN/FAIL. Regras: freshness = WARN se `gold_built_ts` tem mais de 30 dias frente a `generated_at` (diga a idade em dias); nulls = FAIL se qualquer `null_*` > 0; duplicates = FAIL se dup_keys > 0; coverage = FAIL se missing_pairs > 0; silver_gold_coverage = WARN se anos_only_in_silver > 0 (diga o ano e quantos meses a silver tem nele); recon_* = FAIL se n_mismatch > 0; ratios = FAIL se qualquer n_mismatch_* > 0; senão PASS. O texto não contém token nem nome de variável de credencial. Fixtures em `tests/audit/fixtures/`; o eval é `tests/audit/test_build_report.py`.
## Ciclo anterior

- causa: o juiz Codex refutou o ciclo 1: `_carrega` só checa a presença de `row` e `sql`; `row` vazio ou sem os contadores (ex.: `null_populacao`, `n_mismatch_percapita`) vira PASS; `sql` vazio passa.
- correcao: validar, por checagem, as colunas do contrato (as de `tests/audit/oracle.json`; `max_abs_diff_rs` em recon_valor é opcional) e `sql` com texto não vazio; qualquer falta = exit != 0 sem criar o arquivo. Evals novos em `tests/audit/test_build_report.py`.
- skill: fabrica-licoes, "relatório gerado: validar campos obrigatórios por checagem, não só a presença da chave".
- escada: c2 em Sonnet 5.5 low (c1 Haiku high).

Só leitura no Databricks (SELECT/WITH). Nunca escreva em tabela, rode job ou imprima o token. NÃO altere os arquivos de `tests/audit/` (são o eval, escritos pelo supervisor).

---

## Pedido do dono

"o relatório com os números e o SQL usado."
"Só leitura: SELECT, DESCRIBE e SHOW."

---

## Behavior

- **B-1** [pedido: "o relatório com os números e o SQL usado."] — GIVEN um results.json completo WHEN o relatório é gerado THEN cada número e cada SQL aparecem literalmente e a tabela-resumo traz o status certo por regra.
- **B-2** [pedido: "o relatório com os números e o SQL usado."] — GIVEN results.json incompleto WHEN roda THEN falha sem criar o arquivo.

---

## Bordas

- entrada: eval_1 (resultado incompleto)
- legado: n/a — arquivo novo
- colisao: n/a — caminho novo
- tempo: eval_1 (idade do gold em dias frente a generated_at, não frente ao relógio)
- falha: eval_1 (checagem faltando)
- real: n/a — o relatório real é gerado depois, sobre o results.json do Databricks

---

## Success Criteria

```bash
# eval_1: relatório por regra, SQL literal e falha com resultado incompleto
eval_1() {
  cd "$(git rev-parse --show-toplevel)" && "$HOME/miniconda3/envs/dev-env/bin/python" -m pytest tests/audit/test_build_report.py -q
}
```

---

## Validation Card

```yaml
success_criteria:
  - id: eval_1
    description: relatório por regra, SQL literal e falha com resultado incompleto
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
    model: sonnet
    effort: low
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
