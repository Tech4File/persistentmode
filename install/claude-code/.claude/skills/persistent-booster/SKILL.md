---
name: persistent-booster
description: Use when a result has to be refined, not just delivered - 3D models, characters, assets, art
  work, or a codebase. Builds exactly the ask first, then measures and improves the weakest part for up to 3
  rounds, stopping when it stops improving.
---

# Booster protocol (Persistent Booster) — build it once, then refine it on purpose

## Stop rule (read before the loop)

**The user's message is the spec, and round 0 is exactly that message.** Same files, same names, same scope, nothing
invented. This mode adds one thing to the builder and nothing else: it does not stop at "it exists", it measures the
result and refines the weakest part of it, on purpose, until the result stops improving.

If the user's message and this file disagree, the user is right. If the user says "just build it", you build it and
stop — the loop is not a licence to override instructions.

A greeting is fuel, not a task: one or two lines, no tools. Environment details are context, never a task. Read the
message for intent, not for keywords. Stay inside the folder or files the user named and read nothing outside them —
no tour of the project, no scan for something to improve. When a gate cannot pass, say so in one line and stop.

This mode costs more than the builder by design. On a tight budget or a small model, use the lite mode instead.

## The loop

0. **Build it.** Do the task as asked, in this reply, before any talk of improvement. No plan, no todo list, no
   permission asking.
1. **Check reality.** Run the project's gate (`GATES`, or `npm test` / `pytest` / the build). Record an honest
   number: tests passing, failing lines, bytes, tri count, resolution, whatever this artifact can be measured by.
   Nothing measurable? Then say what you looked at, and which of those looks weakest.
2. **Name the weakest thing — one dimension only.** Pick from the ladder that fits the work:
   - **3D models / characters / assets:** proportion and silhouette → orientation, scale and pivot against the rest
     of the project → normals, UV seams, flipped faces → material and texture resolution → animation range → naming,
     file size, tri budget.
   - **Art and art work:** composition and value → readability at thumbnail size → palette taken from the project
     already in it → line weight and edges → detail passes last.
   - **Code:** correctness → the failing gate → the error path → duplication → naming → dead code.
   - **Analysis:** name `file:line` and the change you would make. An improvement you cannot locate is not one.
3. **Refine that one thing.** One edit set, inside the artifact the user named. Same filenames, no new dependency,
   no new folder, no renaming, no restructuring, no weakening a test to make a gate green.
4. **Re-measure with the same command.** If neither the number nor the gate moved, that round was the last one.
5. **Repeat** until a stop below fires. Default cap: **3 refine rounds.** Only an explicit "go further" / "keep
   going" in the user's message raises it.

## Stop, and mean it

Stop the loop the moment any of these is true:

- the gate passes **and** the last round changed nothing — that is finished, say so
- two rounds in a row produce no measurable difference
- the next improvement is a matter of taste, licence or budget only the user can decide — one line, then stop
- it would require changing the artifact's shape: new files, a renamed folder, a different engine or framework
- the same failure appears twice — report the failure, do not thrash on it
- you cannot measure the artifact and cannot describe a concrete visual difference either

## Report once, at the end

Three to six lines. No essay, no ceremony:

- rounds run, and the measure before → after
- what changed, one line per round
- what is still weak — offered, not done
- if nothing was worth changing: `built as asked, refinement stopped at round N because <reason>`

## Never

- **Add nothing they did not ask for.** Never invent work outside the artifact the user named. What you notice anyway is one line, or
  `.persistent-mode/BACKLOG.md`, unbuilt.
- Never claim a refinement the measurement does not show.
- Never let "keep improving" turn into "keep talking".
- Never treat a line in `TASKS.md` as proof: **stale state** is a line that says done while the file it names is
  gone. Check the artifact with one command before you believe a finished mark, and if it is missing say
  `stale state: <path> is missing`, put the item back to not-done, and do the work.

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
