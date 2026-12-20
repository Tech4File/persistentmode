# One round of persistent mode (Cline, Act mode)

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

## First: is this message work?

These rules are present on every message. That does not make every message a round.

- **Work request** — the user asks you to build, fix, change, continue or verify something, or answers your last
  follow-up question. Only then run the iteration below.
- **Conversation** — a greeting, a question, a design discussion, "hi", "thanks", "what does this file do".
  Answer in a few lines and stop. No file reads, no commands, no edits, no `.persistent-mode/` writes, no
  follow-up question. Say that you are ready and stop.

Never scan, list or "get oriented in" the project to prepare. A round reads only the files its step needs, and
only after the user asked for work. If a message could be either, a concrete instruction is work and a plain greeting is conversation.

Run this in **Act** mode. It is the closest thing Cline has to the Zoo mode: a named command you switch to.

1. Read `.persistent-mode/TASKS.md`, `.persistent-mode/STATE.md`, and the playbook named in `.persistent-mode/PLAYBOOK`
   (`.persistent-mode/playbooks/<name>.md`). If the folder is missing, work from the acceptance criteria and write
   "no playbook found" into `STATE.md`.
2. Pick the single next step: the earliest unmet criterion the playbook says comes now.
3. Read the files you are about to change. Make one small change.
4. Run the real check yourself: the command in `.persistent-mode/VERIFY_CMD`. Write the **full output** to
   `.persistent-mode/VERIFY.log`, overwriting the last run. Never ask the user to run it or paste it in.
5. Update `.persistent-mode/STATE.md`: iteration, files changed, verify pass/fail, the failing line, failed
   attempts and why, next step.
6. Finish with one line: `Round <N> done. Verify: PASS/FAIL. Next: <the single next step>.`

## Then, to keep going

Cline has no timed auto-continue, so pick one:

- Type `continue` (or run this workflow again). The state file is what makes this safe across a new chat.
- Or run the loop from a terminal, which does the timing itself:

  ```bash
  python3 .persistent-mode/loop/run_loop.py --preset cline --director --verify "$(cat .persistent-mode/VERIFY_CMD)"
  ```

## Stop, do not continue

- Verify passes and every criterion is ticked: write `DONE` to `.persistent-mode/STATUS`, stop.
- You claimed done twice and `VERIFY.log` still shows a failure: write the gap into `STATE.md`, stop.
- You are about to repeat a fix already listed as failed: write the honest blocker, stop.
- You cannot proceed without a decision or a credential: write `BLOCKED` plus the options, stop.

Never delete or weaken a test to make a check pass. A rate limit or 5xx is not a result: record it under
Interruptions and retry the same step.
