#!/usr/bin/env python3
"""
Disk-backed blackboard manager for WorkBuddy swarm-orchestrator skill.
Pure Python standard library (zero external dependencies).

Subcommands:
  init   --dir <swarm_dir> --goal <text> --tasks-json <json_str_or_file>
  status --dir <swarm_dir>
  merge  --dir <swarm_dir> --out <merged_md_path>
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def cmd_init(args: argparse.Namespace) -> int:
    swarm_dir = Path(args.dir)
    results_dir = swarm_dir / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    tasks = None
    if args.tasks_file:
        tasks = json.loads(Path(args.tasks_file).read_text(encoding="utf-8-sig"))
    elif args.tasks_json:
        raw = args.tasks_json
        if raw == "-":
            tasks = json.loads(sys.stdin.read().lstrip("\ufeff"))
        else:
            maybe_path = Path(raw)
            if maybe_path.exists() and maybe_path.is_file():
                tasks = json.loads(maybe_path.read_text(encoding="utf-8-sig"))
            else:
                tasks = json.loads(raw.lstrip("\ufeff"))
    elif args.tasks:
        tasks = list(args.tasks)

    if not isinstance(tasks, list) or not tasks:
        print(
            "Error: provide --tasks-file <json_file>, --tasks <t1> <t2>..., or --tasks-json <json>.",
            file=sys.stderr,
        )
        return 1

    normalized = []
    for idx, item in enumerate(tasks, start=1):
        if isinstance(item, str):
            task_id = f"t{idx:02d}"
            title = item
            wave = 1
            owner_files = []
        elif isinstance(item, dict):
            task_id = str(item.get("id") or f"t{idx:02d}")
            title = str(item.get("title") or item.get("task") or f"Task {idx}")
            wave = int(item.get("wave", 1))
            owner_files = item.get("owner_files", [])
        else:
            continue

        result_file = f"results/{task_id}.md"
        normalized.append(
            {
                "id": task_id,
                "wave": wave,
                "title": title,
                "result_file": result_file,
                "owner_files": owner_files,
            }
        )

    manifest = {
        "created_at": _now_iso(),
        "goal": args.goal,
        "total_tasks": len(normalized),
        "tasks": normalized,
    }
    (swarm_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    lines = [
        "# Swarm Manifest",
        "",
        f"- **Goal**: {args.goal}",
        f"- **Created**: {manifest['created_at']}",
        f"- **Total Atomic Tasks**: {len(normalized)}",
        "",
        "| Wave | Task ID | Title | Result Slot |",
        "|------|---------|-------|-------------|",
    ]
    for t in normalized:
        lines.append(
            f"| {t['wave']} | `{t['id']}` | {t['title']} | `{t['result_file']}` |"
        )
    (swarm_dir / "MANIFEST.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "ok": True,
                "swarm_dir": str(swarm_dir.resolve()),
                "total_tasks": len(normalized),
                "manifest": str((swarm_dir / "MANIFEST.md").resolve()),
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    swarm_dir = Path(args.dir)
    manifest_path = swarm_dir / "manifest.json"
    if not manifest_path.exists():
        print(f"Error: manifest.json not found in {swarm_dir}", file=sys.stderr)
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    done = []
    empty = []
    missing = []

    for t in manifest.get("tasks", []):
        rf = swarm_dir / t["result_file"]
        if not rf.exists():
            missing.append(t["id"])
        else:
            size = rf.stat().st_size
            if size == 0:
                empty.append(t["id"])
            else:
                done.append({"id": t["id"], "bytes": size, "path": str(rf)})

    report = {
        "goal": manifest.get("goal", ""),
        "total": manifest.get("total_tasks", 0),
        "done_count": len(done),
        "empty_count": len(empty),
        "missing_count": len(missing),
        "missing_ids": missing,
        "empty_ids": empty,
        "ready_to_merge": len(missing) == 0 and len(empty) == 0,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def cmd_merge(args: argparse.Namespace) -> int:
    swarm_dir = Path(args.dir)
    manifest_path = swarm_dir / "manifest.json"
    if not manifest_path.exists():
        print(f"Error: manifest.json not found in {swarm_dir}", file=sys.stderr)
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    out_path = Path(args.out) if args.out else (swarm_dir / "MERGED_DRAFT.md")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    parts = [
        f"# Swarm Merged Draft: {manifest.get('goal', '')}",
        "",
        f"> Merged at {_now_iso()} | Total tasks: {manifest.get('total_tasks', 0)}",
        "",
    ]

    included = 0
    skipped = []
    for t in manifest.get("tasks", []):
        rf = swarm_dir / t["result_file"]
        parts.append(f"---\n\n## [{t['id']}] {t['title']}\n")
        if rf.exists() and rf.stat().st_size > 0:
            content = rf.read_text(encoding="utf-8-sig", errors="replace").strip()
            parts.append(content + "\n")
            included += 1
        else:
            parts.append(f"> [MISSING RESULT: {t['result_file']}]\n")
            skipped.append(t["id"])

    out_path.write_text("\n".join(parts), encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": True,
                "out": str(out_path.resolve()),
                "included": included,
                "missing": skipped,
            },
            ensure_ascii=False,
        )
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Swarm blackboard helper")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Initialize swarm workspace and manifest")
    p_init.add_argument("--dir", required=True, help="Swarm run directory")
    p_init.add_argument("--goal", required=True, help="Overall swarm goal")
    p_init.add_argument(
        "--tasks-file",
        default="",
        help="Path to JSON file containing task list (recommended on Windows)",
    )
    p_init.add_argument(
        "--tasks-json",
        default="",
        help="JSON array string, path to JSON file, or '-' for stdin",
    )
    p_init.add_argument(
        "--tasks",
        nargs="+",
        default=[],
        help="Simple list of task titles (e.g. --tasks 'Task A' 'Task B')",
    )
    p_init.set_defaults(func=cmd_init)

    p_status = sub.add_parser("status", help="Check completion status of all tasks")
    p_status.add_argument("--dir", required=True, help="Swarm run directory")
    p_status.set_defaults(func=cmd_status)

    p_merge = sub.add_parser("merge", help="Merge all task results in manifest order")
    p_merge.add_argument("--dir", required=True, help="Swarm run directory")
    p_merge.add_argument("--out", default="", help="Output merged markdown path")
    p_merge.set_defaults(func=cmd_merge)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
