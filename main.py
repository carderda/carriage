# CARGO_GG                  main

import argparse
import glob
import logging
import os
import time

from caching.TransitionCacheService import TransitionCacheService

# Default section export and roster for local runs (override when grading another file).
_REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
TARGET_FILE = os.path.join(
    _REPO_ROOT,
    "data",
    "algI_raw_section_assignments",
    "solve_for_variable.txt",
)
ROSTER_FILE = os.path.join(_REPO_ROOT, "data", "algI_roster.txt")




def _parse_args():
    p = argparse.ArgumentParser(
        description="CargoGetGraded: grade a LaTeX section export → teacher Excel."
    )
    g = p.add_mutually_exclusive_group()
    g.add_argument(
        "--quiet",
        action="store_true",
        help="Minimal console output: WARNING logs only, no canonical diagnostics.",
    )
    g.add_argument(
        "--debug",
        action="store_true",
        help="DEBUG logging everywhere that respects the log level (very noisy).",
    )
    p.add_argument(
        "--soe-debug",
        action="store_true",
        help="Print read-only system-equation attribution traces for mismatches.",
    )
    return p.parse_args()


def main():
    args = _parse_args()
    if args.debug:
        logging.basicConfig(level=logging.DEBUG)
    elif args.quiet:
        logging.basicConfig(level=logging.WARNING)
    else:
        logging.basicConfig(level=logging.INFO)

    logger = logging.getLogger(__name__)
    print_flag = not args.quiet

    start = time.time()
    logger.debug("main start")
    TransitionCacheService.set_active_scope("Algebra_I")

    if args.quiet:
        print(
            "Loading libraries and gradebook (cold start is often ~5-10s; SymPy dominates)…",
            flush=True,
        )

    from assignment_taxonomy.diagnostics import print_canonical_expectation_diagnostics
    from models.SectionGradebook import SectionGradebook

    if not args.quiet:
        print(f"imports done: {time.time() - start:.2f}s")
        print(f"Input section export: {os.path.abspath(TARGET_FILE)}")

    section_gradebook = SectionGradebook(
        filename=TARGET_FILE,
        roster_path=ROSTER_FILE,
        print_flag=print_flag,
    )
    if not args.quiet:
        print(f"gradebook built: {time.time() - start:.2f}s")
        print(section_gradebook)
    diagnostics_start = time.time()
    if not args.quiet:
        print_canonical_expectation_diagnostics(
            section_gradebook, debug_system=args.soe_debug
        )
        print(f"diagnostics done: {time.time() - diagnostics_start:.2f}s")

    report_start = time.time()
    section_gradebook.full_report()

    base = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base, "outputs")
    paths = sorted(
        p
        for p in glob.glob(os.path.join(out_dir, "*.xlsx"))
        if not os.path.basename(p).startswith("~$")
    )
    rel = [os.path.relpath(p, base) for p in paths]

    if not args.quiet:
        print(f"report generation done: {time.time() - report_start:.2f}s")
        print(f"full report done: {time.time() - start:.2f}s")
        if rel:
            print("Excel written:", ", ".join(rel))
        else:
            print("Excel written: (none under outputs/ — check full_report / errors)")

    print(f"executed in {time.time() - start:.2f}s")


if __name__ == "__main__":
    main()
