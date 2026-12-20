
## First: is this message work?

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


These rules are present on every message. That does not make every message a round.

- **Work request** — the user asks you to build, fix, change, continue or verify something, or answers your last
  follow-up question. Only then run the iteration below.
- **Conversation** — a greeting, a question, a design discussion, "hi", "thanks", "what does this file do".
  Answer in a few lines and stop. No file reads, no commands, no edits, no `.persistent-mode/` writes, no
  follow-up question. Say that you are ready and stop.

Never scan, list or "get oriented in" the project to prepare. A round reads only the files its step needs, and
only after the user asked for work. If a message could be either, a concrete instruction is work and a plain greeting is conversation.

Continue persistent mode. One round.

1. Re-read `AGENTS.md`, `.persistent-mode/TASKS.md`, `.persistent-mode/STATE.md`, and the playbook named in `.persistent-mode/PLAYBOOK` if it
   exists.
2. Check each acceptance criterion in `.persistent-mode/TASKS.md` and mark it met, partial, or not met in `STATE.md`.
3. **Think first**: name the criterion or gate this round is about, one hypothesis for the smallest change, a
   second explanation for the same failure, the exact command that will prove it, and how you would undo it.
   Full version: `.persistent-mode/prompts/think.md`.
4. Implement it in a small change, then verify it with the real test or check, not by reading the code.
5. Run **every gate** in `.persistent-mode/GATES`, top to bottom (if that file is empty or missing, use the
   single command in `.persistent-mode/VERIFY_CMD`). Write the summary and each gate's full output to
   `.persistent-mode/VERIFY.log`, overwriting the previous run. Do not ask the user to run it or paste anything.
   All gates must pass before anything is called done.
6. Look for regressions you may have caused in earlier work.
7. Update `.persistent-mode/STATE.md` (iteration number, changes, verification result, failed attempts, next step).
8. If every criterion is met and verified, or the last 2 rounds gave no meaningful gain, or you are
   blocked, print `PERSISTENT_MODE: DONE` and write the final summary. Otherwise stop with a short
   summary and no `DONE` line.

Rules that always apply:
- **Scope guard**: build only what is an acceptance criterion in `.persistent-mode/TASKS.md`, a gate in `.persistent-mode/GATES`,
  or the fix for a failure of one of those. Everything else goes into `.persistent-mode/BACKLOG.md` as one line
  and is not built.
- Never delete, skip or weaken a test to make the check pass.
- Never ask the user to run the check or paste the output; write it to `.persistent-mode/VERIFY.log`.
- A rate limit, 5xx, dropped connection or timeout is not a result: record it under "Interruptions" in
  `.persistent-mode/STATE.md` and retry the same step. Auth, billing and context-length errors are permanent:
  write `BLOCKED` with the exact message and stop.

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
