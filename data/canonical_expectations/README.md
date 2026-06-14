# Canonical expectation fixtures

Golden **expected mistake edges** for development regression checks (`main.py` canonical diagnostics). These are **not** teacher-facing rubrics.

## Layout

| Path | When used |
|------|-----------|
| `by_task/<task_kind>.json` | Default for a single-skill drill file named after `task_kind` |
| `by_file/<stem>.json` | Overrides `by_task/` when the section export basename is `<stem>.txt` |
| `metadata/system_inefficiency.json` | SOE-only flags: inefficient work path per `(student, problem)` |

## JSON shape

Student → problem number (string) → expected edges:

```json
{
  "Alex Algebra": {
    "1": ["3x+9=24 -> 3x=16"],
    "2": []
  }
}
```

Optional causal/downstream partition (same parser as legacy Python dicts):

```json
{
  "Carol Calculus": {
    "3": {
      "first causal": ["a -> b"],
      "downstream": ["b -> c"]
    }
  }
}
```

Edges use the same string format as detected diagnostics (`from_step -> to_step`, or SOE combine labels).

## Loader

`assignment_taxonomy.diagnostics.canonical_expectations_loader` reads these files and resolves file vs task expectations.
