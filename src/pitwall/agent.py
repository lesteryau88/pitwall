"""The agent loop: send the question, run the tools Claude asks for, repeat.

This uses the plain Messages API with tool use (no framework), so every step
is visible and easy to explain in an interview.
"""

import os
from dataclasses import dataclass, field

from .tools import TOOL_SPECS, call_tool, connect_read_only

DEFAULT_MODEL = os.getenv("PITWALL_MODEL", "claude-sonnet-5-5")
MAX_TOOL_CALLS = 8  # stops the agent from looping forever
FINAL_TURN_PROMPT = (
    "You have used all your tool calls. Answer now with what you have found so far. "
    "If you are not sure, say what is uncertain."
)

SYSTEM_PROMPT = f"""You answer Formula 1 questions using a SQLite database.
Steps: list the tables, describe the ones you need, then run SELECT queries.
You have at most {MAX_TOOL_CALLS} tool calls. Run your main query early, then use any calls left to check it.
Check that your result actually answers the question before you reply.
In your final answer, give the answer in one or two sentences, then the SQL you used.
If the data cannot answer the question, say so plainly instead of guessing."""


@dataclass
class AgentResult:
    answer: str
    # (tool name, input) pairs, in order
    tool_calls: list = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    stopped_early: bool = False


def ask(question: str, db_path: str, client=None, model: str = DEFAULT_MODEL) -> AgentResult:
    """Answer one question. Pass a fake `client` in tests; a real one is created otherwise."""
    if client is None:
        import anthropic  # imported here so tests run without the package or an API key
        from dotenv import load_dotenv

        load_dotenv()  # copies the settings in .env (your API key) into the environment
        client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from the environment

    conn = connect_read_only(db_path)
    messages = [{"role": "user", "content": question}]
    result = AgentResult(answer="")

    try:
        while True:
            response = client.messages.create(
                model=model,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                tools=TOOL_SPECS,
                messages=messages,
            )
            result.input_tokens += response.usage.input_tokens
            result.output_tokens += response.usage.output_tokens

            if response.stop_reason != "tool_use":
                result.answer = "".join(
                    b.text for b in response.content if b.type == "text")
                return result

            # Claude asked for one or more tools: run each and send the results back.
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                result.tool_calls.append((block.name, block.input))
                output = call_tool(conn, block.name, block.input)
                tool_results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": output}
                )
            messages.append({"role": "user", "content": tool_results})

            if len(result.tool_calls) >= MAX_TOOL_CALLS:
                # Out of tool calls: give Claude one last turn to answer, with no tools allowed.
                tool_results.append(
                    {"type": "text", "text": FINAL_TURN_PROMPT})
                final = client.messages.create(
                    model=model,
                    max_tokens=1024,
                    system=SYSTEM_PROMPT,
                    tools=TOOL_SPECS,
                    tool_choice={"type": "none"},
                    messages=messages,
                )
                result.input_tokens += final.usage.input_tokens
                result.output_tokens += final.usage.output_tokens
                text = "".join(
                    b.text for b in final.content if b.type == "text")
                result.answer = text or "Stopped: too many tool calls without a final answer."
                result.stopped_early = True
                return result
    finally:
        conn.close()


if __name__ == "__main__":
    import sys

    q = " ".join(sys.argv[1:]) or "How many races are in the database?"
    r = ask(q, os.getenv("PITWALL_DB", "data/f1.db"))
    print(r.answer)
    print(f"\n[{len(r.tool_calls)} tool calls, {r.input_tokens} in / {r.output_tokens} out tokens]")
