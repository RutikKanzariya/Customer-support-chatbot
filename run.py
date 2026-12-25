#!/usr/bin/env python3
"""Answer every question in data/questions.csv.  Usage: python3 run.py [--offline]"""
import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from bot.engine import Bot

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="do not use the AI model")
    args = parser.parse_args()
    bot = Bot(use_llm=False if args.offline else None)
    out = HERE / "output"
    out.mkdir(exist_ok=True)
    cache_file = out / "cache.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}

    with open(HERE / "data" / "questions.csv", newline="", encoding="utf-8") as handle:
        questions = list(csv.DictReader(handle))
    print(f"Mode: {bot.mode}")

    results = []
    for item in questions:
        # Cached AI replies let a rate-limited run continue where it stopped.
        key = hashlib.sha256((bot.mode + bot.system + item["question"]).encode()).hexdigest()
        reply = cache.get(key) if bot.use_llm else None
        if reply is None:
            try:
                reply = bot.answer(item["question"])
            except RuntimeError as error:
                sys.exit(f"Stopped at {item['id']}: {error}\nRun again to continue.")
            if bot.use_llm:
                cache[key] = reply
                cache_file.write_text(json.dumps(cache, indent=1), encoding="utf-8")
                print(f"  {item['id']} {reply['status']}")
        results.append((item["id"], reply))

    with open(out / "answers.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "answer", "article_ids"])
        writer.writerows((i, r["answer"], ";".join(r["article_ids"])) for i, r in results)
    (out / "details.json").write_text(
        json.dumps({i: r for i, r in results}, indent=1), encoding="utf-8")

    count = Counter(r["status"] for _, r in results)
    report = "\n".join([
        f"Mode:            {bot.mode}",
        f"Questions:       {len(results)}",
        f"Answered:        {count['answered'] + count['partial']} "
        f"({count['partial']} of them only in part)",
        f"Refused:         {count['refused']}",
        f"Could not answer: {count['not_covered']}",
        f"Blocked by checks: {sum('blocked' in r for _, r in results)} (counted above)",
    ])
    (out / "report.txt").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
