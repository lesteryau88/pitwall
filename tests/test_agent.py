"""Agent-loop tests with a fake Claude client: no API key, no network, no cost."""

from types import SimpleNamespace as NS

from pitwall.agent import MAX_TOOL_CALLS, ask


def text(t):
    return NS(type="text", text=t)


def tool(name, inp, id="t1"):
    return NS(type="tool_use", name=name, input=inp, id=id)


def reply(content, stop):
    return NS(content=content, stop_reason=stop, usage=NS(input_tokens=10, output_tokens=5))


class FakeClient:
    """Returns scripted responses in order and records what it was sent."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


def test_answers_after_running_sql(db_path):
    client = FakeClient([
        reply([tool("run_sql", {
              "query": "SELECT COUNT(*) FROM results WHERE position = 1"})], "tool_use"),
        reply([text("There are 3 wins.")], "end_turn"),
    ])
    r = ask("How many wins?", db_path, client=client)
    assert r.answer == "There are 3 wins."
    assert r.tool_calls == [
        ("run_sql", {"query": "SELECT COUNT(*) FROM results WHERE position = 1"})]
    # The real SQL result was sent back to the model as a tool_result.
    sent = client.calls[1]["messages"][-1]["content"][0]
    assert sent["type"] == "tool_result" and "3" in sent["content"]


def test_unsafe_sql_is_refused_not_run(db_path):
    client = FakeClient([
        reply([tool("run_sql", {"query": "DROP TABLE drivers"})], "tool_use"),
        reply([text("I can only read data.")], "end_turn"),
    ])
    ask("Delete everything", db_path, client=client)
    sent = client.calls[1]["messages"][-1]["content"][0]["content"]
    assert sent.startswith("Error")


def test_stops_after_too_many_tool_calls(db_path):
    looping = [reply([tool("list_tables", {}, id=f"t{i}")], "tool_use")
               for i in range(MAX_TOOL_CALLS + 2)]
    r = ask("Loop forever", db_path, client=FakeClient(looping))
    assert r.stopped_early
    assert len(r.tool_calls) == MAX_TOOL_CALLS


def test_counts_tokens(db_path):
    client = FakeClient([
        reply([tool("list_tables", {})], "tool_use"),
        reply([text("done")], "end_turn"),
    ])
    r = ask("q", db_path, client=client)
    assert (r.input_tokens, r.output_tokens) == (20, 10)


def test_gives_final_answer_when_cap_is_hit(db_path):
    looping = [reply([tool("list_tables", {}, id=f"t{i}")], "tool_use")
               for i in range(MAX_TOOL_CALLS)]
    client = FakeClient(
        looping + [reply([text("Best answer so far.")], "end_turn")])
    r = ask("Hard question", db_path, client=client)
    assert r.answer == "Best answer so far."
    assert r.stopped_early
    assert client.calls[-1]["tool_choice"] == {"type": "none"}
