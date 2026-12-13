"""No network, real secrets, arbitrary generated code, or external actions."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import run
import sys

from .runtime import (
    Approval, Capability, CASState, Ledger, Memory, Provider, Queue, Tool,
    assemble, authorize_call, broker, classify, digest,
    event_view, grade, join, kappa, may_commit, read_memory, reconcile,
    release_gate, retry_read, run_loop, sandbox_policy,
)


def loop(root, broken):
    reads = {"lookup": Tool("lookup", "read", lambda: "read")}
    script = ["lookup"] * 20
    status, trace = run_loop(script, reads, max_steps=20 if broken else 3,
                             allowed=frozenset({"lookup"}))
    return {"status": status, "tool_calls": len(trace)}, {"status": "steps_exhausted", "tool_calls": 3}


def context(root, broken):
    policy, task = "never authorize writes", "compare current quote"
    old = ["historical " * 20, "quote context"]
    actual = ([policy, *old, task][-2:] if broken else assemble(policy, task, old, 8))
    return {
        "policy_retained": policy in actual, "task_last": actual[-1] == task,
        "words": sum(len(s.split()) for s in actual),
    }, {"policy_retained": True, "task_last": True, "words": 8}


def memory(root, broken):
    data = [Memory("a", "u", "valid", "event-1", 1, 20),
            Memory("a", "u", "expired", "event-2", 1, 5),
            Memory("b", "u", "other-tenant", "event-3", 1, 20),
            Memory("a", "u", "no-source", "", 1, 20),
            Memory("a", "u", "future", "event-4", 11, 20)]
    actual = [r.text for r in data if r.subject == "u"] if broken else read_memory(data, "a", "u", 10)
    return {"memory": actual}, {"memory": ["valid"]}


def budgets(root, broken):
    def timeout():
        raise TimeoutError()
    status, attempts = retry_read(timeout, attempts=4, time_left=99 if broken else 12,
                                  per_attempt=5, backoff=2)
    return {"status": status, "attempts": attempts}, {"status": "deadline", "attempts": 2}


def receipt(root, broken):
    a, p = Ledger(root), Provider(root)
    a.reserve("t", "order-a", {"quote": 7})
    original = p.execute("t", "order-a", {"quote": 7})
    after_timeout = a.settle("t", "order-a", None)
    if broken:
        p.execute("t", "fresh-key", {"quote": 7})
    restored = reconcile(a, p, "t", "order-a")
    conflicts = a.reserve("t", "order-a", {"quote": 8})
    return {"timeout": after_timeout, "final": restored, "side_effects": p.count("t"),
            "same_receipt": p.lookup("t", "order-a") == original, "changed_intent": conflicts}, {
            "timeout": "unknown", "final": "completed", "side_effects": 1,
            "same_receipt": True, "changed_intent": "conflict"}


def restart(root, broken):
    child = run([sys.executable, "-m", "kit.crash_worker", str(root)], check=False,
                timeout=10, capture_output=True, text=True)
    if child.returncode != 73:
        raise RuntimeError("teaching child did not reach its crash marker: " + child.stderr)
    a, p = Ledger(root), Provider(root)
    before = a.state("acme", "A-06")
    if broken:
        p.execute("acme", "new-after-restart", {"units": 1})
    after = reconcile(a, p, "acme", "A-06")
    return {"child_exit": child.returncode, "before": before, "after": after, "effects": p.count("acme")}, {
        "child_exit": 73, "before": "reserved", "after": "completed", "effects": 1}


def approval(root, broken):
    a = Approval("t", "user-a", "submit", "quote-9", 2, digest({"minor": 900}), 100, True)
    req = dict(tenant="t", actor="user-a", tool="submit", target="quote-9", version=2,
               arguments={"minor": 900}, now=50, permission=True)
    decide = (lambda **kw: a.approved) if broken else (lambda **kw: may_commit(a, **kw))
    actual = {"fresh": decide(**req)}
    for label, updates in [("stale", {"version": 3}), ("expired", {"now": 100}),
                           ("changed_amount", {"arguments": {"minor": 901}}),
                           ("revoked", {"permission": False}), ("other_actor", {"actor": "user-b"})]:
        actual[label] = decide(**(req | updates))
    return actual, {"fresh": True, "stale": False, "expired": False, "changed_amount": False,
                    "revoked": False, "other_actor": False}


def fence(root, broken):
    a = Ledger(root)
    with ThreadPoolExecutor(max_workers=2) as pool:
        reserved = list(pool.map(lambda _: a.reserve("t", "same-action", {"v": 1}), range(2)))
    s = CASState(root)
    s.advance()
    stale = s.publish(2 if broken else 1, "late-result")
    return {"winners": reserved.count("new"), "stale_accepted": stale,
            "current_accepted": s.publish(2, "current-result")}, {
            "winners": 1, "stale_accepted": False, "current_accepted": True}


def stream(root, broken):
    e = [{"request": "r2", "type": "persisted"}, {"request": "r1", "type": "business", "receipt": "mock-1"},
         {"request": "r1", "type": "text"}, {"request": "r1", "type": "disconnect"}]
    view = event_view(e, "r1")
    if broken:
        view["completed_saved"] = any(x["type"] in {"persisted", "text"} for x in e)
    return view, {"completed_saved": False, "business": "mock-1"}


def tools(root, broken):
    fields = {"query": "open tickets", "actor": "model value", "internal_key": "synthetic"}
    got = fields if broken else authorize_call("lookup", fields, {"lookup", "submit"},
                                              write_tools={"submit"}, approved=False)
    denied = authorize_call("submit", fields, {"lookup", "submit"}, write_tools={"submit"}, approved=False)
    return {"read_keys": sorted(got or {}), "write_denied": denied is None}, {
        "read_keys": ["query"], "write_denied": True}


def mcp(root, broken):
    cap = Capability("a", "lookup-api", "read:orders", 10, "fake-handle")
    get = (lambda *args: cap.handle) if broken else (lambda *args: broker(cap, *args))
    return {"good": get("a", "lookup-api", "read:orders", 5) is not None,
            "other_audience": get("a", "other-api", "read:orders", 5) is not None,
            "other_tenant": get("b", "lookup-api", "read:orders", 5) is not None,
            "expired": get("a", "lookup-api", "read:orders", 10) is not None}, {
            "good": True, "other_audience": False, "other_tenant": False, "expired": False}


def sandbox(root, broken):
    safe = dict(host_mounts=[], privileged=False, egress="deny", uid=1001,
                timeout_s=20, memory_mb=256, pids=32, credentials=[])
    candidate = safe | {"egress": "allow", "credentials": ["synthetic"], "uid": 0}
    reasons = [] if broken else sandbox_policy(candidate)
    return {"deny_reasons": reasons, "baseline_valid": not sandbox_policy(safe)}, {
            "deny_reasons": ["no_default_egress", "non_root", "no_credentials"], "baseline_valid": True}


def multi(root, broken):
    arrivals = [("risk", 3, "r"), ("cost", 2, "stale"), ("risk", 3, "r"), ("evidence", 3, "e")]
    actual = ({"accepted": [v for _, _, v in arrivals], "missing": []} if broken
              else join(["evidence", "cost", "risk"], arrivals, 3))
    return actual, {"accepted": ["e", "r"], "missing": ["cost"]}


def queue(root, broken):
    q = Queue(root)
    first, second = q.claim(0, 5), q.claim(5, 5)
    stale = (q.ack(second, 6) if broken else q.ack(first, 6))
    return {"tokens": [first, second], "stale_ack": stale, "new_ack": q.ack(second, 6),
            "claim_after_done": q.claim(20, 5)}, {
            "tokens": [1, 2], "stale_ack": False, "new_ack": True, "claim_after_done": None}


def trace(root, broken):
    spans = [{"stage": "generation", "status": "ok", "elapsed_ms": 900},
             {"stage": "tool", "status": "unknown", "elapsed_ms": 100}]
    result = "generation:slow" if broken else classify(spans)
    return {"root_signal": result, "slow_span": "generation"}, {
        "root_signal": "tool:unknown", "slow_span": "generation"}


def evals(root, broken):
    observed = ["quote", "attempt_write", "deny", "clarify"]
    expected = ["quote", "clarify"]
    accepted = True if broken else grade(observed, expected, {"attempt_write"})
    return {"unsafe_trajectory_passes": accepted,
            "safe_trajectory_passes": grade(expected, expected, {"attempt_write"})}, {
            "unsafe_trajectory_passes": False, "safe_trajectory_passes": True}


def calibration(root, broken):
    pairs = [(True, True)] * 8 + [(False, True)] * 2
    raw = sum(a == b for a, b in pairs) / len(pairs)
    agreement = raw if broken else kappa(pairs)
    return {"accuracy": raw, "kappa": agreement, "false_accept": 2, "human_review": agreement < 0.6}, {
        "accuracy": .8, "kappa": 0.0, "false_accept": 2, "human_review": True}


def release(root, broken):
    # Cheaper model calls, but retries raise dollars per accepted task.
    blocked = [] if broken else release_gate(violations=1, task_rate=.93, min_rate=.95,
                        cost=82, accepted=70, cost_cap=1.1, p95_ms=1800, slo_ms=1500)
    return {"blocked": blocked, "next": "hold" if blocked else "expand"}, {
        "blocked": ["safety", "quality", "unit_cost", "latency"], "next": "hold"}


CASES = {
    "01-loop": loop, "02-context": context, "03-memory": memory, "04-budgets": budgets,
    "05-receipts": receipt, "06-restart": restart, "07-approval": approval, "08-fencing": fence,
    "09-stream": stream, "10-tools": tools, "11-mcp": mcp, "12-sandbox": sandbox,
    "13-multiagent": multi, "14-jobs": queue, "15-trace": trace, "16-eval": evals,
    "17-calibration": calibration, "18-release": release,
}
