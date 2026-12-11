# Quinn Avery: independent acceptance reviewer workflow

| Field | Value |
| --- | --- |
| id | `reviewer_reports_acceptance_evidence` |
| persona | `quinn_avery` — Quinn Avery |
| role | Independent acceptance reviewer |

## Narrative

As Quinn Avery, I want a candidate’s acceptance report to distinguish measured results from unverified claims, so attractive output cannot hide a failed requirement. I read a frozen checklist, run its automated gates, inspect available visual evidence, and report passes, failures, and missing evidence without granting creative approval.

## Acceptance criteria

- REVIEWER_REPORTS_ACCEPTANCE_EVIDENCE-1: Every required criterion has an evidence reference or an explicit missing/unrun state.
- REVIEWER_REPORTS_ACCEPTANCE_EVIDENCE-2: Failed or missing mandatory gates prevent a completed verdict.
- REVIEWER_REPORTS_ACCEPTANCE_EVIDENCE-3: Advisory comments cannot override deterministic failures; visual approval requires visual evidence.

## Current status

Tests emit results, but no structured per-story acceptance report is implemented.

## Planned implementation

Define a typed local evidence/report model and aggregate required criteria; keep final creative approval distinct.

## Verification plan

Use a case matrix for pass/fail/unrun/missing/invalid evidence, plus a real failing subprocess. Proposed test: tests/test_acceptance_report.py.

Proposed test files above do not exist yet. See the [ordered plan](../../story-implementation-plan.md) and [persona catalogue](../../personas.md).
