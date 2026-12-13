#!/usr/bin/env python3
"""Agent Harness study runner. Python 3.10+, stdlib only, offline by default."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory

from kit.scenarios import CASES

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / "curriculum.json").read_text(encoding="utf-8"))
LESSONS = {row["id"]: row for row in MANIFEST["lessons"]}
PHASES = list(dict.fromkeys(row["phase"] for row in LESSONS.values()))

# Bump if the gate semantics change. Include the code and manifest so old lab
# runs don't silently certify changed lessons.
def version() -> str:
    digest = sha256()
    for path in (ROOT / "curriculum.json", Path(__file__).resolve(), *sorted((ROOT / "kit").glob("*.py"))):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def stamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def state_path(dest: Path, lesson: str, kind: str) -> Path:
    return dest / f"{lesson}.{kind}.json"


def load_state(dest: Path, lesson: str, kind: str) -> dict:
    try:
        record = json.loads(state_path(dest, lesson, kind).read_text(encoding="utf-8"))
        return record if isinstance(record, dict) and record.get("lesson") == lesson else {}
    except (FileNotFoundError, ValueError):
        return {}


def save_state(dest: Path, lesson: str, kind: str, record: dict) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    path = state_path(dest, lesson, kind)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=dest, delete=False) as handle:
        json.dump(dict(lesson=lesson, written_at=stamp(), **record), handle,
                  ensure_ascii=False, indent=2, sort_keys=True)
        temp = Path(handle.name)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def completed(dest: Path, lesson: str, build: str) -> tuple[bool, bool]:
    result = load_state(dest, lesson, "fixed")
    note = load_state(dest, lesson, "review")
    return (result.get("passed") is True and result.get("build") == build,
            bool(note.get("sha256")) and note.get("build") == build)


def run_labs(dest: Path, lessons: list[str], mode: str) -> int:
    build, errors = version(), 0
    for lesson in lessons:
        try:
            with TemporaryDirectory(prefix="harness-lab-") as work:
                actual, expected = CASES[lesson](Path(work), mode == "broken")
            passed = actual == expected
            print(f"{'PASS' if passed else 'FAIL'} {lesson} [{mode}]")
            print("  observed: " + json.dumps(actual, ensure_ascii=False, sort_keys=True))
            if not passed:
                print("  expected: " + json.dumps(expected, ensure_ascii=False, sort_keys=True))
            save_state(dest, lesson, mode, dict(mode=mode, passed=passed, build=build,
                                              observed=actual, expected=expected))
            errors += not passed
        except Exception as exc:
            print(f"ERROR {lesson}: {type(exc).__name__}: {exc}", file=sys.stderr)
            save_state(dest, lesson, mode, dict(mode=mode, passed=False, build=build,
                                              error_type=type(exc).__name__))
            errors += 1
    return int(errors > 0)


def source(row: dict, repo: Path | None) -> int:
    ref = row["source"]
    print(ref["url"])
    if repo is None:
        print("课程 README 已内置节选；需要本地完整段落时提供 --repo。")
        return 0
    # No checkout, Git config writes, dependency installs, tests or network calls.
    cmd = ["git", "--no-optional-locks", "-C", str(repo.resolve()), "show",
           f'{MANIFEST["source_commit"]}:{ref["file"]}']
    try:
        r = subprocess.run(cmd, capture_output=True, encoding="utf-8", check=False, timeout=20)
    except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
        print(f"Git 无法读取本地源码：{exc}", file=sys.stderr)
        return 2
    if r.returncode:
        print("本地仓库不含课程固定 commit，或 --repo 路径无效。可直接使用上面的 GitHub 链接。",
              file=sys.stderr)
        return 2
    for line, data in enumerate(r.stdout.splitlines(), 1):
        if ref["start"] <= line <= ref["end"]:
            print(f"{line:>5}  {data}")
    return 0


def record_review(dest: Path, lesson: str, note: Path) -> int:
    try:
        path = note.expanduser().resolve()
        raw = path.read_bytes()
        if len(raw) > 1_000_000:
            raise ValueError("复盘超过 1 MB")
        text = raw.decode("utf-8")
        headings = ("事故", "取舍", "证据", "边界")
        absent = [
            h for h in headings
            if not any(re.match(rf"^[ #*\-]*{h}[:：][ \t]*\S", line)
                       for line in text.splitlines())
        ]
        if absent:
            raise ValueError("缺少带内容的行：" + "、".join(absent))
    except (OSError, ValueError) as exc:
        print(f"未记录复盘：{exc}", file=sys.stderr)
        return 2
    if not completed(dest, lesson, version())[0]:
        print("请先用修正版通过本课实验。", file=sys.stderr)
        return 2
    save_state(dest, lesson, "review", {"sha256": sha256(raw).hexdigest(),
                                       "file": path.name, "build": version()})
    print(f"已登记 {lesson} 复盘（仅校验格式，内容需自行评审）。")
    return 0


def make_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--state-dir", type=Path, default=ROOT / "evidence" / "runs",
                   help="本地证据目录；默认 evidence/runs")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("list", "next", "gate"):
        a = sub.add_parser(name)
        a.add_argument("--track", default="full", choices=MANIFEST["tracks"])
        a.add_argument("--phase", choices=PHASES)
        if name == "gate":
            a.add_argument("--labs-only", action="store_true")
    for name in ("show", "source", "review", "lab"):
        a = sub.add_parser(name)
        a.add_argument("lesson", choices=[*LESSONS, "all"] if name == "lab" else LESSONS)
        if name == "source":
            a.add_argument("--repo", type=Path)
        if name == "lab":
            a.add_argument("--mode", default="fixed", choices=("fixed", "broken"))
        if name == "review":
            a.add_argument("--notes", type=Path, required=True)
    a = sub.add_parser("mock")
    a.add_argument("--track", default="full", choices=MANIFEST["tracks"])
    a.add_argument("--seed", type=int, default=42)
    a.add_argument("--count", type=int, default=8)
    a.add_argument("--answers", action="store_true")
    a = sub.add_parser("doctor")
    a.add_argument("--repo", type=Path)
    return p


def main(argv: list[str] | None = None) -> int:
    p = make_parser()
    a = p.parse_args(argv)
    dest = a.state_dir.expanduser().resolve()
    if a.cmd == "doctor":
        if set(LESSONS) != set(CASES) or len(LESSONS) != len(MANIFEST["lessons"]):
            print("课程与实验索引不一致。", file=sys.stderr)
            return 2
        missing = [v["path"] for v in LESSONS.values() if not (ROOT / v["path"]).is_file()]
        if missing:
            print("缺失课程：" + ", ".join(missing), file=sys.stderr)
            return 2
        print(f"Python {sys.version.split()[0]}；{len(LESSONS)} 个课程、{len(CASES)} 个实验；无需 API key。")
        print("源码版本 " + MANIFEST["source_commit"])
        if a.repo is not None:
            return source(next(iter(LESSONS.values())), a.repo)
        return 0
    if a.cmd == "lab":
        return run_labs(dest, list(LESSONS) if a.lesson == "all" else [a.lesson], a.mode)
    if a.cmd == "review":
        return record_review(dest, a.lesson, a.notes)
    if a.cmd == "source":
        return source(LESSONS[a.lesson], a.repo)
    if a.cmd == "show":
        print((ROOT / LESSONS[a.lesson]["path"]).read_text(encoding="utf-8"))
        return 0
    lessons = [LESSONS[i] for i in MANIFEST["tracks"][a.track]
               if not getattr(a, "phase", None) or LESSONS[i]["phase"] == a.phase]
    if not lessons:
        print("这一阶段与所选路线没有交集。", file=sys.stderr)
        return 2
    if a.cmd == "mock":
        pool = [(row["id"], q) for row in lessons for q in row["questions"]]
        if not 1 <= a.count <= len(pool):
            p.error(f"--count 必须在 1 到 {len(pool)} 之间")
        for i, (code, q) in enumerate(random.Random(a.seed).sample(pool, a.count), 1):
            print(f"{i}. [{code}] {q['question']}")
            if a.answers:
                print(f"   {q['answer']}")
        return 0
    build = version()
    progress = [(row, *completed(dest, row["id"], build)) for row in lessons]
    if a.cmd == "next":
        for row, lab, review in progress:
            if not lab or not review:
                next_cmd = (f"python3 study.py lab {row['id']}" if not lab else
                            f"python3 study.py review {row['id']} --notes <复盘文件>")
                print(f"{row['id']}｜{row['title']}\n{row['path']}\n{next_cmd}")
                return 0
        print("所选路线已记录实验和复盘。")
        return 0
    for row, lab, review in progress:
        print(f"{row['id']:<17} {row['minutes']:>2} 分钟  实验 {'通过' if lab else '待跑'}  "
              f"复盘 {'已记' if review else '待记'}  {row['title']}")
    if a.cmd == "gate":
        pending = [row["id"] for row, lab, review in progress if not lab or (not a.labs_only and not review)]
        if pending:
            print("未达标：" + ", ".join(pending))
            return 1
        print("通过：" + ("实验门禁" if a.labs_only else "实验和自评复盘门禁"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
