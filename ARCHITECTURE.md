# CargoGetGraded — architecture (one page)

This doc is the **spine** of the repo: how data moves from a text export to Excel. Module-level banners fill in ownership and edge cases.

**Scope:** Work arrives as **LaTeX** (e.g. after OCR). This codebase does **not** perform OCR or host a teacher UI; it grades structured text and writes **`.xlsx`** under `outputs/`.

---

## End-to-end flow

```mermaid
flowchart LR
  subgraph inputs
    A[Section text file]
    R[Roster file]
  end
  subgraph parse["Parse (I/O boundary)"]
    P[ProcessRawSectionAssignments]
  end
  subgraph grade["Grade"]
    SG[SectionGradebook]
    C[Classroom]
    SA[StudentAssignment]
    Pr[Problem]
    S[Step / Equation / Expression]
    TA[TransformationAnalyzer]
    PM[ProcessedMistakes]
  end
  subgraph out
    X[ExcelReport]
  end
  A --> P
  R --> SG
  P --> SG
  SG --> C
  C --> SA
  SA --> Pr
  Pr --> S
  S --> TA
  TA --> PM
  C --> X
```

**Narrative:** `ProcessRawSectionAssignments` is the **only** module that reads the raw section assignment file. `SectionGradebook` loads that structured result **plus** the roster (`data/algI_roster.txt` today), builds one `Classroom` per class hour, then `full_report()` drives `ExcelReport` (one workbook per hour). Each `Problem` owns a linked list of `Step` nodes (equation, expression, or system-shaped work); step-to-step analysis produces `Transformation` / mistake metadata summarized as `ProcessedMistakes` for reporting.

---

## Layers (what to open when)

| Layer | Module(s) | Responsibility |
|--------|-----------|----------------|
| Entry / dev harness | `main.py` | Wires `TARGET_FILE`, logging flags, optional canonical diagnostics vs `--quiet`. |
| Section orchestration | `SectionGradebook.py` | Roster + `load_section_work`, task rubric hooks, `full_report`. |
| Raw text → trees | `ProcessRawSectionAssignments.py` | Section file layout: HW/ICW/EXAM, `Class:`, names, problems, `Task:` lines. |
| Single-class helpers | `ClassAssignments.py` | Reusable split of **one** class file (`load_class_work`, etc.); shares task-line rules with the section parser — **not** the main section I/O layer. |
| Task vocabulary | `MathTask.py` | Valid `task_kind` strings and normalization. |
| Domain graph | `Classroom.py` (comment tree) | Students → assignments → problems → steps; see that file for the full aggregate diagram. |
| Grading core | `Problem.py`, `Step.py`, `Transformation*.py`, `TransformationAnalyzer.py`, `Equation.py`, `Expression.py`, `SystemOfEquations.py` | Parse lines into symbolic objects, compare successive steps, classify mistakes. |
| Teacher artifact | `ExcelReport.py` | Build/save workbooks; invoked from `SectionGradebook.full_report`. |

---

## Cross-cutting rules

- **Canonical diagnostics** (`SectionGradebook.print_canonical_expectation_diagnostics`) compare expected vs detected mistake edges for **fixture** data — development only, not part of the teacher-facing path.
- **SymPy / `latex2sympy2`** sit behind `Equation` / `Expression` (and systems); cold import cost is why the first run feels slow.

For setup, flags, and sample paths, see **README.md**.
