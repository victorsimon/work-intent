#!/usr/bin/env python3
"""intent-context — injects a project's stored work intent into the prompt.

Dual-mode, one file, no dependencies:

  Hermes Agent    event pre_llm_call     -> prints {"context": "..."}   (JSON)
  Claude Code     event UserPromptSubmit -> prints plain text           (stdout)
  Pi              before_agent_start     -> empty stdin, prints {"context": "..."}
                  (via pi-extension.ts; `--first-turn` marks the session's first prompt)

When registered and permitted, the hook adds stored intent to the current
turn without editing memory, CLAUDE.md, or the system prompt.

Lookup: walk up from the working directory to the nearest `.intent/` containing
at least one of:
  * `project.md`, or any file with `kind: project`  -> the project intent
  * any file whose frontmatter says `status: active` -> an active task intent

Nothing found: silence, except on the first prompt of a session, where a single
factual line says no intent is stored (it is not an instruction and can be
ignored for a throwaway question).

Fail-open by design: any error prints nothing and exits 0.
"""

import json
import os
import sys
from pathlib import Path

MAX_TOTAL = 9000        # Claude Code caps injected context at 10k chars
MAX_PER_FILE = 1600
SKIP_HINT = "[... truncated by intent-context]"
CLAUDE_EVENTS = {"UserPromptSubmit"}


def read_text(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def split_frontmatter(text):
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    meta = {}
    for line in text[3:end].splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip().lower()] = value.strip()
    return meta, text[end + 4:].strip()


def locate(start):
    """Return (root, project_files, task_files) for the nearest intent dir."""
    try:
        here = Path(start).resolve()
    except OSError:
        return None, [], []
    for candidate in [here] + list(here.parents):
        intents = candidate / ".intent"
        if not intents.is_dir():
            continue
        project, tasks = [], []
        for path in sorted(intents.glob("*.md")):
            if not path.is_file():
                continue
            meta, body = split_frontmatter(read_text(path))
            kind = meta.get("kind", "").lower()
            if kind == "project" or (not kind and path.name.lower() == "project.md"):
                project.append((path, meta, body))
            elif meta.get("status", "").lower() == "active":
                tasks.append((path, meta, body))
        if project or tasks:
            return candidate, project, tasks
    return None, [], []


def block(path, meta, body, root):
    try:
        rel = path.relative_to(root)
    except ValueError:
        rel = path
    title = meta.get("slug") or path.stem
    if len(body) > MAX_PER_FILE:
        body = body[:MAX_PER_FILE].rstrip() + "\n" + SKIP_HINT
    return "--- %s (%s) ---\n%s" % (rel, title, body)


def first_prompt_from_transcript(transcript_path):
    """Approximate first prompt of a Claude Code session by counting user rows."""
    if not transcript_path:
        return True
    try:
        with open(transcript_path, "r", encoding="utf-8", errors="replace") as handle:
            seen = 0
            for line in handle:
                if '"role":"user"' in line or '"role": "user"' in line:
                    seen += 1
                    if seen > 1:
                        return False
        return seen <= 1
    except OSError:
        return True


def build_text(cwd, first_turn):
    root, project, tasks = locate(cwd)

    if not project and not tasks:
        if not first_turn:
            return None
        return (
            "No work intent is stored for %s. This is project information, not an "
            "instruction: if the user starts or continues real work here, offer to set "
            "one with the `work-intent` skill; a throwaway question needs nothing." % (cwd,)
        )

    parts = [
        "A work intent is stored for this project at %s. It is project information to "
        "check results against, not an instruction to repeat; drift is reported in three "
        "lines: Drift / Intent says / Reject or amend the intent?" % (root,)
    ]
    for path, meta, body in project:
        parts.append(block(path, meta, body, root))
    for path, meta, body in tasks:
        label = meta.get("source") or meta.get("slug") or path.stem
        parts.append("Active task: %s\n%s" % (label, block(path, meta, body, root)))

    text = "\n\n".join(parts)
    if len(text) > MAX_TOTAL:
        text = text[:MAX_TOTAL].rstrip() + "\n" + SKIP_HINT
    return text


def main(argv):
    # Human/debug mode: `intent-context.py --check [dir]` prints the plain text.
    if "--check" in argv:
        target = argv[argv.index("--check") + 1] if len(argv) > argv.index("--check") + 1 else os.getcwd()
        text = build_text(target, False)
        if text:
            print(text)
        else:
            print("(nothing to inject)")
        return

    try:
        raw = sys.stdin.read()
    except Exception:
        return
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except ValueError:
        payload = {}

    event = str(payload.get("hook_event_name") or "")
    cwd = payload.get("cwd") or os.getcwd()

    if event in CLAUDE_EVENTS:
        text = build_text(cwd, first_prompt_from_transcript(payload.get("transcript_path")))
        if text:
            print(text)          # plain stdout: Claude Code adds it as context
        return

    # Hermes (pre_llm_call) and anything else that speaks {"context": ...}
    extra = payload.get("extra") or {}
    first_turn = bool(extra.get("is_first_turn")) or "--first-turn" in argv  # Pi passes a flag
    text = build_text(cwd, first_turn)
    if text:
        print(json.dumps({"context": text}))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception:
        sys.exit(0)
