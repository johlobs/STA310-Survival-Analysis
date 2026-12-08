# build_topics.py
# Quarto pre-render script. Scans module*.qmd and lecture*.qmd for topic headings
# and writes _topics-data.html, a <script> that defines window.STA310_TOPICS.
# The dashboard and the sidebar counters read from it.
#
# Topic heading format (level 2 only):
#   ## 2.1 The Kaplan–Meier estimator {#t2-1 .topic flag="objective"}
#   ## L1.3 Something from lecture 1 {#l1-3 .topic flag="notes"}
#
# Flags: objective (syllabus learning outcome or a "learning goals" slide),
# keyq (instructor's question), notes (in the lecture notes), chapter (on the
# instructor's list of relevant book chapters), inferred (AI-inferred exam
# relevance), optional (beyond the course scope).
#
# Group numbers: theme pages use 1-10 (label T1), lectures use 11, 12, ... (label L1).
# Flag lab = practised in a computer exercise (cs1-cs3).

import glob
import json
import os
import re

HEADING = re.compile(r'^## (.+?)\s*\{#(\S+)\s+\.topic(?:\s+flag="(objective|keyq|notes|chapter|lab|inferred|optional)")?\s*\}\s*$')

here = os.path.dirname(os.path.abspath(__file__))
topics = []
pages = []

for path in glob.glob(os.path.join(here, "module*.qmd")):
    n = int(re.search(r"module(\d+)", path).group(1))
    pages.append((path, n, f"M{n}"))
for path in glob.glob(os.path.join(here, "theme*.qmd")):
    n = int(re.search(r"theme(\d+)", path).group(1))
    pages.append((path, n, f"T{n}"))
for path in glob.glob(os.path.join(here, "lecture*.qmd")):
    n = int(re.search(r"lecture(\d+)", path).group(1))
    pages.append((path, 10 + n, f"L{n}"))
pages.sort(key=lambda p: p[1])

for path, group, label in pages:
    page = os.path.basename(path).replace(".qmd", ".html")
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            m = HEADING.match(line.rstrip("\n"))
            if m:
                topics.append({
                    "id": m.group(2),
                    "title": m.group(1),
                    "lecture": group,
                    "label": label,
                    "page": page,
                    "flag": m.group(3) or None,
                })

out = os.path.join(here, "_topics-data.html")
with open(out, "w", encoding="utf-8") as fh:
    fh.write("<script>\nwindow.STA310_TOPICS = ")
    fh.write(json.dumps(topics, ensure_ascii=False, indent=1))
    fh.write(";\n</script>\n")

print(f"build_topics.py: {len(topics)} topics from {len(pages)} pages")
