# CargoGetGraded — architecture (one page)

This doc is the **spine** of the repo: how data moves from a text export to Excel. Package-level modules own the canonical implementation.

**Scope:** Work arrives as **LaTeX** (e.g. after OCR). This codebase does **not** perform OCR. It grades structured text and writes **`.xlsx`** under `outputs/`. A separate **`teacher_ui/`** prototype (JS) is for assignment setup only — not part of the grading pipeline below.

**Batch shape:** one section assignment export + one roster file → one run → one workbook per class hour in that section.

---

## End-to-end flow

```mermaid
flowchart LR
  M[main.py]
  TC[caching/TransitionCacheService]

  subgraph inputs [Inputs]
    A[Section text file]
    R[Roster file]
  end
  subgraph parse [Parse I/O boundary]
    P["parsing/ProcessRawSectionAssignments"]
  end
  subgraph grade [Grade]
    SG["models/SectionGradebook"]
    C["models/Classroom"]
    SA["models/StudentAssignment"]
    Pr["assignment_taxonomy/Problem"]
    S["assignment_taxonomy/Step + math_engine/*"]
    TA["transformation_assessment/TransformationAnalyzer"]
    PM["mistake_processing/ProcessedMistakes"]
  end
  subgraph out [Output]
    X["reporting/ExcelReport"]
  end

  M --> SG
  M -->|set_active_scope| TC

  R --> SG
  A --> P
  P --> SG

  SG --> C
  C --> SA
  SA --> Pr
  Pr --> S

  Pr -.->|get_or_compute| TC

  S --> TA
  TA --> PM
  C --> X
```

### Entry: `main.py` (what actually starts)

On each process run, **`main`** does two different jobs up front:

1. **`M --> SG` (orchestration)** — After logging/CLI setup, `main` imports `SectionGradebook` and constructs it with **`TARGET_FILE`** (the current assignment export). That construction triggers parsing of **`A`** and a **single** read/parse of **`R`** into SG’s in-memory roster map. `main` then optionally runs canonical diagnostics and always calls **`full_report()`** on that gradebook (Excel under `outputs/`).

2. **`M --> TC` (cache scope, not memo “warmth”)** — **`TransitionCacheService.set_active_scope(...)`** runs **before** the `SectionGradebook` import in `main.py`. It does **not** load transition results from disk and does **not** pre-compute any step pair. What it does is set a **string key** (`_active_scope`, e.g. `Algebra_I`) so every later **`get_or_compute_*`** knows **which LRU bucket** to use. For that scope it may **create empty** per-namespace LRU stores the first time that scope is touched—still **no cached payloads** until the first miss fills them. So **`main` initializes “where memoization will go,” not “what is memoized.”** Parallel `Classroom` workers call **`set_active_scope`** again with the same string so child processes see the same bucket (`models/Classroom.py`).

**Memoization during grading (dotted edges in the diagram):** **`Problem`** is the orchestration point for **`get_or_compute_*`** (step-pair transitions, including work that delegates into **`math_engine/*`**). On a hit, return a cached transition payload; on a miss, run **`compute_fn`** (which constructs `TransformationAnalyzer` and does SymPy work), then **store** the serialized result. **`Step`** does not call the cache directly—there is intentionally **no** `S → TC` edge.

### How to read the diagram

- **Two inputs, two roles:**
  - **`R`** — Teacher **section roster** (names by hour). Assume fixed. Out of scope today: allow for updates to **`R`** (add / remove / transfer student)
  - **`A`** — **Per-assignment** LaTeX-style export (a new file for each graded assignment).
  - Both are merged **when `SectionGradebook` is constructed** (one read of each into **`SG`** for that run). On disk, both still go through **`parsing/ProcessRawSectionAssignments`** (`load_section_work` / `load_roster`); the diagram stresses **document lifecycle**, not hiding that helper.

- **Solid `S → TA`:** consecutive-step **analysis** (the graded transformation story).

- **Dotted `Pr → TC`:** optional **memo** on transition payloads (keys derived from step / equation materialization under **`Problem`** and **`math_engine/*`**). Not a separate “Step-owned” cache layer—**`Step`** does not point at **`TC`** in the diagram on purpose.

**Narrative:** `parsing/ProcessRawSectionAssignments.py` is the **only** module that **opens** raw **`A`** and **`R`** on disk. **`SectionGradebook`** is where the **per-run assignment tree** and the **roster snapshot** are joined. SG seeds task rubrics on **`Problem`**, builds one **`Classroom`** per hour (workers inherit the same cache scope string), then **`full_report()`** drives **`reporting/ExcelReport.py`**. Filtered mistake metadata lands in **`mistake_processing/ProcessedMistakes.py`** for reporting.

---

## Layers (what to open when)

| Layer                     | Module(s)                                                                                                                                              | Responsibility                                                                                                                                                                                                                                              |
| ------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Entry / dev harness       | `main.py`                                                                                                                                              | Wires `TARGET_FILE`, logging flags, `TransitionCacheService.set_active_scope` (before `SectionGradebook` import), optional canonical diagnostics vs `--quiet`.                                                                                              |
| Section orchestration     | `models/SectionGradebook.py`                                                                                                                           | Join section export + roster, `full_report`. Task rubric seeding via `tasks/section_task_rubric.py`.                                                                                                                                                        |
| Raw text → trees          | `parsing/ProcessRawSectionAssignments.py`                                                                                                              | Section file layout: HW/ICW/EXAM, `Class:`, names, problems, `Task:` lines; shared helpers for roster file I/O used by SG.                                                                                                                                  |
| Single-class helpers      | `models/ClassAssignments.py`                                                                                                                           | Reusable split of **one** class file (`load_class_work`, etc.); shares task-line rules with the section parser — **not** the main section I/O layer.                                                                                                        |
| Task vocabulary           | `tasks/MathTask.py`, `tasks/MathLinePolicy.py`                                                                                                         | Valid `task_kind` strings, normalization, and step-line expansion policy.                                                                                                                                                                                   |
| Model graph               | `models/Classroom.py`, `models/Student.py`, `models/StudentAssignment.py`                                                                              | Students → assignments → problems → steps; see `models/Classroom.py` for the aggregate diagram.                                                                                                                                                             |
| Assignment taxonomy       | `assignment_taxonomy/Problem.py`, `assignment_taxonomy/Step.py`                                                                                        | Build problem-step graph and attach per-edge analysis context.                                                                                                                                                                                              |
| Transformation assessment | `transformation_assessment/TransformationAnalyzer.py`, `transformation_assessment/Transformation.py`, `transformation_assessment/*TransitionResult.py` | Compare consecutive steps and produce normalized transition judgments.                                                                                                                                                                                      |
| Math primitives           | `math_engine/Equation.py`, `math_engine/Expression.py`, `math_engine/SystemOfEquations.py`                                                             | Parse/manipulate symbolic forms used by step and transition analyzers.                                                                                                                                                                                      |
| Transition memoization    | `caching/TransitionCacheService.py`                                                                                                                    | Scoped LRU for transition payloads; **`get_or_compute_*`** is driven from **`Problem`** with keys built from step pairs and related **`math_engine/*`** objects. **`Classroom`** only forwards **active scope** into worker processes—no cache reads there. |
| Mistake post-processing   | `mistake_processing/ProcessedMistakes.py`                                                                                                              | Filter/normalize raw mistake edges into teacher-facing mistake sets.                                                                                                                                                                                        |
| Teacher artifact          | `reporting/ExcelReport.py`                                                                                                                             | Build/save workbooks; invoked from `models/SectionGradebook.full_report`.                                                                                                                                                                                   |
| Teacher setup (prototype) | `teacher_ui/index.html`                                                                                                                                | Assignment-type / task-kind UI; outputs a text template for the parser — outside the grade path above.                                                                                                                                                      |

---

## Repo layout (high level)

```text
CargoGetGraded/
├── main.py                             # demo entry: cache scope, gradebook, diagnostics, Excel
├── models/                             # SectionGradebook, Classroom, Student*, assignments
├── parsing/
│   └── ProcessRawSectionAssignments.py # only layer that reads raw section + roster files
├── assignment_taxonomy/                # Problem / Step graph, operations, rubric hooks
├── math_engine/                        # Equation, Expression, SystemOfEquations
├── transformation_assessment/          # consecutive-step analysis → transition judgments
├── mistake_processing/                 # mistake edges filtered for teacher-facing reporting
├── reporting/
│   └── ExcelReport.py                  # workbook build / save → outputs/
├── caching/
│   └── TransitionCacheService.py       # scoped LRU for transition payloads (Problem-driven)
├── tasks/                              # MathTask (task_kind), MathLinePolicy
├── teacher_ui/
│   └── index.html                      # prototype assignment initializer (not in grade path)
├── core/                               # shared errors
├── tests/
├── requirements.txt
├── data/                               # roster + section fixtures (SAMPLE_ASSIGNMENT.txt, …)
├── docs/sample_output/                 # committed .xlsx previews
└── outputs/                            # generated; gitignored
```

---

## Cross-cutting rules

- **Canonical diagnostics** (`assignment_taxonomy.diagnostics.print_canonical_expectation_diagnostics`) compare expected vs detected mistake edges for **fixture** data — development only, not part of the teacher-facing path.
- **SymPy / `latex2sympy2`** sit behind `math_engine/Equation.py` / `math_engine/Expression.py` (and systems); cold import cost is why the first run feels slow.

For setup, flags, and sample paths, see **README.md**.