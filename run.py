"""Ask Pit Wall a question from the project folder.

Usage:  python run.py "Which driver has the most race wins?"
        python run.py --verbose "..."   (also prints each tool call's input)
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from dotenv import load_dotenv  # noqa: E402

load_dotenv()

from pitwall.agent import ask  # noqa: E402

args = sys.argv[1:]
verbose = "--verbose" in args or "-v" in args
question = " ".join(a for a in args if a not in ("--verbose", "-v")) or "How many races are in the database?"
result = ask(question, os.getenv("PITWALL_DB", "data/f1.db"))
print(result.answer)

if verbose:
    print("\n--- tool calls, in order ---")
    for i, (name, tool_input) in enumerate(result.tool_calls, start=1):
        print(f"\n{i}. {name}")
        if "query" in tool_input:
            print(tool_input["query"])
        elif tool_input:
            print(f"   {tool_input}")
print(f"\n[{len(result.tool_calls)} tool calls: {[name for name, _ in result.tool_calls]}]")
print(f"[{result.input_tokens} input tokens, {result.output_tokens} output tokens]")
