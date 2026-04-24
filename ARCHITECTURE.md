# CargoGetGraded — architecture (one page)

This doc is the **spine** of the repo: how data moves from a text export to Excel. Package-level modules own the canonical implementation; a few legacy root imports may still exist as compatibility shims.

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
    P[parsing/ProcessRawSectionAssignments]
  end
  subgraph grade["Grade"]
    SG[models/SectionGradebook]
    C[models/Classroom]
    SA[models/StudentAssignment]
    Pr[assignment_taxonomy/Problem]
    S[assignment_taxonomy/Step + math_engine/*]
    TA[transformation_assessment/TransformationAnalyzer]
    PM[mistake_processing/ProcessedMistakes]
  end
  subgraph out
    X[reporting/ExcelReport]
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

**Narrative:** `parsing/ProcessRawSectionAssignments.py` is the **only** module that reads the raw section assignment file. `models/SectionGradebook.py` loads that structured result **plus** the roster (`data/algI_roster.txt` today), builds one `models/Classroom.py` per class hour, then `full_report()` drives `reporting/ExcelReport.py` (one workbook per hour). Each `assignment_taxonomy/Problem.py` owns a linked list of `assignment_taxonomy/Step.py` nodes (equation, expression, or system-shaped work); step-to-step analysis runs through `transformation_assessment/*`, with filtered mistake metadata produced in `mistake_processing/ProcessedMistakes.py` for reporting.

---

## Layers (what to open when)

| Layer | Module(s) | Responsibility |
|--------|-----------|----------------|
| Entry / dev harness | `main.py` | Wires `TARGET_FILE`, logging flags, optional canonical diagnostics vs `--quiet`. |
| Section orchestration | `models/SectionGradebook.py` | Roster + `load_section_work`, task rubric hooks, `full_report`. |
| Raw text → trees | `parsing/ProcessRawSectionAssignments.py` | Section file layout: HW/ICW/EXAM, `Class:`, names, problems, `Task:` lines. |
| Single-class helpers | `models/ClassAssignments.py` | Reusable split of **one** class file (`load_class_work`, etc.); shares task-line rules with the section parser — **not** the main section I/O layer. |
| Task vocabulary | `tasks/MathTask.py`, `tasks/MathLinePolicy.py` | Valid `task_kind` strings, normalization, and step-line expansion policy. |
| Model graph | `models/Classroom.py`, `models/Student.py`, `models/StudentAssignment.py` | Students → assignments → problems → steps; see `models/Classroom.py` for the aggregate diagram. |
| Assignment taxonomy | `assignment_taxonomy/Problem.py`, `assignment_taxonomy/Step.py` | Build problem-step graph and attach per-edge analysis context. |
| Transformation assessment | `transformation_assessment/TransformationAnalyzer.py`, `transformation_assessment/Transformation.py`, `transformation_assessment/*TransitionResult.py` | Compare consecutive steps and produce normalized transition judgments. |
| Math primitives | `math_engine/Equation.py`, `math_engine/Expression.py`, `math_engine/SystemOfEquations.py` | Parse/manipulate symbolic forms used by step and transition analyzers. |
| Mistake post-processing | `mistake_processing/ProcessedMistakes.py` | Filter/normalize raw mistake edges into teacher-facing mistake sets. |
| Teacher artifact | `reporting/ExcelReport.py` | Build/save workbooks; invoked from `models/SectionGradebook.full_report`. |

---

## Cross-cutting rules

- **Canonical diagnostics** (`models/SectionGradebook.print_canonical_expectation_diagnostics`) compare expected vs detected mistake edges for **fixture** data — development only, not part of the teacher-facing path.
- **SymPy / `latex2sympy2`** sit behind `math_engine/Equation.py` / `math_engine/Expression.py` (and systems); cold import cost is why the first run feels slow.

For setup, flags, and sample paths, see **README.md**.
