"""Runner da auditoria de mirante_prd.gold.pbf_estados_df (somente leitura).

Lê checks.sql, roda cada consulta no warehouse do Databricks pela API de
statements (CLI `databricks api`) e grava results.json. Só stdlib.

CLI: python run_audit.py --out <results.json>
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

TABLE = "mirante_prd.gold.pbf_estados_df"
HOST = "https://dbc-cafe0a5f-07e3.cloud.databricks.com"
WAREHOUSE = "9e9a68644c51f277"
CHECKS = Path(__file__).with_name("checks.sql")
ENV = Path.home() / "mirante-dos-dados-br" / ".env.local"
TOKEN_NAMES = ("DATABRICKS_TOKEN_2", "DATABRICKS_TOKEN")
POLL_LIMIT_S = 900
EXPECTED_CHECKS = ("freshness", "nulls", "duplicates", "coverage", "silver_gold_coverage",
                   "recon_valor", "recon_n_benef", "recon_populacao", "recon_deflator", "ratios")

# Palavras que não cabem em uma consulta de leitura. REPLACE entra por
# segurança (CREATE OR REPLACE / REPLACE TABLE); a custa de rejeitar a
# função REPLACE(), que aqui é falha fechada, não erro silencioso.
_ESCRITA = {
    "INSERT", "UPDATE", "DELETE", "MERGE", "DROP", "CREATE", "ALTER", "TRUNCATE",
    "REPLACE", "OPTIMIZE", "VACUUM", "GRANT", "REVOKE", "COPY", "MSCK", "REFRESH",
    "ANALYZE", "RESTORE", "CACHE", "UNCACHE", "LOAD", "CALL", "EXECUTE", "COMMIT",
    "ROLLBACK",
}
_BLOCO = re.compile(r"^-- name: (\S+)[ \t]*$", re.M)
_INICIO_LEITURA = re.compile(r"\s*\(*\s*(SELECT|WITH)\b", re.I)


def parse_checks(texto: str) -> dict[str, str]:
    """Blocos `-- name: <id>` -> {id: sql}, sem o ';' final."""
    marcas = list(_BLOCO.finditer(texto))
    out: dict[str, str] = {}
    for i, m in enumerate(marcas):
        fim = marcas[i + 1].start() if i + 1 < len(marcas) else len(texto)
        sql = texto[m.end():fim].strip()
        if sql.endswith(";"):
            sql = sql[:-1].rstrip()
        if m.group(1) in out:
            raise ValueError(f"nome de checagem duplicado: {m.group(1)}")
        out[m.group(1)] = sql
    return out


def _sem_comentarios_nem_literais(sql: str) -> str:
    """Troca comentários e literais/identificadores por espaço, para a guarda ler só o código.

    Falha fechada: comentário ou aspas sem fechamento levantam ValueError.
    """
    out: list[str] = []
    i, n = 0, len(sql)
    while i < n:
        c = sql[i]
        if sql.startswith("--", i):
            fim = sql.find("\n", i)
            i = n if fim < 0 else fim
            out.append(" ")
        elif sql.startswith("/*", i):
            prof, i = 1, i + 2  # Spark aceita comentário de bloco aninhado
            while prof:
                if i >= n:
                    raise ValueError("comentário /* sem fechamento")
                if sql.startswith("/*", i):
                    prof, i = prof + 1, i + 2
                elif sql.startswith("*/", i):
                    prof, i = prof - 1, i + 2
                else:
                    i += 1
            out.append(" ")
        elif c in "'\"`":
            i += 1
            while True:
                if i >= n:
                    raise ValueError("literal ou identificador sem fechamento")
                if sql[i] == "\\" and c != "`":  # Spark: barra escapa dentro de literal
                    i += 2
                    continue
                if sql[i] == c:
                    if i + 1 < n and sql[i + 1] == c:  # aspa dobrada
                        i += 2
                        continue
                    break
                i += 1
            i += 1
            out.append(" ")
        else:
            out.append(c)
            i += 1
    return "".join(out)


_PENDENTE = {"UNION", "ALL", "INTERSECT", "EXCEPT", "MINUS", "DISTINCT", "FROM", "WHERE", "AND",
             "OR", "JOIN", "ON", "BY", "AS", "NOT", "BETWEEN", "IN", "WITH", "SELECT", "HAVING"}
_ANTES_SELECT = {"UNION", "ALL", "INTERSECT", "EXCEPT", "MINUS", "DISTINCT"}


def _estrutura(code: str) -> None:
    """Rejeita instrução incompleta, SELECT colado em outro e WITH sem SELECT final."""
    toks = re.findall(r"[A-Za-z_]\w*|[(),;]|[^\sA-Za-z_(),;]+", code)
    if toks[-1].upper() in _PENDENTE or toks[-1] in ",(":
        raise ValueError("instrução incompleta")
    prof, prev, final = 0, None, False
    for t in toks:
        if t == "(":
            prof += 1
        elif t == ")":
            prof -= 1
        elif t.upper() == "SELECT" and prof == 0:
            if prev is not None and prev.upper() not in _ANTES_SELECT and not (
                    prev == ")" and toks[0].upper() == "WITH"):
                raise ValueError("SELECT inesperado: instrução colada em outra")
            final = True
        prev = t
    if not final:
        raise ValueError("falta SELECT final")


def assert_read_only(sql: str) -> None:
    """Levanta ValueError se sql não for UMA instrução SELECT/WITH sem palavra de escrita."""
    code = _sem_comentarios_nem_literais(sql).strip()
    if code.endswith(";"):
        code = code[:-1].rstrip()
    if not code:
        raise ValueError("consulta vazia")
    if ";" in code:
        raise ValueError("mais de uma instrução na mesma consulta")
    if not _INICIO_LEITURA.match(code):
        raise ValueError("só SELECT/WITH é permitido")
    _estrutura(code)
    proibidas = sorted({p.upper() for p in re.findall(r"[A-Za-z_]\w*", code)} & _ESCRITA)
    if proibidas:
        raise ValueError(f"palavra de escrita proibida: {proibidas[0]}")


def coerce(tipo: str, valor):
    """Converte o valor (string da API JSON_ARRAY) pelo tipo da coluna; outros tipos ficam como vieram."""
    if valor is None:
        return None
    t = tipo.upper()
    if t in ("INT", "BIGINT", "LONG", "SHORT", "TINYINT"):
        return int(valor)
    if t in ("DOUBLE", "FLOAT") or t.startswith("DECIMAL"):
        return float(valor)
    return valor


def _redigir(obj, secrets):
    if isinstance(obj, str):
        for s in secrets:
            obj = obj.replace(s, "[REDIGIDO]")
        return obj
    if isinstance(obj, dict):
        return {_redigir(k, secrets): _redigir(v, secrets) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_redigir(v, secrets) for v in obj]
    return obj


def run_checks(texto: str, execute, generated_at: str, secrets=()) -> dict:
    """Roda cada checagem com a guarda antes; cada uma tem de devolver exatamente 1 linha."""
    secrets = [s for s in secrets if s]
    parsed = parse_checks(texto)
    if set(parsed) != set(EXPECTED_CHECKS):
        raise RuntimeError(f"checagens fora do contrato: faltam {sorted(set(EXPECTED_CHECKS) - set(parsed))}, "
                           f"sobram {sorted(set(parsed) - set(EXPECTED_CHECKS))}")
    checks = {}
    for nome, sql in parsed.items():
        assert_read_only(sql)
        linhas = execute(sql)
        if len(linhas) != 1:
            raise RuntimeError(f"{nome}: esperava 1 linha, veio {len(linhas)}")
        checks[nome] = {"sql": sql, "row": {k.lower(): v for k, v in linhas[0].items()}}
    return _redigir({"generated_at": generated_at, "table": TABLE, "checks": checks}, secrets)


def _token() -> str:
    """Token do ambiente ou do .env.local; nunca impresso, nunca em argv."""
    for nome in TOKEN_NAMES:
        if os.environ.get(nome):
            return os.environ[nome]
    if ENV.is_file():
        vals: dict[str, str] = {}
        for linha in ENV.read_text(encoding="utf-8").splitlines():
            chave, sep, valor = linha.partition("=")
            chave = chave.strip().removeprefix("export ").strip()
            if sep and chave in TOKEN_NAMES:
                vals.setdefault(chave, valor.strip().strip("'\""))
        for nome in TOKEN_NAMES:
            if vals.get(nome):
                return vals[nome]
    raise RuntimeError("token ausente: defina DATABRICKS_TOKEN_2 ou DATABRICKS_TOKEN")


def _redige(texto: str, token: str) -> str:
    return texto.replace(token, "<redigido>") if token else texto


def _cli_bin() -> str:
    local = Path.home() / "bin" / "databricks"
    if local.is_file():
        return str(local)
    achado = shutil.which("databricks")
    if not achado:
        raise RuntimeError("CLI databricks não encontrado")
    return achado


def _cli(token: str, *args: str):
    env = {**os.environ, "DATABRICKS_HOST": HOST, "DATABRICKS_TOKEN": token}
    p = subprocess.run([_cli_bin(), *args], capture_output=True, text=True, env=env, timeout=120)
    if p.returncode != 0:
        raise RuntimeError(_redige(p.stderr[-500:], token))
    return json.loads(p.stdout)


def _execute(sql: str, token: str) -> list[dict]:
    body = {"warehouse_id": WAREHOUSE, "statement": sql, "wait_timeout": "50s", "format": "JSON_ARRAY"}
    r = _cli(token, "api", "post", "/api/2.0/sql/statements", "--json", json.dumps(body))
    prazo = time.monotonic() + POLL_LIMIT_S
    while r["status"]["state"] in ("PENDING", "RUNNING"):
        if time.monotonic() > prazo:
            raise RuntimeError(f"statement {r['statement_id']} passou de {POLL_LIMIT_S}s")
        time.sleep(3)
        r = _cli(token, "api", "get", "/api/2.0/sql/statements/" + r["statement_id"])
    if r["status"]["state"] != "SUCCEEDED":
        raise RuntimeError(_redige(json.dumps(r["status"]), token))
    colunas = r["manifest"]["schema"]["columns"]
    cols = [c["name"].lower() for c in colunas]
    tipos = [c.get("type_name", "STRING") for c in colunas]
    return [{c: coerce(t, v) for c, t, v in zip(cols, tipos, linha)}
            for linha in r.get("result", {}).get("data_array", [])]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True, type=Path, help="caminho do results.json")
    args = ap.parse_args(argv)
    token = ""
    try:
        token = _token()
        agora = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        resultado = run_checks(CHECKS.read_text(encoding="utf-8"), lambda sql: _execute(sql, token), agora, secrets=[token])
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        print(f"erro: {_redige(str(e), token)}", file=sys.stderr)
        return 1
    args.out.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"ok: {len(resultado['checks'])} checagens -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
