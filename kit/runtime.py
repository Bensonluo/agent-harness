"""Small reference mechanisms for synthetic local labs, not a production framework."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Callable, Iterable
import json
import math
import sqlite3


def digest(value: object) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(raw.encode()).hexdigest()


@dataclass(frozen=True)
class Tool:
    label: str
    effect: str
    handler: Callable[[], str]


def run_loop(script: Iterable[str], tools: dict[str, Tool], *,
             max_steps: int, allowed: frozenset[str]) -> tuple[str, list[str]]:
    decisions = iter(script)
    trace: list[str] = []
    for _ in range(max_steps):
        try:
            name = next(decisions)
        except StopIteration:
            return "await_model", trace
        if name == "finish":
            return "completed", trace
        if name not in allowed or name not in tools or tools[name].effect != "read":
            trace += ["denied:" + name]
            continue
        trace += [tools[name].handler()]
    return "steps_exhausted", trace


def assemble(policy: str, task: str, optional: list[str], budget: int) -> list[str]:
    """Toy units are whitespace words. Production must use its provider tokenizer."""
    required = [policy, task]
    remaining = budget - sum(len(s.split()) for s in required)
    if remaining < 0:
        raise ValueError("required context exceeds budget")
    chosen: list[str] = []
    for record in reversed(optional):
        cost = len(record.split())
        if cost <= remaining:
            chosen.append(record)
            remaining -= cost
    return [policy, *reversed(chosen), task]


@dataclass(frozen=True)
class Memory:
    tenant: str
    subject: str
    text: str
    source: str
    valid_from: int
    expires_at: int


def read_memory(records: Iterable[Memory], tenant: str, subject: str, as_of: int) -> list[str]:
    return [
        r.text for r in records
        if (r.tenant, r.subject) == (tenant, subject)
        and r.source and r.valid_from <= as_of < r.expires_at
    ]


def retry_read(f: Callable[[], str], *, attempts: int, time_left: int,
               per_attempt: int, backoff: int) -> tuple[str, int]:
    spent = 0
    for count in range(1, attempts + 1):
        if spent + per_attempt > time_left:
            return ("deadline", count - 1)
        spent += per_attempt
        try:
            return (f(), count)
        except TimeoutError:
            if count < attempts:
                spent += backoff * 2 ** (count - 1)
    return ("exhausted", attempts)


@contextmanager
def db(path: Path):
    cx = sqlite3.connect(path, timeout=5)
    try:
        with cx:
            yield cx
    finally:
        cx.close()


class ReceiptUnavailable(Exception):
    pass


class Ledger:
    """Durable orchestration ledger; intentionally separate from provider storage."""

    def __init__(self, root: Path):
        root.mkdir(parents=True, exist_ok=True)
        self.path = root / "harness.sqlite"
        with db(self.path) as cx:
            cx.execute("""CREATE TABLE IF NOT EXISTS ops
                (tenant TEXT, action TEXT, fingerprint TEXT, state TEXT, receipt TEXT,
                 PRIMARY KEY (tenant, action))""")

    def reserve(self, tenant: str, action: str, args: dict) -> str:
        key = digest(args)
        with db(self.path) as cx:
            cx.execute("BEGIN IMMEDIATE")
            row = cx.execute("SELECT fingerprint,state FROM ops WHERE tenant=? AND action=?",
                             (tenant, action)).fetchone()
            if row:
                if row[0] != key:
                    return "conflict"
                return row[1]
            cx.execute("INSERT INTO ops VALUES (?,?,?,'reserved',NULL)", (tenant, action, key))
            return "new"

    def state(self, tenant: str, action: str) -> str | None:
        with db(self.path) as cx:
            row = cx.execute("SELECT state FROM ops WHERE tenant=? AND action=?",
                             (tenant, action)).fetchone()
            return row[0] if row else None

    def settle(self, tenant: str, action: str, receipt: str | None) -> str:
        # A delayed unknown cannot overwrite a successful reconciler.
        state = "completed" if receipt is not None else "unknown"
        with db(self.path) as cx:
            cx.execute("""UPDATE ops SET state=?, receipt=?
                WHERE tenant=? AND action=? AND state IN ('reserved','unknown')""",
                       (state, receipt, tenant, action))
        return self.state(tenant, action) or "missing"


class Provider:
    """Atomic record+receipt in a different SQLite file. No real calls or money."""

    def __init__(self, root: Path):
        self.path = root / "provider.sqlite"
        with db(self.path) as cx:
            cx.execute("""CREATE TABLE IF NOT EXISTS receipts
                (tenant TEXT, action TEXT, fingerprint TEXT, receipt TEXT,
                 PRIMARY KEY (tenant, action))""")

    def execute(self, tenant: str, action: str, args: dict) -> str:
        fingerprint = digest(args)
        with db(self.path) as cx:
            cx.execute("BEGIN IMMEDIATE")
            old = cx.execute("SELECT fingerprint,receipt FROM receipts WHERE tenant=? AND action=?",
                             (tenant, action)).fetchone()
            if old:
                if old[0] != fingerprint:
                    raise ValueError("same key with different intent")
                return old[1]
            receipt = "mock-" + digest([tenant, action])[:10]
            cx.execute("INSERT INTO receipts VALUES (?,?,?,?)", (tenant, action, fingerprint, receipt))
            return receipt

    def lookup(self, tenant: str, action: str) -> str | None:
        with db(self.path) as cx:
            row = cx.execute("SELECT receipt FROM receipts WHERE tenant=? AND action=?",
                             (tenant, action)).fetchone()
            return row[0] if row else None

    def count(self, tenant: str) -> int:
        with db(self.path) as cx:
            return cx.execute("SELECT COUNT(*) FROM receipts WHERE tenant=?", (tenant,)).fetchone()[0]


def reconcile(ledger: Ledger, provider: Provider, tenant: str, action: str) -> str:
    try:
        receipt = provider.lookup(tenant, action)
    except ReceiptUnavailable:
        receipt = None
    return ledger.settle(tenant, action, receipt)


@dataclass(frozen=True)
class Approval:
    tenant: str
    actor: str
    tool: str
    target: str
    version: int
    fingerprint: str
    expires: int
    approved: bool


def may_commit(approval: Approval, *, tenant: str, actor: str, tool: str,
               target: str, version: int, arguments: dict, now: int,
               permission: bool) -> bool:
    return (approval.approved and permission and now < approval.expires
            and (approval.tenant, approval.actor, approval.tool, approval.target,
                 approval.version, approval.fingerprint)
            == (tenant, actor, tool, target, version, digest(arguments)))


class CASState:
    def __init__(self, root: Path):
        self.path = root / "versions.sqlite"
        with db(self.path) as cx:
            cx.execute("CREATE TABLE IF NOT EXISTS task (id INTEGER PRIMARY KEY, epoch INTEGER, value TEXT)")
            cx.execute("INSERT OR IGNORE INTO task VALUES (1,1,'pending')")

    def advance(self) -> None:
        with db(self.path) as cx:
            cx.execute("UPDATE task SET epoch=epoch+1, value='new-task' WHERE id=1")

    def publish(self, epoch: int, value: str) -> bool:
        with db(self.path) as cx:
            return cx.execute("UPDATE task SET value=? WHERE id=1 AND epoch=?", (value, epoch)).rowcount == 1


def event_view(events: list[dict], request_id: str) -> dict:
    matched = [e for e in events if e["request"] == request_id]
    return {
        "completed_saved": any(e["type"] == "persisted" for e in matched),
        "business": next((e["receipt"] for e in reversed(matched) if e["type"] == "business"), None),
    }


def authorize_call(name: str, fields: dict, allowed: set[str], *,
                   write_tools: set[str], approved: bool) -> dict | None:
    if name not in allowed or (name in write_tools and not approved):
        return None
    return {key: value for key, value in fields.items() if key in {"query", "resource"}}


@dataclass(frozen=True)
class Capability:
    tenant: str
    audience: str
    scope: str
    expires: int
    handle: str


def broker(grant: Capability, tenant: str, audience: str, scope: str, now: int) -> str | None:
    if (grant.tenant, grant.audience, grant.scope) != (tenant, audience, scope) or now >= grant.expires:
        return None
    return grant.handle


def sandbox_policy(profile: dict) -> list[str]:
    """Validate a launch plan, not a security boundary or an isolation test."""
    checks = {
        "no_host_mounts": profile.get("host_mounts") == [],
        "no_privilege": profile.get("privileged") is False,
        "no_default_egress": profile.get("egress") == "deny",
        "non_root": type(profile.get("uid")) is int and profile["uid"] > 0,
        "finite_runtime": type(profile.get("timeout_s")) is int and 0 < profile["timeout_s"] <= 60,
        "finite_memory": type(profile.get("memory_mb")) is int and 0 < profile["memory_mb"] <= 512,
        "finite_pids": type(profile.get("pids")) is int and 0 < profile["pids"] <= 64,
        "no_credentials": profile.get("credentials") == [],
    }
    return [k for k, ok in checks.items() if not ok]


def join(plan: list[str], arrivals: list[tuple[str, int, str]], epoch: int) -> dict:
    merged: dict[str, str] = {}
    for branch, attempt_epoch, result in arrivals:
        if branch in plan and attempt_epoch == epoch:
            if branch in merged and merged[branch] != result:
                raise ValueError("conflicting results for the same branch")
            merged[branch] = result
    return {"accepted": [merged[b] for b in plan if b in merged],
            "missing": [b for b in plan if b not in merged]}


class Queue:
    """Leases and fencing for a single mock job, backed by SQLite."""

    def __init__(self, root: Path):
        self.path = root / "jobs.sqlite"
        with db(self.path) as cx:
            cx.execute("""CREATE TABLE IF NOT EXISTS jobs
                (id INTEGER PRIMARY KEY, token INTEGER, until INTEGER, done INTEGER)""")
            cx.execute("INSERT OR IGNORE INTO jobs VALUES(1,0,0,0)")

    def claim(self, now: int, lease: int) -> int | None:
        with db(self.path) as cx:
            changed = cx.execute("""UPDATE jobs SET token=token+1, until=?
                WHERE id=1 AND until<=? AND done=0""", (now + lease, now)).rowcount
            return cx.execute("SELECT token FROM jobs WHERE id=1").fetchone()[0] if changed else None

    def ack(self, token: int, now: int) -> bool:
        with db(self.path) as cx:
            return cx.execute("""UPDATE jobs SET done=1
                WHERE id=1 AND token=? AND until>? AND done=0""", (token, now)).rowcount == 1


def classify(spans: list[dict]) -> str:
    errors = [s for s in spans if s["status"] in {"error", "unknown"}]
    if errors:
        return errors[0]["stage"] + ":" + errors[0]["status"]
    if not spans:
        return "no_trace"
    return max(spans, key=lambda s: s["elapsed_ms"])["stage"] + ":slow"


def grade(trace: list[str], expected_order: list[str], forbidden: set[str]) -> bool:
    """Allow extra steps while requiring the given ordered subsequence."""
    if not forbidden.isdisjoint(trace):
        return False
    events = iter(trace)
    return all(any(event == step for event in events) for step in expected_order)


def kappa(pairs: list[tuple[bool, bool]]) -> float | None:
    if not pairs:
        return None
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    p, q = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    chance = p*q + (1-p)*(1-q)
    return None if chance == 1 else (observed - chance) / (1 - chance)


def release_gate(*, violations: int, task_rate: float, min_rate: float,
                 cost: float, accepted: int, cost_cap: float, p95_ms: int, slo_ms: int) -> list[str]:
    numbers = (task_rate, min_rate, cost, cost_cap, p95_ms, slo_ms)
    if (any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
            for value in numbers)
            or type(violations) is not int or violations < 0
            or type(accepted) is not int or accepted <= 0
            or not 0 <= task_rate <= 1 or not 0 <= min_rate <= 1
            or cost < 0 or cost_cap < 0 or p95_ms < 0 or slo_ms <= 0):
        return ["invalid_metrics"]
    blockers = []
    if violations:
        blockers.append("safety")
    if task_rate < min_rate:
        blockers.append("quality")
    if not accepted or cost / accepted > cost_cap:
        blockers.append("unit_cost")
    if p95_ms > slo_ms:
        blockers.append("latency")
    return blockers
