"""Run the tests and write evaluation/results/part5.md."""
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

code = subprocess.call([sys.executable, "-m", "pytest", "-q", "--junitxml=report.xml"])
cases = list(ET.parse("report.xml").iter("testcase"))
lines = [f"# Final evaluation ({date.today()})", "", "| Check | Result |", "|---|---|"]
passed = 0
for case in cases:
    bad = {child.tag for child in case} & {"failure", "error", "skipped"}
    passed += not bad
    lines.append(f"| {case.get('name')[5:].replace('_', ' ')} | {'FAIL' if bad else 'PASS'} |")
lines += ["", f"**{passed} of {len(cases)} passed.**"]
ai = Path("evaluation/results/part5_ai.md")
score = ai.read_text().strip().splitlines()[-1] if ai.exists() else "Not run."
lines += ["", "## AI commands", "", score]
out = Path("evaluation/results/final.md")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(lines) + "\n")
print(out.read_text())
sys.exit(code)
