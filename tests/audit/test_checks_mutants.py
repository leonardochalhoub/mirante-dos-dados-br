"""Eval da folha a-c2 (achados do juiz Codex): as checagens detectam defeitos plantados.

Cada tabela do catálogo é trocada por um VALUES sintético (só SELECT, roda no warehouse).
Controle limpo => 0 divergências; cada mutante => pelo menos 1.
"""
import re
from pathlib import Path

import pytest

import dbx

SQL = Path(__file__).resolve().parents[2] / "pipelines/audit/pbf_estados_df/checks.sql"
T = {
    "mirante_prd.gold.pbf_estados_df": [("Ano", "INT"), ("uf", "STRING"), ("n_benef", "BIGINT"), ("valor_nominal", "DOUBLE"), ("valor_2021", "DOUBLE"),
                                        ("populacao", "BIGINT"), ("pbfPerBenef", "DOUBLE"), ("pbfPerCapita", "DOUBLE"), ("_gold_built_ts", "TIMESTAMP")],
    "mirante_prd.silver.pbf_total_uf_mes": [("Ano", "INT"), ("Mes", "INT"), ("uf", "STRING"), ("mes_competencia", "INT"), ("n", "BIGINT"), ("n_ano", "BIGINT"),
                                            ("total_estado", "DECIMAL(38,2)"), ("_silver_built_ts", "TIMESTAMP")],
    "mirante_prd.silver.populacao_uf_ano": [("Ano", "INT"), ("uf", "STRING"), ("populacao", "BIGINT")],
    "mirante_prd.silver.ipca_deflators_2021": [("Ano", "INT"), ("deflator_to_2021", "DOUBLE")],
}
TS = "2026-01-01 00:00:00"


def gold(ano=2020, uf="AC", nb=10, vn=1.0, v21=2.0, pop=100, pb=2e9 / 10, pc=2e9 / 100):
    return dict(Ano=ano, uf=uf, n_benef=nb, valor_nominal=vn, valor_2021=v21, populacao=pop, pbfPerBenef=pb, pbfPerCapita=pc, _gold_built_ts=TS)


def silver(ano=2020, uf="AC", total=1e9, nano=10):
    return dict(Ano=ano, Mes=1, uf=uf, mes_competencia=ano * 100 + 1, n=1, n_ano=nano, total_estado=total, _silver_built_ts=TS)


def base():
    return {"mirante_prd.gold.pbf_estados_df": [gold()], "mirante_prd.silver.pbf_total_uf_mes": [silver()],
            "mirante_prd.silver.populacao_uf_ano": [dict(Ano=2020, uf="AC", populacao=100)],
            "mirante_prd.silver.ipca_deflators_2021": [dict(Ano=2020, deflator_to_2021=2.0)]}


def lit(v, typ):
    return f"CAST(NULL AS {typ})" if v is None else (f"CAST('{v}' AS {typ})" if typ in ("STRING", "TIMESTAMP") else f"CAST({v!r} AS {typ})")


def values(table, rows):
    cols = T[table]
    body = ", ".join("(" + ", ".join(lit(r[c], t) for c, t in cols) + ")" for r in rows)
    return f"(SELECT * FROM VALUES {body} AS v({', '.join(c for c, _ in cols)}))"


def checks():
    parts = re.split(r"^--\s*name:\s*(\w+)\s*$", SQL.read_text(), flags=re.M)
    return {parts[i]: parts[i + 1].strip().rstrip(";") for i in range(1, len(parts), 2)}


def run(name, data):
    sql = checks()[name]
    for t, rows in data.items():
        sql = sql.replace(t, values(t, rows))
    out = dbx.query(sql)
    assert len(out) == 1
    return out[0]


def mut(**subst):
    d = base()
    for k, f in subst.items():
        d[k] = f(d[k])
    return d


G, S, P, D = ("mirante_prd.gold.pbf_estados_df", "mirante_prd.silver.pbf_total_uf_mes", "mirante_prd.silver.populacao_uf_ano", "mirante_prd.silver.ipca_deflators_2021")


def test_controle_limpo_sem_divergencia():
    d = base()
    assert int(run("recon_valor", d)["n_mismatch"]) == 0
    assert int(run("recon_n_benef", d)["n_mismatch"]) == 0
    assert int(run("recon_populacao", d)["n_mismatch"]) == 0
    assert int(run("recon_deflator", d)["n_mismatch"]) == 0
    r = run("ratios", d)
    assert int(r["n_mismatch_perbenef"]) == 0 and int(r["n_mismatch_percapita"]) == 0


MUTANTES = [
    ("recon_valor", "n_mismatch", {G: [gold(vn=None)]}),
    ("recon_valor", "n_mismatch", {S: [silver(total=None)]}),
    ("recon_deflator", "n_mismatch", {G: [gold(v21=None)]}),
    ("recon_deflator", "n_mismatch", {G: [gold(vn=None)]}),
    ("recon_deflator", "n_mismatch", {D: [dict(Ano=2020, deflator_to_2021=2.0), dict(Ano=2020, deflator_to_2021=None)]}),
    ("recon_n_benef", "n_mismatch", {S: [silver(nano=10), silver(nano=None)]}),
    ("recon_populacao", "n_mismatch", {P: [dict(Ano=2020, uf="AC", populacao=100), dict(Ano=2020, uf="AC", populacao=None)]}),
    ("ratios", "n_mismatch_perbenef", {G: [gold(nb=0, pb=5.0)]}),
    ("ratios", "n_mismatch_perbenef", {G: [gold(pb=None)]}),
    ("ratios", "n_mismatch_percapita", {G: [gold(pop=0, pc=5.0)]}),
    ("ratios", "n_mismatch_percapita", {G: [gold(pc=None)]}),
]


@pytest.mark.parametrize("name,col,troca", MUTANTES, ids=[f"{m[0]}-{i}" for i, m in enumerate(MUTANTES)])
def test_mutante_detectado(name, col, troca):
    d = base()
    d.update(troca)
    assert int(run(name, d)[col]) >= 1


def test_coverage_chave_duplicada_nao_esconde_par_faltante():
    d = base()
    d[G] = [gold(), gold()]  # (2020, AC) duas vezes: 1 par distinto, 26 ausentes
    assert int(run("coverage", d)["missing_pairs"]) == 26


# --- ciclo d: chaves duplicadas nas tabelas silver (achado do juiz Codex no c2) ---
DUPS = [
    ("recon_populacao", "n_mismatch", {P: [dict(Ano=2020, uf="AC", populacao=100), dict(Ano=2020, uf="AC", populacao=100)]}),
    ("recon_deflator", "n_mismatch", {D: [dict(Ano=2020, deflator_to_2021=2.0), dict(Ano=2020, deflator_to_2021=2.0)]}),
    ("recon_valor", "n_mismatch", {S: [silver(total=1e9), silver(total=0)]}),  # mesmo (Ano, Mes, uf) repetido, total 0
    ("recon_n_benef", "n_mismatch", {S: [silver(), silver()]}),  # mesmo (Ano, Mes, uf) repetido
]


@pytest.mark.parametrize("name,col,troca", DUPS, ids=[f"dup-{m[0]}-{i}" for i, m in enumerate(DUPS)])
def test_chave_duplicada_na_silver_e_divergencia(name, col, troca):
    d = base()
    d.update(troca)
    assert int(run(name, d)[col]) >= 1
