# Methodology — plan, implement in steps, summarize

Reusable workflow for multi-part assignments. It is the process used for
Day 2 (HTML parsing): first write a plan, implement it task by task with
tests, prove it with a demo, then record what was learned.

Use it for any assignment with several requirements, a new library, or more
than one file. For a one-line fix, skip it.

## When to use

- The spec has several independent requirements.
- There are unknown APIs or libraries to learn.
- The work will span multiple sessions or days.
- Someone else (or future you) must be able to review each step.

## The loop

1. **Read the assignment and extract requirements.**
2. **Design file boundaries and interfaces.**
3. **Write an implementation plan.**
4. **Get the plan approved before coding.**
5. **Execute one task at a time with TDD.**
6. **Report after each task.**
7. **Prove the result with a demo on real input.**
8. **Run the full verification.**
9. **Write the learnings summary.**
10. **Commit each task separately.**

---

## Step 1 — Extract requirements

Turn the prose spec into a checklist. For every bullet, write down:

- the observable behavior,
- the input that proves it,
- the test that would fail without it.

Example (Day 2):

| Requirement | Proof |
|---|---|
| Parse HTML into a dict | `parse_html` returns title, text, links, metadata |
| Absolute links | relative `page2` becomes `https://host/dir/page2` |
| Images/headings/tables/lists | exact extracted structures |
| Broken HTML must not crash | partial result + warning |
| Demo with statistics | real pages print counts and totals |

Do not start coding while any requirement has no proof.

## Step 2 — Design boundaries

Before naming tasks, decide:

- Which file owns each responsibility.
- Which public signatures other files will consume.
- Which existing behavior must stay unchanged.
- Which dependencies are already installed.

Write these down as interfaces in the plan. A task implementer sees only their
task; the interfaces section is how they learn names and types from neighbors.

Rule of thumb: one module per responsibility. Do not put parsing, HTTP, and
presentation in one file.

## Step 3 — Write the plan

Save it to `docs/superpowers/plans/YYYY-MM-DD-<feature>.md`. Use this header:

```markdown
# <Feature> Implementation Plan

**Goal:** one sentence.
**Architecture:** 2–3 sentences.
**Tech Stack:** languages, libraries, test runner.
**Spec:** where the assignment lives.

## Global Constraints
- versions, compatibility, naming rules, behavior that must not break.

## Review Focus
- five input classes or failure modes most likely to break the software.

## Tasks
### Task N: <component>
**Files:** create/modify/test paths.
**Interfaces:** consumes / produces exact signatures.
- [ ] write the failing test
- [ ] run it and confirm the expected failure
- [ ] implement the minimum
- [ ] run targeted tests
- [ ] run the full suite
- [ ] commit
```

A task is the smallest unit with its own test cycle and a reviewable result.
Fold setup and docs into the task that needs them; split only where a reviewer
could accept one task and reject its neighbor.

A step is one action with a checkable result. A test step names the test and
its assertions. A code step names the signature and file. Never write "handle
edge cases" or "add validation" without a test that defines the behavior.

Self-review the plan before showing it:

- every spec bullet maps to a task,
- every task has a test,
- names/types match between tasks,
- the plan is shorter than the code it describes.

## Step 4 — Approve before coding

Show the plan and ask for confirmation. Implementation starts with **Task 1**,
not with "a quick prototype". If the execution mode matters, choose it now:
one agent step by step, or a fresh subagent per task.

## Step 5 — Execute one task at a time (TDD)

For each task:

1. **Write one failing test.**
2. **Run it. Read the failure.** It must fail for the right reason:
   `ModuleNotFoundError`, `AttributeError`, wrong value — not a typo.
3. **Implement the minimum** that makes that test pass.
4. **Run the targeted tests.**
5. **Run the full suite.** A green file is not a green project.
6. **Commit only the task's files.**

Do not implement the next task while the current one is uncommitted. Do not
add behavior that no test requested.

If a test passes immediately, you are testing existing behavior. Either the
code already exists (find out why) or the test does not prove the new feature.

## Step 6 — Report after each task

A useful report answers:

- What changed, in which files.
- Why this design; what alternative was rejected.
- Which test failed first and why.
- The command and result that prove it now passes.
- The commit hash.

Stop at natural checkpoints so the human can ask questions. Two small tasks per
checkpoint is fine; a whole assignment in one dump is not.

## Step 7 — Prove it with a demo

Tests prove units. A demo proves the assignment.

- Run on real input, not only fixtures.
- Print the required fields per item and the aggregate totals.
- Keep the output small enough to read.
- Cover the interesting cases: success, non-2xx, delays, empty data.
- Verify the actual command the user will run, not a private helper.

Day 2 demo: `uv run hw2-day2` → 3/3 pages, 196 links, 5400 chars, 40 images.

## Step 8 — Full verification

Before saying "done":

- `pytest` (or the project's full suite) is green.
- The demo ran and its output matches the requirements.
- Day-1 behavior still works (`uv run hw2`).
- Worktree contains no unrelated changes.
- Every requirement from Step 1 has a task, a test, and a demo line.

Report the exact commands and results. Unverified claims do not count.

## Step 9 — Write the learnings summary

Append a new `# Day N — <topic>` section to `LEARNINGS.md`. Write concepts,
not a changelog:

- What surprised you.
- Which mechanism made it work.
- Which failure mode you now recognize.
- Measured numbers, if the task involved performance.
- What to try next.

Keep the same structure across days so the file stays scannable.

## Step 10 — Commit discipline

- One logical change per commit.
- Subject in imperative mood: `feat: add ...`, `fix: ...`, `docs: ...`.
- Body bullets: what and why, not a file list.
- Never commit another person's unrelated changes.
- Commit the plan and the learnings separately from code.

Day 2 history:

```
a4aa4fb docs: add Day 2 implementation plan
af6bb3b feat: add HTML parser core
b5beab5 feat: extract absolute links from HTML
16f38df feat: extract images, headings, tables and lists
be95f6c fix: return partial results for broken HTML
008aeaa feat: add fetch_and_parse to AsyncCrawler
335d29d feat: add Day 2 parsing demo
53d44f2 docs: add Day 2 learnings
```

## Definition of done

- [ ] Requirements table exists and every row is covered.
- [ ] Plan approved before implementation.
- [ ] Each task has a test that was seen failing first.
- [ ] Full suite green.
- [ ] Demo works on real input and shows the required output.
- [ ] No regression in earlier days.
- [ ] Learnings appended under a new day heading.
- [ ] Commits are small, named, and contain only intended files.

## Anti-patterns

- **Plan after code.** The plan becomes a description of what was built, not a
  decision about what to build.
- **Tests after implementation.** They pass immediately and prove nothing.
- **One giant task.** Nobody can review it; failures are hard to localize.
- **Vague steps.** "Handle errors" without a failing test hides the design.
- **Mocking the integration.** Use a local server or real input when possible.
- **Broad `except` inside logic.** Only acceptable at a boundary with external
  data; always log and return a defined partial result.
- **Demo that does not prove the claim.** Counts and statuses must come from the
  real run.
- **Mixing user changes into the commit.** Select the task's files explicitly.
- **Learnings as a diff.** Record concepts and measured effects instead.

## Starting a new day

Give this prompt to the assistant:

```text
Read the assignment. Extract a requirements table with a proof for each row.
Write an implementation plan to docs/superpowers/plans/YYYY-MM-DD-<name>.md
using METHODOLOGY.md. Do not write production code before I approve the plan.
Then execute one task at a time with TDD, report what changed and why after
each task, run the demo on real input, and append a new Day N section to
LEARNINGS.md at the end.
```

Short version: **requirements → plan → approval → red/green per task → demo →
full verification → learnings → commits.**
