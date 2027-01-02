"""Score the real AI on test sentences. Needs GROQ_API_KEY."""
import os
import time
from pathlib import Path

from bill_app.commands import groq_parser, messages

# sentence, expected actions as (action, {field: value})
CASES = [
    ("delete item 4", [("delete_row", {"target": "4"})]),
    ("remove serial number 12", [("delete_row", {"target": "12"})]),
    ("delete the dimmer", [("delete_row", {"target": "dimmer"})]),
    ("remove items 2 and 3", [("delete_row", {"target": "2"}), ("delete_row", {"target": "3"})]),
    ("add 50 Bags of cement at 1400", [("add_row", {"description": "cement", "quantity": "50", "rate": "1400"})]),
    ("add item paint, quantity 3, unit Gallons, rate 5600", [("add_row", {"description": "paint", "unit": "Gallons"})]),
    ("add lift rent, unit L/S, rate 20000, quantity 1", [("add_row", {"unit": "L/S", "rate": "20000"})]),
    ("set the rate of item 2 to 160", [("set_value", {"target": "2", "field": "rate", "value": "160"})]),
    ("change quantity of item 5 to 95", [("set_value", {"target": "5", "field": "quantity", "value": "95"})]),
    ("make the unit of item 9 Cft", [("set_value", {"target": "9", "field": "unit", "value": "Cft"})]),
    ("rename item 7 to Steel Door", [("set_value", {"target": "7", "field": "description", "value": "Steel Door"})]),
    ("the fan box rate is now 200", [("set_value", {"target": "fan box", "field": "rate", "value": "200"})]),
    ("add a column called Remarks", [("add_column", {"field": "Remarks"})]),
    ("remove the Remarks column", [("remove_column", {"field": "Remarks"})]),
    ("change the date to 05-01-2027", [("set_header", {"field": "date", "value": "05-01-2027"})]),
    ("bill number should be TEST-09", [("set_header", {"field": "bill_no", "value": "TEST-09"})]),
    ("set project to Model Town House", [("set_header", {"field": "project", "value": "Model Town House"})]),
    ("change client to Mr. Ali", [("set_header", {"field": "client", "value": "Mr. Ali"})]),
    ("delete item 1 and change date to 02-01-2027", [("delete_row", {"target": "1"}), ("set_header", {"field": "date"})]),
    ("what is the weather today", []),
]


def correct(commands, expected):
    return len(commands) == len(expected) and all(
        c.action == action and all(want.lower() in getattr(c, key).lower() for key, want in values.items())
        for c, (action, values) in zip(commands, expected))


parse = groq_parser(os.environ["GROQ_API_KEY"])
columns = ["S/No", "Description", "Quantity", "Unit", "Rate", "Amount", "Remarks"]
lines, passed = ["# Part 5 AI evaluation", "", "| Sentence | Result |", "|---|---|"], 0
for sentence, expected in CASES:
    try:
        commands = parse(messages(sentence, columns)).commands
        ok = correct(commands, expected)
        if not ok:
            print(sentence, "-> got:", commands)
    except Exception as error:
        print(sentence, "->", type(error).__name__, str(error)[:200])
        ok = False
    passed += ok
    lines.append(f"| {sentence} | {'PASS' if ok else 'FAIL'} |")
    time.sleep(7)  # stay under the free per-minute limit
score = passed / len(CASES)
lines += ["", f"**{passed} of {len(CASES)} correct ({score:.0%}). Target: 95%.**"]
Path("evaluation/results/part5_ai.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
