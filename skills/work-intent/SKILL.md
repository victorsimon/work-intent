---
name: work-intent
description: "Use when starting or continuing real work in a project with a stored intent, or when the user asks to set, review, amend or drop one. A work intent is a written statement of what a piece of work is for, kept in the project at .intent/, that outlives the conversation: project-level (long-lived, changes rarely) and task-level (a ticket or spec, referenced by id, never copied). This skill establishes one by interviewing the user, then checks every delivery and every scope change against it, reporting each drift in three lines — Drift / Intent says / Reject or amend the intent? — and resolving it either as a rejection of the result (the task is re-requested with the drift named) or as an amendment of the stored intent, logged in the file's history. It never edits the intent silently. Triggers on: work intent, intent, intentionality, set the intent, what is this for, we are drifting, drift, scope creep, that is not what we agreed, reject the result, amend the intent, project intent, task intent, keep me honest, check against the intent."
user-invocable: true
argument-hint: "The project, task or ticket whose intent you want to set, review or amend"
---

# Work intent — keeping work to a written intention

A *work intent* is a written statement of what a piece of work is for, stored in the
project, that outlives the conversation and the agent. This skill is how to establish
one, check work against it, and respond when work drifts. It is judgement work: no API
calls, no services, one small file per intent.

Two levels: **project** (long-lived, changes rarely) and **task** (a ticket, issue or
spec — narrow and temporary). A task intent *refines* the project one; it never
contradicts it. A contradiction is itself a drift, reported before any work starts.

## When to use

- Work starts or continues in a project with a stored intent under `.intent/`.
- The user asks to set, change, review or discard an intent.
- You are about to deliver a result and must confirm it still serves the intent.
- Do **not** use it for one-line factual answers, quick lookups or chit-chat: the check
  costs a turn and finds nothing.
- Do **not** create an intent nobody asked for. Offer once, then drop it.

## Where intents live

At the project root: `.intent/`. It travels with the repository and shows up in
diffs, which is the point — an intent is part of the project.

- `project.md` — the project intent (`kind: project`).
- `<slug>.md` — task intents, `status: active` while they apply.

From the current directory, look upward for the nearest `.intent/` containing a project
intent or an active task. An empty or closed-task-only directory does not stop the search;
an active-task-only directory does. The search does not stop at a Git boundary.

`scripts/intent-context.py` can inject the selected intents when wired to a client; see
`references/wiring.md`. If injection is absent or unverified, read the files yourself.

### File shape

```markdown
---
kind: project          # project | task
slug: acme-web
updated: 2026-11-12
---
## Intent
One paragraph: what this work is for, in the user's words.

## Criteria
- Observable criteria a result can be judged against.
```

For a task add `status: active` (or `closed`), and `source:` naming the ticket or spec —
`source: linear ENG-412`, `source: spec docs/auth/jwt-spec.md`. Reference, never copy:
a copied ticket body goes stale and you end up enforcing a dead spec.

## Procedure

### 1. Establish (only when asked, or when work starts and there is none)

Ask, one question at a time, and stop as soon as the answer names a direction:

1. What is this work for — what must stay true when it is done?
2. What would make you say "this went somewhere else"?
3. What must not change or be broken along the way?

Write `project.md` from their words, not yours, and show it back verbatim. Done when
the file exists and the user has confirmed the paragraph.

### 2. Check (on every delivery, and when scope moves)

Compare the result or the procedure against the intent and its criteria. Check when:

- you deliver a result, a task, or a sub-task;
- the work acquires scope nobody asked for;
- the approach changes materially (new dependency, new file area, new system).

Skip the check on clarifications, one-line answers and intermediate tool chatter.
Done when you can state, in one line, whether the result serves the intent.

### 3. Report drift (three lines, no essay)

```
Drift: <observable fact, not an opinion>
Intent says: <the criterion or phrase it violates, quoted>
Reject or amend the intent?
```

The three labels are literal — the user answers them in one word. One drift per report:
never bundle three small ones into a paragraph.

### 4. Resolve

- **User rejects the result** — say what will be redone and why, re-request the task
  stating the intent and the specific drift that triggered the rejection, then redo it.
  Log the rejection in `## History` with date, drift and outcome.
- **User does not reject** — propose the concrete edit to the stored intent (the criterion
  that no longer holds, and its replacement). Apply it only after agreement, bump
  `updated:`, and log the change in `## History`.
- **No answer** — do not reject, do not edit. Continue, and leave the drift recorded as
  pending in `## History` so the next session sees it.

### 5. Close a task intent

Set `status: closed` when the task is done. Do not delete the file: the history is the
value. Project intents are closed only on explicit request.

## Pitfalls

1. **Editing the intent silently.** It is the contract; changing it without agreement
   turns every check into theatre. Always propose, never patch.
2. **Copying the ticket into the file.** Reference it by id, keep only the criteria you
   actually check.
3. **Turning the check into ceremony.** A three-line report on a trivial answer teaches
   the user to ignore the reports, and then the real one goes unnoticed.
4. **Creating intents unprompted.** A task intent without a ticket or spec exists only
   when the user asks for it.
5. **Judging style as drift.** "This is not how I'd write it" is not drift; "the page got
   heavier, the intent says it must not" is.
6. **Trusting the hook blindly.** A client may skip unapproved hooks. When in doubt,
   check the installed hook or read the files directly.

## Verification

- Read the intent file after writing it: the paragraph is the user's, the criteria are
  checkable, `updated:` is today.
- After a resolution, `## History` has a dated line naming the drift and the outcome.
- Run `python3 /path/to/work-intent/scripts/intent-context.py --check /path/to/project`
  to preview the lookup. It prints `(nothing to inject)` if nothing is selected. This
  does not check client registration, approval, or injection.
