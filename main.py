# CARGO_GG                  main

import time
start = time.time()

from SectionGradebook import SectionGradebook

print(f"imports done: {time.time() - start:.2f}s")

section_gradebook = SectionGradebook()
print(f"gradebook built: {time.time() - start:.2f}s")
print(section_gradebook)
section_gradebook.full_report()
print(f"full report done: {time.time() - start:.2f}s")

end = time.time()
print(f"executed in {end - start: .2f} seconds")