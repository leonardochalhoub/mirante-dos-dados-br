"""Eval da folha a: pipelines/audit/pbf_estados_df/checks.sql contra o oráculo (consultas rodam de verdade, só leitura)."""
import json, re
from pathlib import Path

import pytest

import dbx

ROOT = Path(__file__).resolve().parents[2]
SQL = ROOT / "pipelines/audit/pbf_estados_df/checks.sql"
ORACLE = json.loads((Path(__file__).parent / "oracle.json").read_text())
NAMES = [k for k in ORACLE if not k.startswith("_")]
FORBIDDEN = re.compile(r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|GRANT|REVOKE|OPTIMIZE|VACUUM|COPY|RUN)\b", re.I)


def blocks():
    parts = re.split(r"^--\s*name:\s*(\w+)\s*$", SQL.read_text(), flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def test_names_and_read_only():
    b = blocks()
    assert sorted(b) == sorted(NAMES)
    for name, sql in b.items():
        body = re.sub(r"--.*", "", sql)
        assert re.match(r"^\s*(SELECT|WITH)\b", body, re.I), name
        assert not FORBIDDEN.search(body), name
        assert body.count(";") == 1 and body.rstrip().endswith(";"), name


@pytest.fixture(scope="module")
def results():
    return {n: dbx.query(s.rstrip().rstrip(";")) for n, s in blocks().items()}


@pytest.mark.parametrize("name", NAMES)
def test_check_matches_oracle(name, results):
    rows = results[name]
    assert len(rows) == 1, f"{name}: espera 1 linha"
    got, want = rows[0], ORACLE[name]
    assert set(want) <= set(got), f"{name}: faltam colunas {set(want) - set(got)}"
    for col, w in want.items():
        g = got[col]
        if isinstance(w, str):
            assert str(g).startswith(w), (name, col, g)
        else:
            assert float(g) == float(w), (name, col, g, w)


def test_recon_valor_tolerance(results):
    assert float(results["recon_valor"][0]["max_abs_diff_rs"]) < 1.0
