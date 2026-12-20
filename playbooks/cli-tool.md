# Playbook: CLI tool, library, or bot

## Stage ladder
1. **Runs.** Entry point works, `--help` is accurate, version flag, exit codes correct.
2. **Interface contract.** Arguments, flags, env vars, stdin/stdout/stderr, and exit codes written down
   before implementing more.
3. **Core logic as a library.** Pure functions in a module, the CLI is a thin shell over them, unit
   tested without spawning a process.
4. **Input handling.** Missing file, bad JSON, empty input, wrong type, huge input. Errors are messages
   with a next step, not tracebacks.
5. **Output modes.** Human-readable default, `--json` for machines, quiet mode, no color when piped.
6. **Idempotency and safety.** Dry-run flag, never destructive by default, confirmation for dangerous
   operations, atomic writes.
7. **Performance on realistic input.** Stream instead of loading it all, measure on a large input.
8. **Distribution.** Installable, single documented command, works on Linux and macOS, README with
   examples and a troubleshooting section.
9. **Observability.** `--verbose` logging to stderr, a log file option, errors include the command that
   failed.

## Quality bars
- Exit code 0 only on success; non-zero and distinct codes for usage errors vs failures.
- stdout is data, stderr is messaging. Piping to another tool must not break.
- No network or filesystem access in the tested layer.
- Every error message says what failed, what was expected, and what to do next.

## Verify ideas
1. Unit tests on the library layer.
2. Golden-file tests on stdout for a fixed input.
3. A shell script that runs the CLI end to end against temp fixtures.

## Common failure modes
- Logic inside `argparse`/`click` handlers, so nothing is testable.
- Tracebacks shown to users.
- Writes to cwd unexpectedly, or to a path outside the target.
- `--json` that emits colored, human text.
