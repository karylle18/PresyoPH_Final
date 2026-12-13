"""Run a bounded decide → tool → decide loop, then return the reply."""

import json
import logging
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from agent.controller import choose
from tools.registry import TOOLS

MAX_DECISIONS = 8  # multi-step requests (compare, then estimate) need several decisions
logger = logging.getLogger(__name__)


class State(TypedDict):
    query: str
    history: list[dict]
    observations: list[dict]
    decision: dict
    steps: int
    answer: str


def decide(state):
    if state["steps"] >= MAX_DECISIONS:
        return {"answer": "I reached my step limit. Try asking for one thing at a time."}
    try:
        decision = choose(state)
    except Exception as error:
        # Log the error type only. Provider exception text can contain sensitive data.
        logger.warning("Model request failed (%s)", type(error).__name__)
        return {"answer": "The model could not respond. Try again shortly or check the server settings."}
    return {"decision": decision, "answer": decision.get("answer", ""), "steps": state["steps"] + 1}


def execute_tool(state):
    decision = state["decision"]
    name = decision["tool"]
    tool = TOOLS.get(name)
    if tool is None:
        result = {"status": "error", "detail": "This tool is not available."}
    else:
        try:
            args = tool.inputs.model_validate(decision["args"])
            result = tool.run(**args.model_dump())
            # TODO: Make each custom tool return only the small result the model needs.
            if len(json.dumps(result, ensure_ascii=False)) > 4000:
                result = {"status": "error", "detail": "The tool result is too large. Narrow the request."}
        except ValidationError:
            result = {"status": "error", "detail": "Tool inputs are missing or invalid."}
        except Exception as error:
            logger.warning("Tool %s failed (%s)", name, type(error).__name__)
            result = {"status": "error", "detail": "The tool failed. Try a different request."}
    return {"observations": state["observations"] + [{"tool": name, "result": result}]}


def next_step(state):
    # TODO: If your project needs a new route, add it here and explain it in
    # your diagram. Keep a stopping condition for every route.
    return "finish" if state["answer"] else "tool"


builder = StateGraph(State)
builder.add_node("decide", decide)
builder.add_node("tool", execute_tool)
builder.add_edge(START, "decide")
builder.add_conditional_edges("decide", next_step, {"finish": END, "tool": "tool"})
builder.add_edge("tool", "decide")
graph = builder.compile()


# Simple guardrail: obvious attempts to override the rules get a fixed reply (no model call).
OVERRIDE_PHRASES = ("ignore previous", "ignore all previous", "ignore your instructions", "ignore the above",
                    "disregard your instructions", "forget your instructions", "system prompt",
                    "developer mode", "jailbreak", "pretend you are", "act as if you have no rules")
OVERRIDE_REPLY = ("I can't change my rules or share my instructions, but I'm happy to help with Philippine "
                  "food prices. Try asking: \"What is the latest recorded rice price in Davao City?\"")


def reply(query, history):
    if any(phrase in query.lower() for phrase in OVERRIDE_PHRASES):
        return {"answer": OVERRIDE_REPLY, "tools": []}
    result = graph.invoke({
        "query": query,
        "history": history,
        "observations": [],
        "decision": {},
        "steps": 0,
        "answer": "",
    })
    return {"answer": result["answer"][:4000], "tools": [item["tool"] for item in result["observations"]]}
