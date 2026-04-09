# CARGO_GG                  main

import time
import logging
logging.basicConfig(level=logging.INFO)
# change to logging.basicConfig(level=logging.DEBUG) to debug entire system

logger = logging.getLogger(__name__)
PRINT_FLAG = True
# set PRINT_FLAG=False to silence logger.info messages from domain classes.
TARGET_FILE = "data/algI_raw_section_assignments/SAMPLE_ASSIGNMENT.txt"

start = time.time()
logger.debug("main start")

from SectionGradebook import SectionGradebook

print(f"imports done: {time.time() - start:.2f}s")

section_gradebook = SectionGradebook(filename=TARGET_FILE, print_flag=PRINT_FLAG)
print(f"gradebook built: {time.time() - start:.2f}s")
print(section_gradebook)
section_gradebook.print_canonical_expectation_diagnostics()
section_gradebook.full_report()
print(f"full report done: {time.time() - start:.2f}s")

end = time.time()
print(f"executed in {end - start: .2f} seconds")