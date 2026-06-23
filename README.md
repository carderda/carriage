# CargoGetGraded

**Carriage** — step-level algebra grading for middle/high school teachers.
Built by a former high school math teacher & UChicago Math graduate.
Ingests structured student work (post-OCR LaTeX),
flags mistake transitions with SymPy, and outputs teacher-facing Excel.

**Preview without installing:** [docs/sample_output/](docs/sample_output/)
**Architecture:** [ARCHITECTURE.md](ARCHITECTURE.md)

Grades handwritten algebra work that has already been turned into **LaTeX** (post OCR). The pipeline parses a section file, initializes each student step as an object, flags mistake transitions, and writes **teacher-facing Excel** workbooks (mastery-style columns, commentary, and room for links out to richer reports later).

---

## Role in the system

- **In:** one text file per section export — assignment header, class blocks, student names, numbered problems, optional `Task: …` lines, and math in `$$ … $$` (often `array` environments, one step per row).
- **Out:** `.xlsx` files under `outputs/` (one workbook per class hour in the section). The folder is gitignored so generated artifacts stay local.
- **Cross-check:** `main.py` can also print **canonical expectation diagnostics** (expected vs detected mistake edges) when the loaded file matches a fixture the repo knows about — useful for regression sanity, not something teachers run.

Downstream modules assume structured data after parsing; raw file I/O for assignments lives in `parsing/ProcessRawSectionAssignments.py`. The object hub for grading is sketched in `models/Classroom.py` (students → assignments → problems → steps → transformations / mistakes).

---

## Requirements

**Stack:** Python 3.9+, SymPy, latex2sympy2, openpyxl · **Tests:** `pytest tests/` (systems of equations regression)

- **Python:** 3.9+ recommended (matches how the project is exercised today).

Install dependencies from the repo root:
```bash
pip install -r requirements.txt
```

Direct dependencies are `sympy`, `openpyxl`, and `latex2sympy2` (plus whatever those packages pull in). Version pins are there so a fresh environment behaves like a known-good setup; you can relax pins if something conflicts on your machine.

---

## Quick start (demo path)

From the repo root:

```bash
python main.py              # default: timing, INFO logs, canonical diagnostics
python main.py --quiet      # minimal: one loading line, list of .xlsx written, total time
python main.py --debug      # default output shape + DEBUG logging (very noisy)
```

`--quiet` and `--debug` cannot be used together (the parser will error).

`main.py` uses **`TARGET_FILE`** inside the script (default `data/algI_raw_section_assignments/SAMPLE_ASSIGNMENT.txt`) — a sample section export with several students and classes. Sample data under `data/algI_*` matches an **Algebra I** pilot shape for 2026–2027; point `TARGET_FILE` at your own export when you wire in real assignments.

- **Default run:** root logger at `INFO` via `main.py`; `print_flag=True` still toggles per-object logging on downstream types (Classroom, Problem, etc.).
- **`--quiet`:** `WARNING` logs only, **no** canonical expectation dump, short “Wrote: …” summary. Good for screen recordings and low-noise replays.

Roster names and class-hour groupings come from **`data/algI_roster.txt`** (passed as `roster_path` from `main.py` into `SectionGradebook`). That file drives how student names land in the Excel roster columns. If a name appears in the assignment export but not in the roster for that hour, parsing may still proceed, but the teacher sheet is cleanest when the two stay aligned.

**New term / reset:** delete the generated workbooks under `outputs/` (for example remove `outputs/*.xlsx`) when you want a fresh Excel baseline for the year or semester, then run the pipeline again so `reporting/ExcelReport.py` can rebuild from the current roster and assignments.

**Sample Excel (no install required to preview):** committed copies of the three workbooks produced from the default sample live under **`docs/sample_output/`**. Open those if you want a static look before running locally; re-run `main.py` to regenerate fresh files under `outputs/`.

---

## Demo (live or recording)

Cold start is **import- and SymPy-heavy**; a gap of **roughly 10–25+ seconds** before the next line appears is normal. If you are **not** using `--quiet`, say something once during that pause, for example: *“Libraries and the computer algebra system are loading; first run after boot is the slow part.”* With **`--quiet`**, that same idea is printed for you as a single line at startup.

---

## Assignment file shape (summary)

The parser expects a predictable layout (details and edge cases live in the module docstring for `parsing/ProcessRawSectionAssignments.py`):

- File opens with something like `HW 1`, `ICW 2`, or `EXAM 1`.
- `Class: …` introduces a class hour; student blocks use `Name: …`.
- Problems are numbered (`1.`, `2.`, …).
- Optional `Task: <task_kind>` selects the rubric for that problem. If you omit it, a **single-skill drill file** can still infer a default from the filename (see `infer_task_kind_from_section_filename` in `tasks/section_task_rubric.py`).

Supported `task_kind` values (normalized in `tasks/MathTask.py`):

- `solve_for_variable`
- `simplify_expression`
- `reduce_fraction`
- `binomial_expansion`
- `factor_polynomial`
- `combine_like_terms`
- `solve_system_of_equations`

---

## Roadmap (context)

- **Near term:** `Task: <task_kind>` is expected to come from a small teacher-facing flow when an assignment is set up for grading, instead of hand-editing the export.
- **Longer term:** if AI joins the pipeline, task labeling might be inferred automatically — the main win would be removing manual labeling as a blocker to teacher workflow.

---

## Repo Layout (high level)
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
├── core/                               # shared errors
├── tests/
├── requirements.txt                    # pinned Python deps
├── ARCHITECTURE.md                     # pipeline overview (diagram + layers)
├── docs/
│   └── sample_output/                  # example .xlsx from default sample (static preview)
├── data/
│   ├── algI_roster.txt
│   └── algI_raw_section_assignments/   # fixtures & SAMPLE_ASSIGNMENT.txt
└── outputs/                            # generated; gitignored

___

## Debugging

- Run **`python main.py --debug`** for maximum log detail (`DEBUG` on the root logger). Same console structure as the default run (timing lines, canonical diagnostics, `print_flag=True` on the gradebook); only the log volume changes.
- Canonical diagnostics (`assignment_taxonomy.diagnostics.print_canonical_expectation_diagnostics`, invoked from `main.py`) run on the default and `--debug` paths only; they are a **dev harness**, not part of the teacher deliverable. Use **`--quiet`** when you want grading + Excel without that dump.

---

## License
Private.
