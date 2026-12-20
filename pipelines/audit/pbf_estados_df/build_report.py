"""Gera o relatório Markdown (pt-BR) da auditoria a partir do results.json do runner.

Só stdlib. Falha (exit != 0, sem criar o arquivo) se faltar alguma checagem.

CLI: python build_report.py --results <results.json> --out <relatorio.md>
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

CHECKS = ("freshness", "nulls", "duplicates", "coverage", "silver_gold_coverage",
          "recon_valor", "recon_n_benef", "recon_populacao", "recon_deflator", "ratios")
FRESH_MAX_DIAS = 30


def _ts(s):
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _carrega(path):
    dados = json.loads(path.read_text(encoding="utf-8"))
    checks = dados.get("checks", {})
    faltam = [n for n in CHECKS if "row" not in checks.get(n, {}) or "sql" not in checks.get(n, {})]
    if faltam or "generated_at" not in dados:
        raise SystemExit(f"results.json incompleto; faltam: {', '.join(faltam) or 'generated_at'}")
    return dados


def _ruins(nome, row):
    """Contadores que, acima de zero, reprovam a checagem."""
    if nome == "nulls":
        return [k for k, v in row.items() if k.startswith("null_") and v > 0]
    if nome == "ratios":
        return [k for k, v in row.items() if k.startswith("n_mismatch_") and v > 0]
    campo = {"duplicates": "dup_keys", "coverage": "missing_pairs"}.get(nome)
    if campo is None and nome.startswith("recon_"):
        campo = "n_mismatch"
    return [campo] if campo and row[campo] > 0 else []


def _freshness(row, gerado):
    idade = (gerado - _ts(row["gold_built_ts"])).days
    resumo = f"gold com {idade} dias frente a generated_at"
    if idade > FRESH_MAX_DIAS:
        return "WARN", resumo, (f"O gold tem {idade} dias frente a generated_at "
                                f"(limite de {FRESH_MAX_DIAS}). Confira se a construção do gold está em dia.")
    return "PASS", resumo, None


def _silver_gold(row):
    n, ano, meses = row["anos_only_in_silver"], row["max_ano_only_in_silver"], row["meses_silver_nesse_ano"]
    if n > 0:
        return "WARN", f"{n} ano(s) só na silver", (
            f"{n} ano(s) existem na silver e não no gold. O mais recente é {ano}, "
            f"com {meses} meses na silver. Isso some quando o gold for reconstruído com esse ano.")
    return "PASS", "todos os anos da silver estão no gold", None


def _avalia(nome, row, gerado):
    """Devolve (status, resumo, achado) de uma checagem."""
    if nome == "freshness":
        return _freshness(row, gerado)
    if nome == "silver_gold_coverage":
        return _silver_gold(row)
    ruins = _ruins(nome, row)
    if ruins:
        return "FAIL", f"{', '.join(ruins)} > 0", (
            f"Contadores acima de zero: {', '.join(f'`{k}` = {row[k]}' for k in ruins)}. "
            "A checagem reprova: investigue antes de usar a tabela.")
    return "PASS", "dentro da regra", None


def _render(dados):
    gerado = _ts(dados["generated_at"])
    resultados = {n: _avalia(n, dados["checks"][n]["row"], gerado) for n in CHECKS}
    linhas = [
        f"# Relatório da auditoria — `{dados.get('table', '')}`",
        "",
        f"Data da geração: {gerado:%Y-%m-%d}",
        "",
        "## Resumo",
        "",
        "| Checagem | Status | Resumo |",
        "|---|---|---|",
    ]
    linhas += [f"| `{n}` | {st} | {res} |" for n, (st, res, _) in resultados.items()]
    for n in CHECKS:
        bloco = dados["checks"][n]
        linhas += ["", f"## `{n}` — {resultados[n][0]}", "", "| Campo | Valor |", "|---|---|"]
        linhas += [f"| `{k}` | {v} |" for k, v in bloco["row"].items()]
        linhas += ["", "SQL:", "", "```sql", bloco["sql"], "```"]
    achados = [(n, a) for n, (_, _, a) in resultados.items() if a]
    linhas += ["", "## Achados", ""]
    linhas += [f"- **`{n}`** ({resultados[n][0]}): {a}" for n, a in achados] or ["Nenhum WARN ou FAIL."]
    return "\n".join(linhas) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--results", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args(argv)
    dados = _carrega(args.results)
    args.out.write_text(_render(dados), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
