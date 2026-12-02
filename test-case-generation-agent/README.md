# Test Case Generation Agent

A small command-line agent that reads product and technical documents and generates manual test cases with Claude. Give it a Product Requirements Document (PRD), a Functional Specification Document (FSD), a Technical Specification Document (TSD) and user stories, and it returns traceable positive, negative, boundary and edge test cases as CSV or JSON.

## How it works

1. **Collect.** The agent reads every `.md` or `.txt` file you pass in, and labels each one as a PRD, FSD, TSD or user story from its file name.
2. **Extract requirements.** Claude pulls atomic, testable requirements out of all the documents, merges overlaps between them, and records which document each one came from.
3. **Design tests.** Claude applies classic test design techniques to each requirement: equivalence partitioning (EP), boundary value analysis (BVA), decision tables (DT), state transitions (ST) and error guessing (EG).
4. **Report gaps.** Ambiguities and contradictions between documents are listed as gaps instead of being guessed at.

The response is constrained with a JSON schema (structured outputs), so every test case has the same fields and the CSV is always well-formed.

## Setup

```bash
cd test-case-generation-agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-key-here
```

## Usage

Run it on the sample documents:

```bash
python generate_test_cases.py sample-docs/ --key KAN-6 --out test_cases.csv
```

Options:

| Option | Default | Meaning |
|--------|---------|---------|
| `inputs` | (required) | Files or folders to read |
| `--key` | `DEMO-1` | Story key used in IDs, e.g. `AUTH-42` gives `TC-AUTH42-001` |
| `--out` | `test_cases.csv` | Output path |
| `--format` | `csv` | `csv` or `json` (JSON also includes the extracted requirements and gaps) |
| `--effort` | `high` | How much reasoning Claude spends: `low`, `medium`, `high`, `xhigh`, `max` |
| `--story-out` | (none) | Also write the story as `00-user-story.md` for agentic-qa-orchestrator (see below) |
| `--story-url` | `-` | Story URL for that file's header, for example a Jira `/browse/KAN-6` link |

A summary prints to the terminal when it finishes, for example:

```
Requirements: 14
Test cases:   41
By type:      boundary=9, edge=8, negative=12, positive=12
By priority:  P1=23, P2=15, P3=3
Gaps found in the documents:
  - AC-3 limits the postal code to 5-10 characters, but the FSD only says it is required.
```

## Output columns

| Column | Description |
|--------|-------------|
| `storyKey` | The `--key` value |
| `id` | `TC-<KEY>-nnn` |
| `title` | One-line description of the behaviour under test |
| `requirementIds` | Requirements the case covers, joined with `\|` |
| `sourceDocs` | Documents the case was derived from |
| `type` | `positive`, `negative`, `boundary` or `edge` |
| `technique` | `EP`, `BVA`, `DT`, `ST` or `EG` |
| `priority` | `P1`, `P2` or `P3` |
| `preconditions`, `steps`, `tags` | Lists joined with `\|` |
| `testData` | Single-line JSON with placeholder values |
| `expected` | One concrete, observable result |
| `automatable` | `true` for deterministic P1 cases |

## Sample documents

`sample-docs/` holds a short set for checkout on [Sauce Demo](https://www.saucedemo.com), story `KAN-6`:

- `prd_checkout.md`: why checkout matters, scope and the success measure
- `fsd_checkout.md`: the checkout steps, required fields and their exact error messages
- `tsd_checkout.md`: page URLs, `data-test` ids and how totals and tax are calculated
- `user_story_checkout.md`: the story with acceptance criteria AC-1 to AC-5

A few details are planted on purpose: guest checkout is out of scope, the tax rule is stated loosely ("about 8%"), and AC-3 sets a postal code length limit that the FSD does not mention and the live site does not enforce. Expect them to show up as gaps, boundary cases and, later, a real test failure.

## Feeding agentic-qa-orchestrator

The agent can start the QA pipeline in agentic-qa-orchestrator. With `--story-out` it also writes the story in that repo's `00-user-story.md` format (handoff contract, section 1), copied verbatim from the user story document:

```bash
python generate_test_cases.py sample-docs/ --key KAN-6 \
  --out ../agentic-qa-orchestrator/artifacts/KAN-6/00-draft-test-cases.csv \
  --story-out ../agentic-qa-orchestrator/artifacts/KAN-6/00-user-story.md
```

Then, in the orchestrator repo, run `/qa-orchestrator artifacts/KAN-6/00-user-story.md`.

The CSV from this agent is a first draft for comparison only. `qa-testcase-generator` still writes the official `02-test-cases.csv`, and the reviewer and Gate 1 still apply. Output files are never read back as inputs, even when they sit inside an input folder.

## Using your own documents

Name the files so the type is clear (`prd_*.md`, `fsd_*.md`, `tsd_*.md`, `user_story_*.md`). Export Word or Confluence pages to Markdown first. If a run stops with "output was cut off", split the documents into smaller sets, one feature at a time.

## Notes

- The agent uses the `claude-opus-5-5` model with adaptive thinking, and streams the response to avoid timeouts on large document sets.
- Server-side fallbacks are enabled, so if a safety classifier declines a request it is retried on another model.
- Test data uses placeholders only. Review generated cases before adding them to a test management tool.
