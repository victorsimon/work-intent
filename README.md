# work-intent

A portable [Agent Skill](https://agentskills.io) for recording project and task intent
and checking work against it.

| Skill | What it does |
|---|---|
| [`work-intent`](skills/work-intent/SKILL.md) | Stores a written intent for a piece of work in the project (`.intent/`), then holds every delivery and scope change to it: reports drift in three lines and resolves it as a rejection of the result or an amendment of the stored intent — never silently. |

Per-skill detail lives in [`docs/skills/`](docs/skills/work-intent.md).

## Install

```bash
# one skill, every agent the CLI knows (Codex, Pi, OpenCode, Gemini CLI, Cursor, Amp,
# Copilot, Deep Agents, OpenHands, Qwen, Goose, Crush, Kiro, Windsurf, Cline, …)
npx skills add victorsimon/work-intent --skill work-intent -g -a '*'

# a few named agents
npx skills add victorsimon/work-intent --skill work-intent -g -a codex -a pi -a claude-code -a hermes-agent -y
```

From a local checkout:

```bash
npx skills add . --skill work-intent -g -a '*' --copy -y
```

Or copy the folder into whatever directory an agent reads skills from:

```bash
cp -R skills/work-intent ~/.claude/skills/work-intent     # Claude Code
cp -R skills/work-intent ~/.agents/skills/work-intent     # Codex, Pi, OpenCode, …
cp -R skills/work-intent ~/.hermes/skills/work-intent     # Hermes Agent
```

## The optional hook

`skills/work-intent/scripts/intent-context.py` can inject stored intent when the client
runs the hook. One helper, two output formats:

| Client | Event | Output |
|---|---|---|
| Hermes Agent | `pre_llm_call` | `{"context": "..."}` |
| Claude Code | `UserPromptSubmit` | plain text |
| Pi | `before_agent_start` | `{"context":"..."}` via `pi-extension.ts` |

Most clients have no per-prompt context hook; there the skill still works (the agent reads
`.intent/` when it loads), it just is not injected automatically. Wiring steps per
client, and the fallbacks for the rest, are in
[`skills/work-intent/references/wiring.md`](skills/work-intent/references/wiring.md).

## Layout

```
work-intent/
├── skills/
│   └── work-intent/
│       ├── SKILL.md                  # frontmatter + instructions
│       ├── references/wiring.md      # per-client hook registration
│       ├── scripts/intent-context.py
│       └── scripts/pi-extension.ts
├── docs/skills/work-intent.md        # conventions for the skill
└── tests/test_intent_context.py
```

`skills/` is the container the `skills` CLI walks (three levels deep, `skills/<name>/` or
`skills/<category>/<name>/`), so a new skill is a new folder there and nothing else.

## Test

```sh
python3 -m unittest discover -s tests
```

## License

MIT.
