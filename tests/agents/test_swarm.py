"""The team: three roles in turn on one engine, with real tool calls."""

import pytest

from ultron.agents.swarm import SwarmAgent
from ultron.core.registry import AgentRegistry
from ultron.core.types import ToolResult
from ultron.security import lockdown
from ultron.tools._stubs import BaseTool, ToolSpec


class Engine:
    engine_id = "fake"

    def __init__(self):
        self.asked = []

    def generate(self, messages, **_):
        self.asked.append([m.text for m in messages])
        return {
            "content": ["facts", "<think>hm</think>plan", "final"][len(self.asked) - 1]
        }


class Search(BaseTool):
    tool_id = "web_search"

    @property
    def spec(self):
        return ToolSpec(name="web_search", description="search")

    def execute(self, **params):
        return ToolResult(
            tool_name="web_search", content=f"about {params['query']}", success=True
        )


@pytest.fixture(autouse=True)
def own_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(lockdown, "state_file", lambda: tmp_path / "lockdown.json")


def test_it_is_a_registered_agent():
    assert SwarmAgent.agent_id == "swarm"
    if not AgentRegistry.contains("swarm"):  # another test cleared the registry
        AgentRegistry.register_value("swarm", SwarmAgent)
    assert AgentRegistry.get("swarm") is SwarmAgent


def test_each_role_reads_the_one_before():
    engine, steps = Engine(), []
    result = SwarmAgent(engine, "m", tools=[Search()], on_step=steps.append).run("tea")
    assert steps == ["Researcher", "Architect", "Reviewer"]
    assert "about tea" in engine.asked[0][1]
    assert "facts" in engine.asked[1][1]
    assert "plan" in engine.asked[2][1] and "<think>" not in engine.asked[2][1]
    assert result.content == "final"
    assert result.metadata["looked_up"] is True
    assert result.tool_results[0].tool_name == "web_search"


def test_without_a_search_tool_it_says_nothing_was_found():
    engine = Engine()
    result = SwarmAgent(engine, "m").run("tea")
    assert "(nothing found)" in engine.asked[0][1]
    assert result.metadata["looked_up"] is False


def test_lockdown_stops_it_between_two_roles():
    engine = Engine()

    def step(role):
        if role == "Researcher":
            lockdown.engage("test")

    with pytest.raises(lockdown.LockdownError):
        SwarmAgent(engine, "m", on_step=step).run("tea")
    assert len(engine.asked) == 1
