---
id: T-20261220-pbf-audit-c-relatorio-d
title: "Relatório: NULL legítimo na cobertura silver × gold"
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
created: 2026-12-20T17:43:18Z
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
signed_off_at: 2026-12-20T17:43:20Z
accepted: true
accepted_by: leochalhoub
accepted_at: 2026-12-20T17:44:17Z
evidence_refs: []
signed_off_sig: hmac-sha256-v3:2190ab3e:e222a74487339982481452b6535dc4277293fab2243d98e2ade8f9284a843d26
accepted_tier: 1
accepted_attempt_id: 1003d2ce-c327-4973-a8b8-cbf77270d412
accepted_authorization_ref: hmac-sha256-v3:2190ab3e:e222a74487339982481452b6535dc4277293fab2243d98e2ade8f9284a843d26
acceptance_record_digest: sha256:e96e3189575cc32cb29aa49b067cf9c1e849fa35f83e4cde726de5899639ea8d
---

# "Relatório: NULL legítimo na cobertura silver × gold"

> **Why:** o dono precisa de um relatório legível com os números e o SQL de cada checagem.

Papel: worker Clara | agentspec:python:code-documenter; leia a definição dele em `/home/leochalhoub/.claude/plugins/marketplaces/agentspec/plugin/agents/python/code-documenter.md` e atue como tal.
**Sua primeira linha de saída, literal:** `Papel: agentspec:python:code-documenter · fonte: AgentSpec · modelo: claude-haiku-5-5 · esforço: high` (o painel lê esta linha).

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

- causa: o juiz Codex refutou o c2 (Sonnet low): `_carrega` rejeita `max_ano_only_in_silver` e `meses_silver_nesse_ano` nulos mesmo com `anos_only_in_silver = 0`, resultado legítimo (cobertura completa); a validação confunde coluna faltando com NULL do SQL. Antes, o ciclo 1 foi refutado: `_carrega` só checa a presença de `row` e `sql`; `row` vazio ou sem os contadores (ex.: `null_populacao`, `n_mismatch_percapita`) vira PASS; `sql` vazio passa.
- correcao (chave presente com NULL é válida só nessas duas colunas quando anos_only_in_silver = 0; contadores continuam sem NULL): validar, por checagem, as colunas do contrato (as de `tests/audit/oracle.json`; `max_abs_diff_rs` em recon_valor é opcional) e `sql` com texto não vazio; qualquer falta = exit != 0 sem criar o arquivo. Evals novos em `tests/audit/test_build_report.py`.
- skill: fabrica-licoes, "relatório gerado: validar campos obrigatórios por checagem, não só a presença da chave".
- escada: folha `-d` em Sonnet 5.5 medium (c1 Haiku high, c2 Sonnet low).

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
    effort: medium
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
