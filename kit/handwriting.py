"""Offline interview exercises with deterministic, injectable model and tools."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any


def route_intent(text: str, labels: Mapping[str, Sequence[str]]) -> dict[str, Any]:
    """Return a tentative route. Ambiguous and negated requests need clarification."""
    normalized = text.casefold().strip()
    if not normalized:
        return {"intent": "unknown", "reason": "empty", "candidates": []}
    candidates: list[str] = []
    negated = False
    for intent, terms in labels.items():
        for term in terms:
            token = term.casefold().strip()
            if not token:
                continue
            start = normalized.find(token)
            while start >= 0:
                # Conservative toy heuristic, including repeated terms.
                prefix = normalized[max(0, start - 4):start]
                if any(word in prefix for word in ("不", "别", "勿", "不要", "取消")):
                    negated = True
                if intent not in candidates:
                    candidates.append(intent)
                start = normalized.find(token, start + len(token))
    if negated:
        return {"intent": "unknown", "reason": "negated", "candidates": candidates}
    if len(candidates) != 1:
        reason = "no_match" if not candidates else "ambiguous"
        return {"intent": "unknown", "reason": reason, "candidates": candidates}
    return {"intent": candidates[0], "reason": "matched", "candidates": candidates}


def run_agent(
    model: Callable[[list[dict[str, Any]]], dict[str, Any]],
    tools: Mapping[str, Callable[[dict[str, Any]], Any]],
    allowed: set[str],
    *,
    max_steps: int,
) -> dict[str, Any]:
    """One model decision per step. The supplied handlers are local test doubles."""
    if type(max_steps) is not int or max_steps < 1:
        raise ValueError("max_steps must be a positive integer")
    messages: list[dict[str, Any]] = []
    trace: list[dict[str, str]] = []
    seen_call_ids: set[str] = set()
    for _ in range(max_steps):
        try:
            decision = model(list(messages))
        except Exception:
            return {"status": "model_error", "messages": messages, "trace": trace}
        if not isinstance(decision, dict):
            return {"status": "invalid_model_output", "messages": messages, "trace": trace}
        if isinstance(decision.get("final"), str) and "tool_call" not in decision:
            return {"status": "completed", "answer": decision["final"], "messages": messages, "trace": trace}
        call = decision.get("tool_call")
        if not isinstance(call, dict) or "final" in decision:
            return {"status": "invalid_model_output", "messages": messages, "trace": trace}
        call_id, name, arguments = call.get("id"), call.get("name"), call.get("arguments")
        if (not isinstance(call_id, str) or not call_id or call_id in seen_call_ids
                or not isinstance(name, str) or not name or not isinstance(arguments, dict)):
            return {"status": "invalid_model_output", "messages": messages, "trace": trace}
        seen_call_ids.add(call_id)
        messages.append({"role": "assistant", "tool_call": call})
        if name not in allowed or name not in tools:
            trace.append({"tool": name, "status": "denied"})
            return {"status": "denied", "messages": messages, "trace": trace}
        try:
            value = tools[name](arguments)
        except Exception:
            trace.append({"tool": name, "status": "tool_error"})
            return {"status": "tool_error", "messages": messages, "trace": trace}
        messages.append({"role": "tool", "tool_call_id": call_id, "result": value})
        trace.append({"tool": name, "status": "completed"})
    return {"status": "steps_exhausted", "messages": messages, "trace": trace}


def build_tree(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Convert id/parent_id rows to an ordered forest after full validation."""
    nodes: dict[str, dict[str, Any]] = {}
    parents: dict[str, str | None] = {}
    for row in rows:
        node_id, parent = row.get("id"), row.get("parent_id")
        if not isinstance(node_id, str) or not node_id:
            raise ValueError("id must be a nonempty string")
        if parent is not None and (not isinstance(parent, str) or not parent):
            raise ValueError("parent_id must be a nonempty string or None")
        if node_id in nodes:
            raise ValueError("duplicate id")
        nodes[node_id] = {**row, "children": []}
        parents[node_id] = parent
    for parent in parents.values():
        if parent is not None and parent not in nodes:
            raise ValueError("orphan parent_id")
    checked: set[str] = set()
    for node_id in nodes:
        path: set[str] = set()
        cursor: str | None = node_id
        while cursor is not None and cursor not in checked:
            if cursor in path:
                raise ValueError("parent cycle")
            path.add(cursor)
            cursor = parents[cursor]
        checked.update(path)
    roots: list[dict[str, Any]] = []
    for node_id, node in nodes.items():
        parent = parents[node_id]
        if parent is None:
            roots.append(node)
        else:
            nodes[parent]["children"].append(node)
    return roots
