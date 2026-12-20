# Modes, rules and playbooks: what is what

The honest answer to "is it just a mode?": a mode is the *identity and permissions*, and rules are *what it must
do*. Zoo Code loads both, from different places, at different times. This page is the map.

## Zoo Code load order (from their docs)

Zoo assembles the system prompt from every source below, in this order. Nothing overrides anything else: it is a
concatenation, ordered. Later sections win when two instructions conflict in practice.

| # | Source | Where | Scope |
|---|---|---|---|
| 1 | Global instructions | Prompts tab → "Custom Instructions for All Modes" | every mode, every project |
| 2 | **Mode instructions** | `customInstructions` in `.roomodes` / `custom_modes.yaml` | that mode only |
| 3 | **Mode rule directory** | `.roo/rules-{slug}/` (fallback `.roorules-{slug}`, `.clinerules-{slug}`) | that mode only |
| 4 | `.rooignore` notes | `.rooignore` | the project |
| 5 | **`AGENTS.md`** | workspace root, `roo-cline.useAgentRules` default **true** | **every mode** |
| 6 | Generic rules | `.roo/rules/` + `~/.roo/rules/` (fallback `.roorules`, `.clinerules`) | every mode |

So for our two modes:

```
Persistent Builder  = customInstructions (short essentials)
                    + .roo/rules-persistent-builder/auto-continue.md (the round protocol, long)
                    + AGENTS.md (shared rules, in every mode)
Persistent Director = customInstructions (short essentials)
                    + .roo/rules-persistent-director/director.md (the Director prompt)
                    + AGENTS.md
```

`groups: ["read"]` on the Director is not a rule, it is a **tool permission**: Zoo does not give it edit or
command tools at all. That is why the Director cannot quietly change code, whatever the model decides.

## So do I need the rules, or is the mode enough?

| You install | What you get | Enough? |
|---|---|---|
| Mode only (Import Mode without rules) | identity, permissions, short inline rules | **Almost.** It will do one round honestly, but the long protocol (how to end the loop, when to stop claiming done, the playbook it should read) is missing |
| Mode + its rules file | full round protocol, per mode | **Yes.** This is what `persistent-builder.yaml` imports: `rulesFiles` are written to `.roo/rules-{slug}/` |
| Mode + rules + `AGENTS.md` | also applies when you are in Code/Ask/Debug mode | **Recommended.** It is the cross-tool copy, and it is what makes the rules survive a mode switch |
| Playbooks in `.persistent-mode/playbooks/` | the Director can be domain-specific instead of generic | **Recommended**, and now included in `install/` |

## The catch nobody documents

`AGENTS.md` loads in **every** mode, not just ours. If you paste it in and then use Code mode for something else,
Zoo will still tell that session to keep a state file and run a verify command. Two ways to handle it:

- Keep it: the rules are written to be harmless in a normal chat (they say "if there is a `TASKS.md`…"). This is
  what I recommend, and it is why the file starts by describing the task contract.
- Or skip `AGENTS.md` and rely on the mode rules only. You then lose the rules the moment you switch to Code
  mode, which is fine for a short run and worse for a long one.

You can turn it off entirely with `"roo-cline.useAgentRules": false` in VS Code settings.

## The other tools, for contrast

| Tool | Mode/preset | Rules | Always-on shared file |
|---|---|---|---|
| **Zoo Code** | `.roomodes` custom modes (YAML or JSON) | `.roo/rules/`, `.roo/rules-{slug}/` | `AGENTS.md` (default on) |
| **Kilo Code** | `.kilo/agents/*.md` with `permission:` denials | `.kilo/rules/` | `AGENTS.md` |
| **Cline** | Plan and Act modes (built in) + skills | `.clinerules/` or `AGENTS.md` | `AGENTS.md` |
| **Claude Code** | skills and hooks, no modes | `CLAUDE.md`, skill body | `CLAUDE.md` (imports `AGENTS.md` with `@AGENTS.md`) |
| **Cursor** | no modes; rules only | `.cursor/rules/*.mdc` (`.mdc` required) | `AGENTS.md` |
| **Copilot** | no modes | `.github/copilot-instructions.md` | `AGENTS.md` |
| **Gemini CLI** | no modes | `GEMINI.md` | only if listed in `context.fileName` |
| **Devin/Windsurf** | no modes | `.devin/rules/`, legacy `.windsurf/rules/` | `AGENTS.md` |
| **Antigravity** | workflows (`/name`) + skills | `.agents/rules/` (needs trigger), `AGENTS.md` | `AGENTS.md` |

Only Zoo and Kilo give you a **read-only planner** as a first-class preset. Everywhere else the Director is a
prompt you paste, or a plan mode you switch to by hand.

## How to check it actually loaded

Ask the agent, in a fresh chat, before giving it any work:

> What repository rules do you have loaded right now, and from which files? List the file paths.

A working install names `AGENTS.md`, `.roo/rules-persistent-builder/auto-continue.md`, and the playbook. A generic
"best practices" answer means nothing loaded, and the mode is running on its own habits.

## If a file is missing

The rules degrade instead of breaking: if `.persistent-mode/playbooks/` is absent, the round protocol says to work
from the criteria in `TASKS.md` and record in `STATE.md` that no playbook was found. A hand install that copies
only the mode still works; it is just less specific.
