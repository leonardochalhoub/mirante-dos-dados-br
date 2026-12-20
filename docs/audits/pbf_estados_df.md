# Relatório da auditoria — `mirante_prd.gold.pbf_estados_df`

Data da geração: 2026-12-20

## Resumo

| Checagem | Status | Resumo |
|---|---|---|
| `freshness` | WARN | gold com 122 dias frente a generated_at |
| `nulls` | PASS | dentro da regra |
| `duplicates` | PASS | dentro da regra |
| `coverage` | PASS | dentro da regra |
| `silver_gold_coverage` | WARN | 1 ano(s) só na silver |
| `recon_valor` | PASS | dentro da regra |
| `recon_n_benef` | PASS | dentro da regra |
| `recon_populacao` | PASS | dentro da regra |
| `recon_deflator` | PASS | dentro da regra |
| `ratios` | PASS | dentro da regra |

## `freshness` — WARN

| Campo | Valor |
|---|---|
| `gold_built_ts` | 2026-08-20T14:36:27 |
| `silver_built_ts` | 2026-08-20T13:15:22 |
| `silver_max_competencia` | 202606 |
| `gold_max_ano` | 2025 |

SQL:

```sql
WITH g AS (SELECT MAX(_gold_built_ts) AS ts FROM mirante_prd.gold.pbf_estados_df),
s AS (SELECT MAX(_silver_built_ts) AS ts, MAX(mes_competencia) AS max_comp FROM mirante_prd.silver.pbf_total_uf_mes),
gy AS (SELECT MAX(Ano) AS max_ano FROM mirante_prd.gold.pbf_estados_df)
SELECT
  date_format(g.ts, "yyyy-MM-dd'T'HH:mm:ss") AS gold_built_ts,
  date_format(s.ts, "yyyy-MM-dd'T'HH:mm:ss") AS silver_built_ts,
  CAST(s.max_comp AS BIGINT) AS silver_max_competencia,
  CAST(gy.max_ano AS BIGINT) AS gold_max_ano
FROM g CROSS JOIN s CROSS JOIN gy
```

## `nulls` — PASS

| Campo | Valor |
|---|---|
| `n_rows` | 351 |
| `null_ano` | 0 |
| `null_uf` | 0 |
| `null_n_benef` | 0 |
| `null_valor_nominal` | 0 |
| `null_valor_2021` | 0 |
| `null_populacao` | 0 |
| `null_pbfperbenef` | 0 |
| `null_pbfpercapita` | 0 |

SQL:

```sql
SELECT
  COUNT(*) AS n_rows,
  COUNT_IF(Ano IS NULL) AS null_ano,
  COUNT_IF(uf IS NULL) AS null_uf,
  COUNT_IF(n_benef IS NULL) AS null_n_benef,
  COUNT_IF(valor_nominal IS NULL) AS null_valor_nominal,
  COUNT_IF(valor_2021 IS NULL) AS null_valor_2021,
  COUNT_IF(populacao IS NULL) AS null_populacao,
  COUNT_IF(pbfPerBenef IS NULL) AS null_pbfperbenef,
  COUNT_IF(pbfPerCapita IS NULL) AS null_pbfpercapita
FROM mirante_prd.gold.pbf_estados_df
```

## `duplicates` — PASS

| Campo | Valor |
|---|---|
| `dup_keys` | 0 |

SQL:

```sql
SELECT COUNT(*) AS dup_keys
FROM (SELECT Ano, uf FROM mirante_prd.gold.pbf_estados_df GROUP BY Ano, uf HAVING COUNT(*) > 1) d
```

## `coverage` — PASS

| Campo | Valor |
|---|---|
| `n_rows` | 351 |
| `n_ufs` | 27 |
| `n_anos` | 13 |
| `min_ano` | 2013 |
| `max_ano` | 2025 |
| `missing_pairs` | 0 |

SQL:

```sql
SELECT
  COUNT(*) AS n_rows,
  COUNT(DISTINCT uf) AS n_ufs,
  COUNT(DISTINCT Ano) AS n_anos,
  MIN(Ano) AS min_ano,
  MAX(Ano) AS max_ano,
  27 * COUNT(DISTINCT Ano) - COUNT(DISTINCT Ano, uf) AS missing_pairs
FROM mirante_prd.gold.pbf_estados_df
```

## `silver_gold_coverage` — WARN

| Campo | Valor |
|---|---|
| `anos_only_in_silver` | 1 |
| `max_ano_only_in_silver` | 2026 |
| `meses_silver_nesse_ano` | 6 |

SQL:

```sql
WITH sa AS (SELECT DISTINCT Ano FROM mirante_prd.silver.pbf_total_uf_mes),
ga AS (SELECT DISTINCT Ano FROM mirante_prd.gold.pbf_estados_df),
faltantes AS (SELECT Ano FROM sa WHERE NOT EXISTS (SELECT 1 FROM ga WHERE ga.Ano = sa.Ano))
SELECT
  (SELECT COUNT(*) FROM faltantes) AS anos_only_in_silver,
  (SELECT MAX(Ano) FROM faltantes) AS max_ano_only_in_silver,
  (SELECT COUNT(DISTINCT mes_competencia) FROM mirante_prd.silver.pbf_total_uf_mes
     WHERE Ano = (SELECT MAX(Ano) FROM faltantes)) AS meses_silver_nesse_ano
```

## `recon_valor` — PASS

| Campo | Valor |
|---|---|
| `n_pairs` | 351 |
| `n_mismatch` | 0 |
| `max_abs_diff_rs` | 4.76837158203125e-07 |

SQL:

```sql
WITH s AS (SELECT Ano, uf, IF(COUNT_IF(total_estado IS NULL) > 0 OR COUNT(*) <> COUNT(DISTINCT Mes), NULL, SUM(total_estado)) AS total FROM mirante_prd.silver.pbf_total_uf_mes GROUP BY Ano, uf),
j AS (
  SELECT g.valor_nominal * 1e9 AS gold_rs, s.total AS silver_rs
  FROM mirante_prd.gold.pbf_estados_df g
  LEFT JOIN s ON s.Ano = g.Ano AND s.uf = g.uf
)
SELECT
  COUNT(*) AS n_pairs,
  COUNT_IF(silver_rs IS NULL OR gold_rs IS NULL OR ABS(gold_rs - silver_rs) > 1) AS n_mismatch,
  MAX(ABS(gold_rs - silver_rs)) AS max_abs_diff_rs
FROM j
```

## `recon_n_benef` — PASS

| Campo | Valor |
|---|---|
| `n_pairs` | 351 |
| `n_mismatch` | 0 |

SQL:

```sql
WITH s AS (
  SELECT Ano, uf, MIN(n_ano) AS n_silver, COUNT(DISTINCT n_ano) AS k, COUNT_IF(n_ano IS NULL) + (COUNT(*) - COUNT(DISTINCT Mes)) AS n_null
  FROM mirante_prd.silver.pbf_total_uf_mes GROUP BY Ano, uf
)
SELECT
  COUNT(*) AS n_pairs,
  COUNT_IF(s.n_silver IS NULL OR s.k > 1 OR s.n_null > 0 OR NOT (g.n_benef <=> s.n_silver)) AS n_mismatch
FROM mirante_prd.gold.pbf_estados_df g
LEFT JOIN s ON s.Ano = g.Ano AND s.uf = g.uf
```

## `recon_populacao` — PASS

| Campo | Valor |
|---|---|
| `n_pairs` | 351 |
| `n_mismatch` | 0 |

SQL:

```sql
WITH p AS (
  SELECT Ano, uf, MIN(populacao) AS pop_silver, COUNT(DISTINCT populacao) AS k, COUNT_IF(populacao IS NULL) + (COUNT(*) - 1) AS n_null
  FROM mirante_prd.silver.populacao_uf_ano GROUP BY Ano, uf
)
SELECT
  COUNT(*) AS n_pairs,
  COUNT_IF(p.pop_silver IS NULL OR p.k > 1 OR p.n_null > 0 OR NOT (g.populacao <=> p.pop_silver)) AS n_mismatch
FROM mirante_prd.gold.pbf_estados_df g
LEFT JOIN p ON p.Ano = g.Ano AND p.uf = g.uf
```

## `recon_deflator` — PASS

| Campo | Valor |
|---|---|
| `n_pairs` | 351 |
| `n_mismatch` | 0 |

SQL:

```sql
WITH d AS (
  SELECT Ano, MIN(deflator_to_2021) AS defl, COUNT(DISTINCT deflator_to_2021) AS k, COUNT_IF(deflator_to_2021 IS NULL) + (COUNT(*) - 1) AS n_null
  FROM mirante_prd.silver.ipca_deflators_2021 GROUP BY Ano
)
SELECT
  COUNT(*) AS n_pairs,
  COUNT_IF(
    d.defl IS NULL OR d.k > 1 OR d.n_null > 0
    OR g.valor_nominal IS NULL OR g.valor_2021 IS NULL
    OR ABS(g.valor_2021 - g.valor_nominal * d.defl) > 1e-9 * ABS(g.valor_nominal * d.defl)
  ) AS n_mismatch
FROM mirante_prd.gold.pbf_estados_df g
LEFT JOIN d ON d.Ano = g.Ano
```

## `ratios` — PASS

| Campo | Valor |
|---|---|
| `n_mismatch_perbenef` | 0 |
| `n_mismatch_percapita` | 0 |

SQL:

```sql
SELECT
  COUNT_IF((pbfPerBenef IS NULL) <> (valor_2021 * 1e9 / NULLIF(n_benef, 0) IS NULL)
           OR ABS(pbfPerBenef - valor_2021 * 1e9 / NULLIF(n_benef, 0))
              > 1e-6 * ABS(valor_2021 * 1e9 / NULLIF(n_benef, 0))) AS n_mismatch_perbenef,
  COUNT_IF((pbfPerCapita IS NULL) <> (valor_2021 * 1e9 / NULLIF(populacao, 0) IS NULL)
           OR ABS(pbfPerCapita - valor_2021 * 1e9 / NULLIF(populacao, 0))
              > 1e-6 * ABS(valor_2021 * 1e9 / NULLIF(populacao, 0))) AS n_mismatch_percapita
FROM mirante_prd.gold.pbf_estados_df
```

## Achados

- **`freshness`** (WARN): O gold tem 122 dias frente a generated_at (limite de 30). Confira se a construção do gold está em dia.
- **`silver_gold_coverage`** (WARN): 1 ano(s) existem na silver e não no gold. O mais recente é 2026, com 6 meses na silver. Isso some quando o gold for reconstruído com esse ano.
