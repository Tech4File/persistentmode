# When things fail

A loop that assumes the API always answers is a demo, not a tool. This is every failure the mode expects,
how it notices, what it does, and what you should do.

## Provider and network

| What happens | How it is noticed | What the mode does | What you do |
|---|---|---|---|
| **Rate limit** (429, "too many requests", quota per minute, overloaded) | exit code non-zero and the output matches a rate-limit pattern | Waits, prints `RATE LIMIT hit`, and **retries the same round**. Wait doubles each time: 20s, 40s, 80s… capped at 300s, up to 6 retries | Nothing. If it happens every few rounds, lower the round frequency or raise your tier |
| **Server error** (500, 502, 503, 504) | same detection, transient patterns | Same as above with the same backoff | Nothing |
| **Connection reset / DNS / socket hang up** | transient patterns | Same | Check your connection if it repeats |
| **Request timed out, no output** | the process hit `--iter-timeout` | The round counts as a failure; two in a row stops the run. Timeouts also match the transient pattern, so a rate-limited model that hangs gets a retry first | Raise `--iter-timeout` for slow models, or lower your context |
| **Streaming cut off mid-answer** | non-zero exit, partial output | Recorded in `.persistent-mode/logs/run-*/iter-*.txt`; retried if transient | Read the log if the same round fails twice |
| **A retry storm** (it would wait forever) | `--max-retries` reached | Stops: "still failing after N retries. It is not a temporary error" | Read the last output tail it prints, then decide |

Every wait writes `.persistent-mode/PAUSED` while it is waiting and removes it afterwards, so you can tell
"thinking" from "waiting on the provider". `Ctrl+C` and `touch .persistent-mode/STOP` interrupt a wait.

## Credentials, billing, context

| What happens | Detection | What the mode does | What you do |
|---|---|---|---|
| **Bad or missing API key** (401, 403, invalid_api_key) | auth patterns | **Stops immediately.** Retrying cannot fix a wrong key. Writes `BLOCKED` and the reason to `.persistent-mode/STATUS` | Fix the key or the login, then start again |
| **Billing / hard quota** (402, insufficient_quota, payment required) | auth patterns | Stops immediately with the same message | Top up, or switch model |
| **Context overflow** ("maximum context length", "prompt is too long") | context patterns | Stops and tells you to start a new chat or run, so the memory file carries the work instead of the transcript | Start a fresh run. `STATE.md` is the handoff; that is exactly why it exists |
| **Model retired or unknown** ("model not found") | ordinary failure | Counts as a normal failure; two in a row stops | Check the model name in your CLI config |

## The agent itself

| What happens | Detection | What the mode does | What you do |
|---|---|---|---|
| **Says done, check fails, twice** | `PERSISTENT_MODE: DONE` while verify exits non-zero, counted | Stops: "called this finished 2 times while the check says otherwise" | Read `VERIFY.log`; the gap is the real task |
| **Repeats the same answer** | identical normalised output twice | Stops: "repeating itself instead of working" | Give it new information, or take the task over |
| **Director repeats its prompt** | identical `NEXT_PROMPT` twice | Stops: "has run out of ideas" | Change the task scope or the playbook |
| **Director says DONE while verify fails, twice** | verdict vs verify code | Stops: "cannot see the real state" | Check the Director can read `VERIFY.log`; then start a new run |
| **Director says `NO_PROGRESS`** | verdict | Stops cleanly | Decide: accept, or rewrite `TASKS.md` |
| **Edits files while playing the Director** | `git status` changes during the Director call | Prints a warning | Use a read-only mode (Zoo Director, Kilo `edit: deny`, Cline Plan mode) |
| **Deletes a test to make it pass** | forbidden in the rules, no automatic check | Not prevented | Run `--restore-round N`, and add a rule or a review step. This is the one thing worth reviewing by hand |

## Files and the machine

| What happens | Detection | What the mode does | What you do |
|---|---|---|---|
| **Half-rewritten files** after a crash or rate limit mid-edit | — | Before every round the changed files are copied into `.persistent-mode/checkpoints/round-NNN/` | `python3 .persistent-mode/loop/run_loop.py --restore-round N` |
| **A file deleted during a round** | reported by git at restore time | Restored from `HEAD` when the round is undone | Same command |
| **Two runs at once on one folder** | `.persistent-mode/LOCK` holds a pid | Second run refuses to start | Stop the first, or `--force` if the pid is dead |
| **Crash during a state write** | — | All state writes are atomic (temp file, then rename) | Nothing |
| **Disk full / permission denied** | OS error | The round fails like any other failure; two in a row stops | Fix the cause |
| **Machine sleeps / lid closes** | wall-clock time jumps past `--max-minutes` | Stops at the next check | Restart; the state file is intact |
| **IDE reload during an auto-continue run** | — | The timer is gone; nothing continues | Open a new chat with "Read TASKS.md and .persistent-mode/STATE.md, then continue." |

## What is deliberately not handled

- **Token and cost accounting.** The loop cannot read your provider bill. Set a spending limit at the
  provider and `--max-iterations` / `--max-minutes` here. Max Requests and Max Cost cover the IDE presets.
- **A model that ignores its instructions.** The rules are text. The verify gate and the repetition
  detectors are what catch the failure, not the wording of the rule.
- **Prompt-cache invalidation.** The prefix is kept stable on purpose, but nothing can force a cache hit.
- **Automatic retries inside the IDE.** Zoo's follow-up timer provides the wait; if the provider returns an
  API error, the agent must end the round with a retry question (the rule is in the round protocol). No
  tool in this project can silently re-send an API request from inside an extension.
