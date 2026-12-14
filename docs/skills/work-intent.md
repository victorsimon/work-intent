# `/work-intent`

Stores a written intent for a piece of work and holds the work to it. The intent lives in
the project at `.intent/` — `project.md` for the long-lived one, one file per task
for tickets and specs — so it outlives the conversation and travels with the repository.
`/work-intent` establishes an intent by interviewing the user, then checks every delivery
(and every scope change) against it; when work drifts it reports the drift in three lines
and asks a single question, and it resolves the answer either as a rejection of the
result — the task is re-requested with the drift named — or as an amendment of the stored
intent, logged in the file's `## History`.

It ships one optional helper, `skills/work-intent/scripts/intent-context.py`, which
injects the stored intent into every turn when wired to a `UserPromptSubmit` hook. The
skill works without it; the wiring steps per client are in
`skills/work-intent/references/wiring.md`.

## Conventions

- Intents live in the consuming project, not in this repo: `.intent/project.md` and `.intent/<slug>.md` with `status: active`. This repo ships the method, never the content.
- A task intent **references** its ticket or spec by id (`source: linear ENG-412`) and stores only the criteria actually checked. Copying the ticket body is forbidden: it goes stale and the agent ends up enforcing a dead spec.
- A task intent refines the project intent, never contradicts it. A contradiction is a drift, reported before the first line of work.
- The drift report is exactly three lines — `Drift:` (observable fact), `Intent says:` (the criterion it violates, quoted), `Reject or amend the intent?` — and the labels are literal. One drift per report.
- **The stored intent is never edited silently.** A no-rejection answer is an invitation to *propose* the amendment; it lands only after agreement, with `updated:` bumped and the change logged in `## History`.
- No answer means no rejection and no edit: the drift is recorded as pending so the next session sees it.
- The check runs on deliveries, sub-task completions and scope changes — not on clarifications or one-line answers. A three-line report on a trivial answer trains the user to ignore the real one.
- Style is not drift. "This is not how I'd write it" is not; "the page got heavier, the intent says it must not" is.
- No intent is created unprompted. A task without a ticket or a spec gets one only when the user asks for it.
- The helper is optional and unregistered: nothing here installs a hook on your behalf. `references/wiring.md` explains how to attach it per client.
- The skill is a plain `SKILL.md` folder and installs into any Agent Skills client (`npx skills add victorsimon/work-intent --skill work-intent -g -a '*'`); most share `~/.agents/skills/`. Without a configured hook or extension, the agent reads `.intent/` when the skill loads.
