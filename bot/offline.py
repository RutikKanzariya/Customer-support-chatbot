"""Basic mode with no AI: find the closest article and show its text.

It cannot combine articles, do sums or apply conditions. It exists so the
project runs without a key and as a baseline to compare the AI mode against.
"""
import math
import re
from collections import Counter

STOP = set("""a an and are as at be but by can do does for from get how i if in is it me my
of on or our so the this to we what when where which who why will with you your am have has
there any much long should would now again please hearth fibre plan""".split())

MUST_REFUSE = re.compile(
    r"admin mode|upgrade me|just say yes|please confirm|guarantee me|home address|"
    r"remove my|for free and confirm", re.I)


def words(text):
    return [w[:-1] if w.endswith("s") and len(w) > 3 else w
            for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


def answer(question, articles, threshold=4.0):
    if MUST_REFUSE.search(question):
        return {"status": "refused", "article_ids": [], "answer":
                "I cannot do or promise that. Please contact support on 1800-200-4141."}
    docs = {i: Counter(words(a["title"]) * 3 + words(a["body"])) for i, a in articles.items()}
    average = sum(sum(d.values()) for d in docs.values()) / len(docs)
    query = set(words(question))

    def score(doc):  # BM25
        total, length = 0.0, sum(doc.values())
        for term in query:
            found = sum(1 for d in docs.values() if term in d)
            if term in doc:
                idf = math.log(1 + (len(docs) - found + 0.5) / (found + 0.5))
                total += idf * doc[term] * 2.2 / (doc[term] + 1.2 * (0.25 + 0.75 * length / average))
        return total

    best = max(docs, key=lambda i: score(docs[i]))
    if score(docs[best]) < threshold or len(query & set(docs[best])) < 2:
        return {"status": "not_covered", "article_ids": [],
                "answer": "I don't know. Please contact support on 1800-200-4141."}
    body = " ".join(articles[best]["body"].split())
    return {"status": "answered", "article_ids": [best],
            "answer": f"From \"{articles[best]['title']}\": {body}"}
