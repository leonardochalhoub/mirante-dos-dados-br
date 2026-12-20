"""Executa SELECT no warehouse do Databricks (só leitura). Suporte dos evals; token do .env.local, nunca impresso."""
import json, re, subprocess, time
from pathlib import Path

HOST = "https://dbc-cafe0a5f-07e3.cloud.databricks.com"
WAREHOUSE = "9e9a68644c51f277"
ENV = Path.home() / "mirante-dos-dados-br" / ".env.local"
CLI = str(Path.home() / "bin" / "databricks")


def _env():
    import os
    tok = next(l.split("=", 1)[1].strip().strip("'\"") for l in ENV.read_text().splitlines() if l.startswith("DATABRICKS_TOKEN_2="))
    return {**os.environ, "DATABRICKS_HOST": HOST, "DATABRICKS_TOKEN": tok}


def _cli(*args):
    out = subprocess.run([CLI, *args], capture_output=True, text=True, env=_env()).stdout
    return json.loads(out)


def query(sql: str) -> list[dict]:
    if not re.match(r"^\s*(SELECT|WITH)\b", sql, re.I):
        raise ValueError("somente leitura")
    r = _cli("api", "post", "/api/2.0/sql/statements", "--json", json.dumps({"warehouse_id": WAREHOUSE, "statement": sql, "wait_timeout": "50s", "format": "JSON_ARRAY"}))
    while r["status"]["state"] in ("PENDING", "RUNNING"):
        time.sleep(3)
        r = _cli("api", "get", "/api/2.0/sql/statements/" + r["statement_id"])
    if r["status"]["state"] != "SUCCEEDED":
        raise RuntimeError(json.dumps(r["status"]))
    cols = [c["name"].lower() for c in r["manifest"]["schema"]["columns"]]
    return [dict(zip(cols, row)) for row in r.get("result", {}).get("data_array", [])]
