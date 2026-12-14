# Wiring the skill into a client

The skill works on its own: an agent that loads it reads `.intent/` itself. The
optional hook injects selected intent when registered, approved where required, and
working. An absent injection is not evidence that the project has no intent.

`scripts/intent-context.py` speaks both protocols from one file and picks the right one
from the payload's `hook_event_name`:

| Client | Event | Output |
|---|---|---|
| Hermes Agent | `pre_llm_call` | `{"context": "..."}` on stdout |
| Claude Code | `UserPromptSubmit` | plain text on stdout |

The helper writes no system prompt or project files. It exits without blocking the
session on unexpected errors; a client can also time out or skip the hook.

## Installing everywhere (the `skills` CLI)

The skill is a plain folder with `SKILL.md`, so any client that understands Agent Skills
can take it. The [`skills` CLI](https://www.skills.sh) knows the install path for 70-odd
agents and does the copying:

```bash
npx skills add victorsimon/work-intent --skill work-intent -g -a '*'
npx skills add victorsimon/work-intent --skill work-intent -g -a codex -a pi -a opencode -a gemini-cli -y
```

Verified targets and where they land globally (from the CLI's own table):

| Agent | `--agent` | Global path |
|---|---|---|
| Codex, Pi, OpenCode, Gemini CLI, Cursor, Amp, Copilot, Deep Agents, Kilo, Droid, Antigravity | `codex`, `pi`, `opencode`, `gemini-cli`, `cursor`, `amp`, `github-copilot`, `deepagents`, `kilo`, `droid`, `antigravity` | `~/.agents/skills/` (shared) |
| Claude Code | `claude-code` | `~/.claude/skills/` |
| Hermes Agent | `hermes-agent` | `~/.hermes/skills/` |
| OpenHands, Qwen Code, Qoder, Goose, Crush, Kiro, Windsurf, Continue, Cline, Zed, Augment, Junie, Kode, Mux, Trae, Zencoder, Roo, Jaz… | see the CLI table | one directory each |

Anything not in that table still works: copy `skills/work-intent` into whatever directory
the agent reads skills from. Pi, for instance, can also take it per-invocation with
`--skill <path>`.

## Clients without a context hook

Three clients are known to fire a per-prompt hook that can add context (Hermes, Claude
Code and Pi, wired below). Everywhere else the skill is still fully functional — the agent
reads `.intent/` when it loads the skill — but the intent is not injected automatically.
Three ways to cover that gap, in order of preference:

1. **Point the client at the folder from its own instructions file** (`AGENTS.md`,
   `.cursor/rules`, `GEMINI.md`, `AGENTS.md` for Codex/Pi): one line saying the project
   keeps a work intent in `.intent/` and that `/work-intent` governs it.
2. **Use the script as a wrapper**: any client that lets a command run before a prompt can
   call `scripts/intent-context.py` and paste its stdout into the prompt.
3. **Nothing.** The skill's own step 1 reads the files; the only thing lost is the
   automatic injection.

## Hermes Agent

```bash
cp -R skills/work-intent ~/.hermes/skills/work-intent
cp skills/work-intent/scripts/intent-context.py ~/.hermes/agent-hooks/
chmod +x ~/.hermes/agent-hooks/intent-context.py
hermes config set hooks.pre_llm_call \
  '[{"command":"'"$HOME"'/.hermes/agent-hooks/intent-context.py","timeout":10}]'
```

Hermes refuses hooks it has not approved, and the desktop's gateway has no terminal to
ask — so record the consent once from a shell:

```bash
hermes --accept-hooks -z "ok"
hermes hooks doctor          # expect: allowlisted, script unchanged, valid JSON
```

The gateway re-reads hooks and the allowlist when a session is created or resumed.
Editing the script changes its mtime and voids the approval; run `hermes hooks revoke
<command>`, then `hermes --accept-hooks` again.

## Claude Code

```bash
cp -R skills/work-intent ~/.claude/skills/work-intent
mkdir -p ~/.claude/hooks
cp skills/work-intent/scripts/intent-context.py ~/.claude/hooks/
chmod +x ~/.claude/hooks/intent-context.py
```

Add to `~/.claude/settings.json` (merge with any existing `UserPromptSubmit` array —
this is your own configuration, so no approval step):

```json
{
  "hooks": {
    "UserPromptSubmit": [
      { "hooks": [ { "type": "command",
                     "command": "/Users/you/.claude/hooks/intent-context.py",
                     "timeout": 15 } ] }
    ]
  }
}
```

Two details that cost an afternoon if missed:

- `additionalContext` at the top level of the JSON output is **silently ignored**; it
  only counts inside `hookSpecificOutput`. This script prints plain text instead, which
  Claude Code adds to the prompt's context.
- There is no `is_first_turn`, so the "no intent stored" line is decided by counting user
  rows in `transcript_path`.

Claude Code saves injected context in the session transcript, so `--resume` replays what
the intent said at the time, not its current text.

## Pi

Pi has no shell hooks; it has TypeScript extensions. `scripts/pi-extension.ts` listens to
`before_agent_start` (fires before every user prompt), runs `intent-context.py` beside it
and adds the output to the turn as a hidden message. It finds the script relative to its
own file, so register it where the skill is installed instead of copying it. In
`~/.pi/agent/settings.json`:

```json
{ "extensions": ["~/.agents/skills/work-intent/scripts/pi-extension.ts"] }
```

Then `/reload` (or restart). To try it for one run: `pi -e <path>/pi-extension.ts`.

- Needs `python3` on `PATH`. Any failure (no Python, timeout, bad output) injects nothing.
- The injected message is stored in the session, like Claude Code's: `--resume` replays
  what the intent said at the time.

## Any other client

Register the script for the event that fires before a prompt is processed, wherever the
client lets you add context to the turn. Keep it non-blocking: a hook that stalls the
prompt is worse than no hook.

## Checking it works

```bash
python3 ~/.claude/hooks/intent-context.py --check /path/to/project
```

This previews lookup, not client registration or approval. No selected intent prints
`(nothing to inject)`. Verify fresh injection in the client before relying on it.

## Migrating project storage

Move the old `.hermes/intent/` directory to `.intent/` without editing its files. If
both exist, stop and compare them before moving anything. Update the installed skill
and any separately installed hook scripts in the same maintenance window; the new
reader only looks for `.intent/`. Installation paths under `~/.hermes/` and `~/.claude/`
do not change. Reapprove the updated Hermes hook and verify fresh injection before
resuming work.
