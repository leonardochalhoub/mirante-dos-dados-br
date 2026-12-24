import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parent.parent / ".claude/hooks/block_destructive.py"


def run(tool_input):
    payload = json.dumps({"tool_input": tool_input})
    return subprocess.run([sys.executable, str(HOOK)], input=payload, text=True, capture_output=True).returncode


@pytest.mark.parametrize("text", [
    "DROP TABLE mirante_prd.gold.x",
    "drop  table if exists x",
    "DROP /* x */ TABLE x",
    "DROP SCHEMA s CASCADE",
    "TRUNCATE TABLE x",
    "DELETE FROM x",
    "databricks tables delete mirante_prd.gold.x",
    "databricks fs rm -r dbfs:/Volumes/x",
    "databricks bundle destroy",
    "curl -X DELETE https://h/api/2.1/unity-catalog/tables/a.b.c",
    "databricks jobs run-now 1 --json '{\"force_reconvert\": \"true\"}'",
])
def test_blocks(text):
    assert run({"command": text}) == 2


@pytest.mark.parametrize("text", [
    "SELECT * FROM mirante_prd.gold.pbf_estados_df",
    "df.drop('_gold_built_ts')",
    "databricks jobs list",
    "git status",
])
def test_allows(text):
    assert run({"command": text}) == 0
