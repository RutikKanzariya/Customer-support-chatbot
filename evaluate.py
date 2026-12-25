#!/usr/bin/env python3
"""Score the last run against hand-written expectations in eval/expected.csv.

This is a screen, not proof: it checks the status, the sources and key facts.
Read the answers too.
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def failures(expected, reply):
    found = []
    if reply["status"] not in expected["status"].split("/"):
        found.append(f"status {reply['status']}, expected {expected['status']}")
    missing = set(filter(None, expected["must_cite"].split(";"))) - set(reply["article_ids"])
    if missing:
        found.append(f"did not cite {sorted(missing)}")
    text = reply["answer"].lower()
    for group in filter(None, expected["must_contain"].split(";")):
        if not any(choice.lower() in text for choice in group.split("/")):
            found.append(f"answer lacks '{group}'")
    return found


def main():
    replies = json.loads((HERE / "output" / "details.json").read_text(encoding="utf-8"))
    with open(HERE / "eval" / "expected.csv", newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    passed = 0
    for row in rows:
        problems = failures(row, replies[row["id"]])
        passed += not problems
        if problems:
            print(f"{row['id']}: {'; '.join(problems)}")
    print(f"\nPassed {passed} of {len(rows)}")


if __name__ == "__main__":
    main()
