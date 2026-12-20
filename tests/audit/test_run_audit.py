"""Eval da folha b: pipelines/audit/pbf_estados_df/run_audit.py (runner somente leitura)."""
import importlib.util, json, subprocess, sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "pipelines/audit/pbf_estados_df/run_audit.py"
CHECKS = ROOT / "pipelines/audit/pbf_estados_df/checks.sql"
ORACLE = json.loads((Path(__file__).parent / "oracle.json").read_text())
NAMES = [k for k in ORACLE if not k.startswith("_")]


def mod():
    spec = importlib.util.spec_from_file_location("run_audit", RUNNER)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_parse_checks_devolve_os_nomes_do_contrato():
    m = mod()
    parsed = m.parse_checks(CHECKS.read_text())
    assert sorted(parsed) == sorted(NAMES)
    assert all(s.strip().upper().startswith(("SELECT", "WITH")) for s in parsed.values())


@pytest.mark.parametrize("sql", ["DROP TABLE mirante_prd.gold.x", "INSERT INTO t VALUES (1)", "SELECT 1; DELETE FROM t",
                                 "-- oi\nUPDATE t SET a=1", "WITH a AS (SELECT 1) MERGE INTO t USING a ON 1=1 WHEN MATCHED THEN DELETE",
                                 "CREATE TABLE t AS SELECT 1", "SELECT 1 /* x */; SELECT 2", "OPTIMIZE t", "  \n"])
def test_guarda_recusa_escrita_e_multiplas_instrucoes(sql):
    with pytest.raises(ValueError):
        mod().assert_read_only(sql)


@pytest.mark.parametrize("sql", ["SELECT 1", "  WITH a AS (SELECT 1 AS x) SELECT x FROM a", "select 1;", "SELECT 'drop' AS palavra"])
def test_guarda_aceita_leitura(sql):
    mod().assert_read_only(sql)


def test_run_checks_com_executor_falso_e_sem_segredo():
    m = mod()
    chamadas = []

    def fake(sql):
        chamadas.append(sql)
        return [{"x": 1}]

    out = m.run_checks(CHECKS.read_text(), fake, generated_at="2026-12-20T00:00:00Z")
    assert out["generated_at"] == "2026-12-20T00:00:00Z"
    assert sorted(out["checks"]) == sorted(NAMES)
    assert len(chamadas) == len(NAMES)
    for name, c in out["checks"].items():
        assert c["row"] == {"x": 1} and c["sql"].strip().upper().startswith(("SELECT", "WITH"))
    assert "dapi" not in json.dumps(out).lower()


def test_executor_recusa_linha_a_mais():
    m = mod()
    with pytest.raises(RuntimeError):
        m.run_checks(CHECKS.read_text(), lambda sql: [{"a": 1}, {"a": 2}], generated_at="x")


def test_cli_real_grava_json_igual_ao_oraculo(tmp_path):
    out = tmp_path / "results.json"
    r = subprocess.run([sys.executable, str(RUNNER), "--out", str(out)], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr[-500:]
    assert "dapi" not in (r.stdout + r.stderr).lower()
    data = json.loads(out.read_text())
    assert data["table"] == "mirante_prd.gold.pbf_estados_df" and data["generated_at"]
    for name, want in ORACLE.items():
        if name.startswith("_"):
            continue
        row = {k.lower(): v for k, v in data["checks"][name]["row"].items()}
        for col, w in want.items():
            assert (str(row[col]).startswith(w) if isinstance(w, str) else float(row[col]) == float(w)), (name, col)
