#!/usr/bin/env python3
"""Test case generation agent.

Reads product and technical documents (PRD, FSD, TSD, user stories) and asks
Claude to derive manual test cases: positive, negative, boundary and edge cases,
each traced back to a requirement in the source documents.

Usage:
    python generate_test_cases.py sample-docs/ --key KAN-6 --out test_cases.csv
    python generate_test_cases.py prd.md fsd.md --key PROJ-123 --format json

With --story-out it also writes the story as a contract-valid
00-user-story.md (agentic-qa-orchestrator handoff contract, section 1), so the
orchestrator can start Phase 1 on that file.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import anthropic

MODEL = "claude-opus-5-5"
SUPPORTED_SUFFIXES = {".md", ".txt", ".markdown"}

DOC_TYPE_HINTS = {
    "prd": "Product Requirements Document",
    "fsd": "Functional Specification Document",
    "tsd": "Technical Specification Document",
    "story": "User Story",
    "user-story": "User Story",
    "user_story": "User Story",
}

CSV_COLUMNS = [
    "storyKey", "id", "title", "requirementIds", "sourceDocs", "type",
    "technique", "priority", "preconditions", "steps", "testData",
    "expected", "tags", "automatable",
]

STORY_SCHEMA = {
    "type": "object",
    "description": "The user story, copied verbatim from the user story document (fall back to the PRD only for fields the story lacks).",
    "properties": {
        "summary": {"type": "string", "description": "One-line story title, without the key."},
        "description": {"type": "string", "description": "The story narrative (As a ... I want ... so that ...), verbatim."},
        "acceptanceCriteria": {
            "type": "array",
            "description": "Acceptance criteria in source order, verbatim, one per item, without any 'AC-n:' prefix.",
            "items": {"type": "string"},
        },
        "type": {"type": "string", "description": "Issue type, usually Story."},
        "priority": {"type": "string", "description": "Priority as written in the source, or '-'."},
        "status": {"type": "string", "description": "Status as written in the source, or '-'."},
        "components": {"type": "array", "items": {"type": "string"}},
        "labels": {"type": "array", "items": {"type": "string"}},
        "linkedIssues": {
            "type": "array",
            "description": "Linked issues as 'KEY (relation): summary'.",
            "items": {"type": "string"},
        },
    },
    "required": [
        "summary", "description", "acceptanceCriteria", "type", "priority",
        "status", "components", "labels", "linkedIssues",
    ],
    "additionalProperties": False,
}

TEST_CASE_SCHEMA = {
    "type": "object",
    "properties": {
        "story": STORY_SCHEMA,
        "requirements": {
            "type": "array",
            "description": "Atomic, testable requirements extracted from the documents.",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "statement": {"type": "string"},
                    "sourceDoc": {"type": "string"},
                    "priority": {"type": "string", "enum": ["P1", "P2", "P3"]},
                },
                "required": ["id", "statement", "sourceDoc", "priority"],
                "additionalProperties": False,
            },
        },
        "testCases": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "requirementIds": {"type": "array", "items": {"type": "string"}},
                    "sourceDocs": {"type": "array", "items": {"type": "string"}},
                    "type": {"type": "string", "enum": ["positive", "negative", "boundary", "edge"]},
                    "technique": {"type": "string", "enum": ["EP", "BVA", "DT", "ST", "EG"]},
                    "priority": {"type": "string", "enum": ["P1", "P2", "P3"]},
                    "preconditions": {"type": "array", "items": {"type": "string"}},
                    "steps": {"type": "array", "items": {"type": "string"}},
                    "testData": {"type": "string", "description": "Compact single-line JSON object, or {}"},
                    "expected": {"type": "string"},
                    "tags": {"type": "array", "items": {"type": "string"}},
                    "automatable": {"type": "boolean"},
                },
                "required": [
                    "title", "requirementIds", "sourceDocs", "type", "technique",
                    "priority", "preconditions", "steps", "testData", "expected",
                    "tags", "automatable",
                ],
                "additionalProperties": False,
            },
        },
        "gaps": {
            "type": "array",
            "description": "Ambiguities, contradictions between documents, or untestable statements.",
            "items": {"type": "string"},
        },
    },
    "required": ["story", "requirements", "testCases", "gaps"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """You are a senior QA engineer. You turn product and technical documents into precise manual test cases.

Work in two passes:
1. Extract atomic, testable requirements from every document. Give each an id REQ-01, REQ-02, ... and record which document it came from. Where the PRD, FSD and TSD describe the same behaviour, merge them into one requirement and note the most specific source.
2. Write test cases for those requirements.

Coverage:
- Every testable requirement gets at least one positive and one negative case.
- Add boundary cases (min-1, min, max, max+1) for every numeric, length, count or time limit.
- Add edge cases where they apply: empty or blank input, whitespace, special characters, unicode, very long input, repeated submission, concurrency, expired or already-used state.
- Choose techniques deliberately and record one per case: EP (equivalence partitioning), BVA (boundary values), DT (decision table), ST (state transition), EG (error guessing).
- Each case checks exactly one behaviour. No duplicates.

Quality:
- Steps are ordered, atomic, imperative, one action each ("Click 'Submit'").
- Exactly one concrete, observable expected result. Never write "works properly", "as expected", "correctly" or "successfully" without saying what is observed.
- testData uses placeholders such as {"user":"valid_user"}; never real credentials or personal data.
- Priority follows the requirement; negative and edge cases of a P1 requirement may be P2.
- automatable is true only for P1 cases that can be scripted deterministically.
- Only test behaviour the documents state. When a document is ambiguous or two documents disagree, record it in gaps instead of guessing.

Also fill in `story` from the user story document. Copy text verbatim: do not rewrite, summarise or renumber it. Use "-" for a field the documents do not give, and empty lists for missing components, labels or linked issues."""


def classify_doc(path: Path) -> str:
    stem = path.stem.lower()
    for hint, label in DOC_TYPE_HINTS.items():
        if hint in stem:
            return label
    return "Supporting document"


def collect_docs(inputs: list[str], exclude: set[Path] | None = None) -> list[Path]:
    exclude = exclude or set()
    paths: list[Path] = []
    for item in inputs:
        p = Path(item)
        if p.is_dir():
            paths.extend(sorted(f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in SUPPORTED_SUFFIXES))
        elif p.is_file():
            paths.append(p)
        else:
            sys.exit(f"error: {item} is not a file or directory")
    # Never read back our own outputs when they are written next to the inputs.
    paths = [p for p in paths if p.resolve() not in exclude]
    if not paths:
        sys.exit("error: no .md or .txt documents found in the inputs")
    return paths


def build_user_message(docs: list[Path], story_key: str) -> str:
    parts = [f"Story key: {story_key}\n\nGenerate test cases from these documents.\n"]
    for doc in docs:
        parts.append(
            f'<document name="{doc.name}" type="{classify_doc(doc)}">\n'
            f"{doc.read_text(encoding='utf-8')}\n</document>"
        )
    return "\n\n".join(parts)


def generate(docs: list[Path], story_key: str, effort: str) -> dict:
    client = anthropic.Anthropic()
    # Streaming avoids HTTP timeouts on long outputs. Server-side fallbacks
    # retry on another model if a safety classifier declines the request.
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=64000,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=SYSTEM_PROMPT,
        thinking={"type": "adaptive"},
        output_config={
            "effort": effort,
            "format": {"type": "json_schema", "schema": TEST_CASE_SCHEMA},
        },
        messages=[{"role": "user", "content": build_user_message(docs, story_key)}],
    ) as stream:
        response = stream.get_final_message()

    if response.stop_reason == "refusal":
        sys.exit("error: the model declined this request")
    if response.stop_reason == "max_tokens":
        sys.exit("error: output was cut off; split the documents into smaller sets")

    text = next(b.text for b in response.content if b.type == "text")
    result = json.loads(text)

    prefix = "TC-" + story_key.replace("-", "")
    for n, case in enumerate(result["testCases"], start=1):
        case["id"] = f"{prefix}-{n:03d}"
        case["storyKey"] = story_key
    return result


def write_csv(result: dict, out: Path) -> None:
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for case in result["testCases"]:
            row = {}
            for col in CSV_COLUMNS:
                value = case.get(col, "")
                if isinstance(value, list):
                    value = "|".join(str(v).replace("|", "/") for v in value)
                elif isinstance(value, bool):
                    value = str(value).lower()
                row[col] = value
            writer.writerow(row)


def _cell(value: str) -> str:
    value = " ".join(str(value).split())
    return value.replace("|", "/") or "-"


def render_story(story: dict, story_key: str, url: str) -> str:
    """Render 00-user-story.md in the orchestrator's contract format (section 1)."""
    fetched_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = [
        ("Key", story_key),
        ("Summary", story["summary"]),
        ("URL", url),
        ("Type", story["type"] or "Story"),
        ("Priority", story["priority"]),
        ("Status", story["status"]),
        ("Components", ", ".join(story["components"])),
        ("Labels", ", ".join(story["labels"])),
        ("Fetched at", fetched_at),
    ]
    lines = [f"# {story_key}: {' '.join(story['summary'].split())}", "", "| Field | Value |", "|-------|-------|"]
    lines += [f"| {name} | {_cell(value)} |" for name, value in rows]
    lines += ["", "## Description", story["description"].strip() or "-", "", "## Acceptance Criteria"]
    criteria = [re.sub(r"^\s*AC-\d+\s*[:.)-]\s*", "", c).strip() for c in story["acceptanceCriteria"]]
    criteria = [" ".join(c.split()) for c in criteria if c]
    if criteria:
        lines += [f"- AC-{n}: {c}" for n, c in enumerate(criteria, start=1)]
    else:
        lines.append("- (none provided)")
    lines += ["", "## Linked Issues"]
    lines += [f"- {' '.join(i.split())}" for i in story["linkedIssues"]] or ["- (none)"]
    return "\n".join(lines) + "\n"


def summarize(result: dict) -> str:
    cases = result["testCases"]
    by_type: dict[str, int] = {}
    by_priority: dict[str, int] = {}
    for c in cases:
        by_type[c["type"]] = by_type.get(c["type"], 0) + 1
        by_priority[c["priority"]] = by_priority.get(c["priority"], 0) + 1
    covered = {r for c in cases for r in c["requirementIds"]}
    uncovered = [r["id"] for r in result["requirements"] if r["id"] not in covered]
    lines = [
        f"Requirements: {len(result['requirements'])}",
        f"Test cases:   {len(cases)}",
        "By type:      " + ", ".join(f"{k}={v}" for k, v in sorted(by_type.items())),
        "By priority:  " + ", ".join(f"{k}={v}" for k, v in sorted(by_priority.items())),
    ]
    if uncovered:
        lines.append("Uncovered:    " + ", ".join(uncovered))
    if result["gaps"]:
        lines.append("Gaps found in the documents:")
        lines.extend(f"  - {g}" for g in result["gaps"])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate test cases from PRD/FSD/TSD/user story documents.")
    parser.add_argument("inputs", nargs="+", help="Document files or folders (.md, .txt)")
    parser.add_argument("--key", default="DEMO-1", help="Story key used in test case IDs (default: DEMO-1)")
    parser.add_argument("--out", default="test_cases.csv", help="Output file (default: test_cases.csv)")
    parser.add_argument("--format", choices=["csv", "json"], default="csv")
    parser.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"], default="high")
    parser.add_argument(
        "--story-out",
        help="Also write the story as a contract-valid 00-user-story.md for agentic-qa-orchestrator, "
        "e.g. ../agentic-qa-orchestrator/artifacts/KAN-6/00-user-story.md",
    )
    parser.add_argument("--story-url", default="-", help="Story URL for the 00-user-story.md header (default: -)")
    args = parser.parse_args()

    out = Path(args.out)
    story_out = Path(args.story_out) if args.story_out else None
    exclude = {out.resolve()} | ({story_out.resolve()} if story_out else set())
    docs = collect_docs(args.inputs, exclude)
    print(f"Reading {len(docs)} document(s): " + ", ".join(d.name for d in docs), file=sys.stderr)
    result = generate(docs, args.key, args.effort)

    out.parent.mkdir(parents=True, exist_ok=True)
    if args.format == "json":
        out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    else:
        write_csv(result, out)
    print(summarize(result), file=sys.stderr)
    print(f"Wrote {out}", file=sys.stderr)
    if story_out:
        story_out.parent.mkdir(parents=True, exist_ok=True)
        story_out.write_text(render_story(result["story"], args.key, args.story_url), encoding="utf-8")
        print(f"Wrote {story_out}", file=sys.stderr)


if __name__ == "__main__":
    main()
