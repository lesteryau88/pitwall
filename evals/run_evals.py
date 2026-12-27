"""Run every eval question through the agent and report pass rate, tool calls, tokens and cost.

Usage:  python evals/run_evals.py            (needs ANTHROPIC_API_KEY and data/f1.db)
Writes: evals/results.csv  (commit this, and put the summary in the README)
"""

import csv
import os
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dotenv import load_dotenv  # noqa: E402
from pitwall.agent import DEFAULT_MODEL, ask  # noqa: E402

load_dotenv()

# TODO: set these from the current pricing page for the model you use (USD per million tokens).
PRICE_IN_PER_M = 2.0
PRICE_OUT_PER_M = 10.0


def has_word(answer: str, word: str) -> bool:
    """True if word appears on its own, not inside a longer word or number."""
    return re.search(rf"\b{re.escape(word.lower())}\b", answer) is not None


def passed(answer: str, expected: list) -> bool:
    a = answer.lower().replace("\u2019", "'")   # curly apostrophe -> straight
    a = re.sub(r"(?<=\d),(?=\d)", "", a)        # 1,169 -> 1169
    for item in expected:
        options = item if isinstance(item, list) else [item]
        if not any(has_word(a, str(o)) for o in options):
            return False
    return True


def main():
    db = os.getenv("PITWALL_DB", "data/f1.db")
    questions = yaml.safe_load(Path("evals/questions.yaml").read_text())
    rows, n_pass = [], 0
    for q in questions:
        r = ask(q["question"], db)
        ok = passed(r.answer, q["expected"])
        n_pass += ok
        cost = r.input_tokens / 1e6 * PRICE_IN_PER_M + \
            r.output_tokens / 1e6 * PRICE_OUT_PER_M
        rows.append({
            "id": q["id"], "pass": ok, "tool_calls": len(r.tool_calls),
            "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
            "cost_usd": round(cost, 5), "answer": r.answer.replace("\n", " ")[:300],
        })
        print(
            f"{q['id']}: {'PASS' if ok else 'FAIL'}  ({len(r.tool_calls)} tool calls)")
    with open("evals/results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    total_cost = sum(r["cost_usd"] for r in rows)
    print(f"\nModel: {DEFAULT_MODEL}")
    print(f"Passed {n_pass}/{len(rows)}  |  total cost ${total_cost:.4f}")


if __name__ == "__main__":
    main()
