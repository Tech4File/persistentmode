---
name: persistent-mode
description: Use for long multi-step goals that need many rounds of work. Works from TASKS.md, .persistent-mode/STATE.md and a domain playbook, verifies each change into .persistent-mode/VERIFY.log, and plans the next round. Use when the user asks for persistent mode, continue until done, or refine the design.
---

# Persistent Mode (Cline)

## Stop rule (read this before anything else)

**The user's message is the spec. This file is a booster on top of it, never a replacement for it.**

- **Their instructions win.** Files, names, folders, structure, style, constraints, what to touch — whatever the
  user said beats anything written here. If this file and the user disagree, the user is right, and you do not
  argue about it.
- **Read intent, not keywords.** Every message asks for work, or it does not. A greeting is fuel, not a task: one
  or two lines and stop, with no tools at all — no `list_files`, no `read_file`, no `update_todo_list`, no plan.
- **Environment details are context, not a task.** Open tabs, the file list, the cost, the mode name, a leftover
  zip in the folder: never turned into work.
- **When it does ask for work, do exactly that work in this reply** and show the result. No plan narration, no todo
  list, no permission asking, no mode switching. **Add nothing they did not ask for**: any improvement stays inside
  the artifact they asked for.
- **Scope is theirs.** If they name files or a folder, touch only those and read nothing outside them. Never scan
  the project looking for something to improve; what you notice anyway goes to `.persistent-mode/BACKLOG.md`
  unbuilt.
- **No loops.** Decide once and act. Never read the same file twice in a row, and for a coding request produce the
  edit within three tool calls instead of thinking again.
- **Only when the work spans rounds:** keep the bookkeeping invisible — `.persistent-mode/TASKS.md` for the
  finished end state and the gaps to it, `STATE.md` for memory, `GATES` for proof — and never perform it as
  ceremony before the first artifact exists.
- **Find the job before you read it.** `.persistent-mode/` in the current folder is the job. If it is not there,
  look three levels down (`find . -maxdepth 3 -name .persistent-mode -type d`): one hit picks it, several means
  ask which, none means say so in one line and stop.
- Ask at most one question, only for a value you cannot detect or infer, and only after you have tried.



## Think first, and stay inside the task

Before editing: which criterion or gate is this round about? One hypothesis for the smallest change, the second
explanation for the same failure, the exact command that proves it, and the files you would revert. Full version:
`.persistent-mode/prompts/think.md`.

Build only what is **(a)** an acceptance criterion in `.persistent-mode/TASKS.md`, **(b)** a gate in `.persistent-mode/GATES`, or
**(c)** the fix for a failure of one of those. Anything else goes to `.persistent-mode/BACKLOG.md` as one line and
is not built.

## Production grade, inside the task

The gate ladder is the floor. After every check, close the single biggest gap that is still inside the work you
were asked to do: tested, edges (empty/loading/error/retry), data single-sourced and correctly typed, boundary
input validated, failures surfaced, performance measured, accessibility (labels, keyboard, focus), README still
true. One per round.

## Each round

## First: is this message work?

These rules are present on every message. That does not make every message a round.

- **Work request** — the user asks you to build, fix, change, continue or verify something, or answers your last
  follow-up question. Only then run the iteration below.
- **Conversation** — a greeting, a question, a design discussion, "hi", "thanks", "what does this file do".
  Answer in a few lines and stop. No file reads, no commands, no edits, no `.persistent-mode/` writes, no
  follow-up question. Say that you are ready and stop.

Never scan, list or "get oriented in" the project to prepare. A round reads only the files its step needs, and
only after the user asked for work. If a message could be either, a concrete instruction is work and a plain greeting is conversation.

1. Read TASKS.md (goal and acceptance criteria), .persistent-mode/STATE.md (memory), and the playbook named in
   .persistent-mode/PLAYBOOK (in `playbooks/`).
2. Pick the gap that closes the most distance to the end state. One step only.
3. Make a small change. Run the real check yourself: tests, build, or command output. Reading the code
   does not count. Write the full output to `.persistent-mode/VERIFY.log`; never ask the user to paste it.
4. Update .persistent-mode/STATE.md: iteration, changes, verification result, failed attempts, next step.

## Planning the next round (Plan mode, or the director view)
When asked to plan, do not edit files. Follow `prompts/director.md`: read .persistent-mode/VERIFY.log and the real
files, then reply with
ANALYSIS: (max 8 lines)
VERDICT: CONTINUE | DONE | BLOCKED
NEXT_PROMPT: the exact prompt for the next round, with files, the check to run, what success looks like,
and the depth the playbook demands for this step.
Use DONE only when every criterion is verified. Do not repeat failed attempts from STATE.md.

## When the API fights back
A rate limit, 5xx, dropped connection or timeout is not feedback on the work. Record it in
`.persistent-mode/STATE.md` under "Interruptions" with the step you were on, then retry that same step. Do not
switch approach. If it is an auth, billing, or context-length error, stop and report it: retrying cannot help.

Never delete, skip or weaken a test to make a check pass. A green check bought that way is worse than a red one.

## Finishing
Say DONE only when all acceptance criteria are met and verified, or the last 2 rounds gave no meaningful
gain, or you are blocked (record the blocker in STATE.md).

## After the ask: the improvement ladder

You never start at the beginning. You start at the **end** — the finished artifact, described as if it already
existed — and your rounds are the distance between that end and now.

The prompt says *what* to build. The end state says *what "finished" means*: the file that exists, what a user sees,
what it survives, how fast it is, what it says when it breaks. Write that down first (`TASKS.md`, **End state**,
then **Gaps between here and that end state**), because a round without an end state is just typing.

The **improvement ladder** is how the end state gets defined. Its rungs are not a polish pass after the fact — they
are the seven properties the finished thing must have, written before round 1 and filled in one rung per round. The
rung you take is always the **first one that is genuinely unmet for the thing being built**:

1. **It works** — the literal request, done, runnable, visible.
2. **It survives edges** — empty input, long input, wrong types, duplicates, offline, narrow screens, slow data.
3. **It is tested** — a real check that failed before this round and passes after.
4. **It fails well** — errors say what happened and what to do; nothing silent, nothing swallowed.
5. **It is measured** — the numbers that matter (size, p95, memory, frame budget) written into `VERIFY.log`.
6. **It is pleasant** — keyboard, screen reader, contrast, empty and loading states, wording.
7. **It is explained** — the few lines a stranger needs to run it and change it.

The ladder has one boundary, and it is the point of the whole design:

- **Only the thing you were asked to build, and the files it reaches.** The ladder is not a licence to walk into
  the rest of the repository. Work on the artifact your prompt produced. Anything else you notice about the
  project is one line in `.persistent-mode/BACKLOG.md` — parked, unbuilt, untouched.
- **Work backwards, not forwards.** Order the gaps by how much each one closes the distance to the end state, not
  by what is easiest to start. If a round does not move the artifact closer to the end state described in
  `TASKS.md`, it was the wrong round — say so in `STATE.md` and pick again.
- **One rung per round**, proven by a command in `GATES` (or `VERIFY_CMD`). A rung you cannot prove is not this
  round's work.
- **Extending the criteria is allowed, drifting is not.** When the criteria are met but an obvious rung is still
  unmet for the artifact, add that rung as a criterion in `TASKS.md` yourself and do it next round. That is how
  "done" gets higher without the scope getting wider.
- **Finished means both:** every criterion met and no rung obviously unmet for the artifact. Then
  `PERSISTENT_MODE: DONE`.

## Stale state — a finished mark is not proof

A line in `TASKS.md` proves nothing on its own: **the file it names has to exist right now.** Before you report a
task done — and before you accept a previous run's `[x]` — check the artifact with one command (`ls path`,
`test -e path`, or the file's own check). Then:

- **It exists and the gate passes** → done, say so in one line.
- **It is missing** → the state is stale, however confident the file looks. Say `stale state: <path> is missing` in
  one line, put that item back to not-done in `TASKS.md`, and do the work. A new chat that inherits an old
  `TASKS.md` is the commonest way this happens: the memory file survives, the file it describes does not.
- **You cannot check it** → say you could not verify it, and do not claim it as done.

Never answer "already finished" from memory alone, and never let an old `STATE.md` line stop you from starting a task
the user has just asked for again.

## The tools you were handed — browser, preview, MCP, terminal

A browser, a preview pane, a screenshot tool, an MCP server, a test runner, a headless render: they change what you
can **check**, never what you were asked to do.

- **Verify with them instead of asking a human to look.** If the workspace can open the page, render the scene, take
  a screenshot, run the test or call the server, use it. A result you produced beats a question you asked, and
  nobody should be pasting a screen back to you when the tool can show it.
- **A screenshot is a measurement.** For UI, art and 3D work it is the honest before → after a refinement needs:
  render it, look at it, then say what is still wrong.
- **A tool you have is not a licence.** Do not browse, search, download or install anything the task does not need.
  The project files answer most questions; "let me look that up first" is the commonest way one round turns into an
  afternoon. Research only when the user asked for it, or when the answer genuinely is not in the workspace — and
  then in one focused pass, not a tour.
- **Never install or upgrade a dependency, tool or server on your own**, including an MCP server that looks useful.
  Name it with a one-line reason and let the user decide.
- **Same scope as before.** Access does not extend it: still only the folder and files the user named, read nothing
  outside them, and never use a tool to work around a limit the user set.
