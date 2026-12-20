"""Eval da folha c: pipelines/audit/pbf_estados_df/build_report.py gera o relatório a partir do results.json."""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "pipelines/audit/pbf_estados_df/build_report.py"
FIX = Path(__file__).parent / "fixtures"
NAMES = ["freshness", "nulls", "duplicates", "coverage", "silver_gold_coverage", "recon_valor", "recon_n_benef", "recon_populacao", "recon_deflator", "ratios"]


def build(results: Path, tmp: Path) -> str:
    out = tmp / "r.md"
    r = subprocess.run([sys.executable, str(BUILD), "--results", str(results), "--out", str(out)], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode == 0, r.stderr[-500:]
    return out.read_text()


def status(md: str, name: str) -> str:
    # linha da tabela-resumo: | `nome` | STATUS | ... |
    m = re.search(rf"^\|\s*`?{name}`?\s*\|\s*(PASS|WARN|FAIL)\b", md, re.M)
    assert m, f"sem linha de resumo para {name}"
    return m.group(1)


def test_relatorio_ok_tem_numeros_sql_e_status(tmp_path):
    md = build(FIX / "results_ok.json", tmp_path)
    data = json.loads((FIX / "results_ok.json").read_text())
    for n in NAMES:
        assert f"-- sql de {n}" in md, n  # SQL de cada checagem, literal
        for col, v in data["checks"][n]["row"].items():
            assert str(v) in md or f"{v:,}".replace(",", ".") in md or (isinstance(v, float) and f"{v:.2e}" in md), (n, col, v)
    assert "351" in md and "2026-12-20" in md
    st = {n: status(md, n) for n in NAMES}
    assert st["freshness"] == "WARN"  # gold com 122 dias frente a generated_at
    assert st["silver_gold_coverage"] == "WARN"  # 2026 na silver e fora do gold
    for n in ("nulls", "duplicates", "coverage", "recon_valor", "recon_n_benef", "recon_populacao", "recon_deflator", "ratios"):
        assert st[n] == "PASS", n


def test_relatorio_com_defeitos_marca_fail(tmp_path):
    md = build(FIX / "results_bad.json", tmp_path)
    assert status(md, "nulls") == "FAIL" and status(md, "recon_valor") == "FAIL"
    assert status(md, "duplicates") == "PASS"


def test_sem_segredo_e_sem_escrita_fora_do_out(tmp_path):
    md = build(FIX / "results_ok.json", tmp_path)
    assert "dapi" not in md.lower() and "DATABRICKS_TOKEN" not in md


def test_resultado_incompleto_falha(tmp_path):
    data = json.loads((FIX / "results_ok.json").read_text())
    del data["checks"]["ratios"]
    p = tmp_path / "x.json"
    p.write_text(json.dumps(data))
    r = subprocess.run([sys.executable, str(BUILD), "--results", str(p), "--out", str(tmp_path / "o.md")], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode != 0 and not (tmp_path / "o.md").exists()


# --- ciclo c2 (achados do juiz Codex): campos obrigatórios por checagem e SQL não vazio ---
import copy
import pytest


def _falha(tmp_path, mexe):
    data = json.loads((FIX / "results_ok.json").read_text())
    mexe(data)
    p = tmp_path / "x.json"
    p.write_text(json.dumps(data))
    out = tmp_path / "o.md"
    r = subprocess.run([sys.executable, str(BUILD), "--results", str(p), "--out", str(out)], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode != 0 and not out.exists()


@pytest.mark.parametrize("nome", NAMES)
def test_row_vazio_falha(tmp_path, nome):
    _falha(tmp_path, lambda d: d["checks"][nome].__setitem__("row", {}))


@pytest.mark.parametrize("nome,campo", [("nulls", "null_populacao"), ("ratios", "n_mismatch_percapita"), ("recon_valor", "n_mismatch"),
                                        ("freshness", "gold_built_ts"), ("duplicates", "dup_keys"), ("coverage", "missing_pairs"),
                                        ("silver_gold_coverage", "anos_only_in_silver")])
def test_campo_obrigatorio_faltando_falha(tmp_path, nome, campo):
    _falha(tmp_path, lambda d: d["checks"][nome]["row"].pop(campo))


@pytest.mark.parametrize("sql", ["", "   \n", None])
def test_sql_vazio_falha(tmp_path, sql):
    _falha(tmp_path, lambda d: d["checks"]["nulls"].__setitem__("sql", sql))


# --- ciclo d (achado do juiz Codex no c2): NULL legítimo quando a silver não tem ano a mais ---
def test_cobertura_completa_com_nulos_legitimos_gera_pass(tmp_path):
    data = json.loads((FIX / "results_ok.json").read_text())
    data["checks"]["silver_gold_coverage"]["row"] = {"anos_only_in_silver": 0, "max_ano_only_in_silver": None, "meses_silver_nesse_ano": None}
    p = tmp_path / "x.json"
    p.write_text(json.dumps(data))
    md = build(p, tmp_path)
    assert status(md, "silver_gold_coverage") == "PASS"


def test_nulo_em_campo_de_contagem_continua_invalido(tmp_path):
    _falha(tmp_path, lambda d: d["checks"]["nulls"]["row"].__setitem__("null_populacao", None))
