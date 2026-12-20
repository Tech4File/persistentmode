# Playbook: generic

Use when the project fits no other playbook. The Director should still be specific: it names files,
commands, and a measurable success condition every round.

## Stage ladder
1. **Baseline.** Something runs, and the current behaviour is measured or described. A failing check
   exists before work starts, so progress is visible.
2. **Contract.** Write down what "done" means in checkable terms: inputs, outputs, limits, errors.
3. **Smallest end-to-end slice.** One path from input to output, working and verified.
4. **Core logic isolated.** The part that can be wrong lives in its own module, testable on its own.
5. **Error and edge cases.** Empty, huge, malformed, duplicate, concurrent, interrupted.
6. **Quality bar.** The specific bar for this domain: performance number, accuracy, readability,
   accessibility, or reliability target.
7. **Packaging and docs.** A fresh clone can run it using only the README.
8. **Polish.** The remaining 10% that a user actually notices.

## Verify ideas
1. An automated check that fails today and must pass: a test, a build, a lint, a diff against expected output.
2. A command whose output can be read and judged (counts, timings, sizes), not a screenshot.
3. A manual script of 3 steps anyone can repeat, as a last resort.

## Rules for the Director
- One measurable outcome per round, stated as a command or a test result.
- If two rounds in a row produce no measurable change, change the approach, not the wording.
- Prefer deleting scope over faking progress.
