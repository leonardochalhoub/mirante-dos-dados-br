"""Eval da folha b-c2 (achados do juiz Codex no runner): guarda mais estrita, tipos, completude e segredo."""
import json
from pathlib import Path

import pytest

from test_run_audit import CHECKS, NAMES, mod


@pytest.mark.parametrize("sql", [
    "SELECT 1 /* /* */ ' */; DELETE FROM t -- '",              # comentário aninhado escondendo escrita
    "SELECT 1 -- ok\n; DROP TABLE t",
    "SELECT 1 /* /* */ */ ; DROP TABLE t",                     # escrita depois de comentário aninhado fechado
    "SHOW TABLES; DROP TABLE t",
    "DESCRIBE t; DELETE FROM t",
    "SELECT 1 /* x */ DELETE FROM t",                           # escrita sem ponto e vírgula
])
def test_guarda_mais_estrita(sql):
    with pytest.raises(ValueError):
        mod().assert_read_only(sql)


def test_guarda_continua_aceitando_o_checks_sql_real():
    m = mod()
    for sql in m.parse_checks(CHECKS.read_text()).values():
        m.assert_read_only(sql)


@pytest.mark.parametrize("tipo,valor,esperado", [
    ("BIGINT", "351", 351), ("INT", "13", 13), ("LONG", "7", 7), ("DOUBLE", "4.76837158203125E-7", 4.76837158203125e-07),
    ("DECIMAL(38,2)", "10.50", 10.5), ("STRING", "AC", "AC"), ("TIMESTAMP", "2026-08-20T14:36:27.718Z", "2026-08-20T14:36:27.718Z"),
    ("BIGINT", None, None),
])
def test_coerce_usa_o_tipo_da_coluna(tipo, valor, esperado):
    got = mod().coerce(tipo, valor)
    assert got == esperado and type(got) is type(esperado)


def test_run_checks_exige_as_dez_checagens():
    m = mod()
    with pytest.raises(RuntimeError):
        m.run_checks("", lambda s: [{"x": 1}], generated_at="x")
    parcial = "\n".join(f"-- name: {n}\nSELECT 1 AS x;" for n in NAMES[:-1])
    with pytest.raises(RuntimeError):
        m.run_checks(parcial, lambda s: [{"x": 1}], generated_at="x")


def test_redact_remove_segredo_de_linhas_e_sql():
    m = mod()
    token = "dapiSEGREDO1234567890"
    out = m.run_checks(CHECKS.read_text(), lambda s: [{"x": token}], generated_at="x", secrets=[token])
    assert token not in json.dumps(out)
    assert token[:8] not in json.dumps(out) or "[REDIGIDO]" in json.dumps(out)


# --- ciclo d: desenho da guarda = propriedade de segurança (sem parser SQL); sintaxe quebrada é problema do servidor ---
@pytest.mark.parametrize("sql", ["SHOW TABLES", "DESCRIBE mirante_prd.gold.pbf_estados_df", "describe table t", "SHOW SCHEMAS IN mirante_prd;",
                                 "SELECT 1 /* outer /* inner */ outer */", "SELECT 'DELETE' AS palavra, 1 -- DROP TABLE t",
                                 "SELECT 1 +", "SELECT COUNT(*) FROM t WHERE id ="])  # incompleto: o warehouse recusa, não é escrita
def test_guarda_aceita_leitura_mesmo_mal_formada(sql):
    mod().assert_read_only(sql)


def test_coerce_smallint():
    got = mod().coerce("SMALLINT", "42")
    assert got == 42 and type(got) is int


def test_redacao_vale_para_nome_de_coluna_em_qualquer_caixa():
    m = mod()
    token = "dapiSegredoMISTO99"
    out = m.run_checks(CHECKS.read_text(), lambda s: [{token: 1}], generated_at="x", secrets=[token])
    assert token.lower() not in json.dumps(out).lower()
