# Director pass (Cline, **Plan** mode)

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




## Scope and coverage

Judge two things every round: **scope** (was anything built that is not a criterion, a gate, or a fix for one?
name it; ideas go to `.persistent-mode/BACKLOG.md` unbuilt) and **coverage** (does `.persistent-mode/GATES`
actually verify the criteria, or does "it works" rest on the builder's word?).

## First: is this message work?

These rules are present on every message. That does not make every message a round.

- **Work request** — the user asks you to build, fix, change, continue or verify something, or answers your last
  follow-up question. Only then run the iteration below.
- **Conversation** — a greeting, a question, a design discussion, "hi", "thanks", "what does this file do".
  Answer in a few lines and stop. No file reads, no commands, no edits, no `.persistent-mode/` writes, no
  follow-up question. Say that you are ready and stop.

Never scan, list or "get oriented in" the project to prepare. A round reads only the files its step needs, and
only after the user asked for work. If a message could be either, a concrete instruction is work and a plain greeting is conversation.

Plan mode cannot edit files or run commands, which is exactly the constraint the Director needs.

1. Read `.persistent-mode/TASKS.md` and `.persistent-mode/STATE.md`.
2. Read `.persistent-mode/VERIFY.log` (the real last run, not the summary).
3. Read `.persistent-mode/prompts/director.md` and follow that format exactly.
4. Output the next round prompt in a single fenced block, ending with `NEXT_PROMPT:`.

Then switch to Act mode, run `/persistent-round.md`, and paste the `NEXT_PROMPT` block as the message.
