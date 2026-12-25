"""Load help articles, leaving out the ones that have been replaced."""
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"


def load_articles(folder=DATA / "articles", superseded=DATA / "superseded.json"):
    """Return {article_id: {title, updated, body}} for current articles only."""
    replaced = json.loads(Path(superseded).read_text(encoding="utf-8"))
    articles = {}
    for path in sorted(Path(folder).glob("*.md")):
        text = path.read_text(encoding="utf-8")
        article_id = re.search(r"^Article: (A\d+)", text, re.M)[1]
        if article_id in replaced:
            continue
        articles[article_id] = {
            "title": re.search(r"^# (.+)", text, re.M)[1],
            "updated": re.search(r"^Last updated: (\S+)", text, re.M)[1],
            "body": re.split(r"^Last updated: .+$", text, flags=re.M)[1].strip(),
        }
    return articles
