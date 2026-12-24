#!/usr/bin/env python3
"""PreToolUse hook: nenhum agente destrói dados. Ver .claude/rules/limites.md.

Barreira por padrão de texto: pega o comando direto, não pega SQL escondido em
arquivo ou montado em runtime. Upgrade: principal próprio para agentes, sem
ownership/MODIFY no Unity Catalog.
"""
import json
import re
import sys

DESTRUCTIVE = re.compile(
    r"\bDROP\s+(?:(?:MATERIALIZED|STREAMING|EXTERNAL|MANAGED)\s+)?"
    r"(?:TABLE|SCHEMA|DATABASE|CATALOG|VOLUME|VIEW|COLUMNS?)\b"
    r"|\bTRUNCATE\s+TABLE\b"
    r"|\bDELETE\s+FROM\b"
    r"|\bCREATE\s+OR\s+REPLACE\s+TABLE\b"
    r"|\bINSERT\s+OVERWRITE\b"
    r"|\bVACUUM\s+[\w`]"
    r"|dbutils\.fs\.rm"
    r"|\bdatabricks\s+(?:\S+\s+)*?(?:delete|rm|destroy)\b"
    r"|(?:-X\s*|--request[\s=]+)DELETE\b[^|;&]*/api/"
    r"|/api/\S*/delete\b"
    r"|force_reconvert\W+true",
    re.IGNORECASE,
)

REASON = (
    "BLOQUEADO (guardrail Mirante): operação destrutiva ({hit!r}). Não contorne. "
    "Pare e chame o usuário: explique o objeto afetado, o motivo, o impacto, como "
    "reverter e o comando exato. Quem executa é o usuário (Human in the Loop). "
    "Se era só busca de texto no repo, use as ferramentas Grep/Read."
)


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def main():
    try:
        tool_input = json.load(sys.stdin)["tool_input"]
    except Exception:  # entrada ilegível: falha fechada (exit 2 bloqueia)
        print("guardrail: entrada do hook ilegível", file=sys.stderr)
        sys.exit(2)
    for text in strings(tool_input):
        # comentários SQL no meio da instrução não escondem o comando
        match = DESTRUCTIVE.search(re.sub(r"/\*.*?\*/", " ", text, flags=re.DOTALL))
        if match:
            print(REASON.format(hit=match.group(0)), file=sys.stderr)
            sys.exit(2)


if __name__ == "__main__":
    main()
