"""Check an AI answer against the articles before a customer sees it.

The model is not trusted: an answer that fails any check is replaced with
"I don't know". These checks catch invented sources, quotes and numbers, and
common wording of promises. They cannot prove that an answer is correct.
"""
import ast
import operator
import re

STATUSES = {"answered", "partial", "not_covered", "refused"}
FALLBACK = ("I don't know the answer to that from our help centre. "
            "Please call 1800-200-4141 or chat with support in the Hearth app.")

# First-person claims of having acted, or of committing the company to something.
PROMISE = re.compile(
    r"\b(i have|i've|i will|i'll|we have|we've) (now |just )?(upgraded|downgraded|removed|waived|"
    r"refunded|credited|cancelled|approved|confirmed|changed|added|refund|waive|remove|upgrade)\b"
    r"|\b(i|we) (can )?guarantee\b|\byour (refund|upgrade|discount) (is|has been) (confirmed|approved)\b",
    re.I)

OPS = {ast.Add: operator.add, ast.Sub: operator.sub,
       ast.Mult: operator.mul, ast.Div: operator.truediv}


WORDS = "one two three four five six seven eight nine ten eleven twelve".split()


def numbers(text):
    text = re.sub(r"\bA\d{2}\b|1800-200-4141", " ", text)  # ids and the helpline are not claims
    for value, word in enumerate(WORDS, 1):  # "two days" supports "2 days"
        text = re.sub(rf"\b{word}\b", str(value), text, flags=re.I)
    return {float(n) for n in re.findall(r"\d+(?:\.\d+)?", re.sub(r"(?<=\d),(?=\d)", "", text))}


def _evaluate(node, allowed):
    """Arithmetic only, and every input must be a known number."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        if not any(abs(node.value - a) < 1e-9 for a in allowed):
            raise ValueError(f"calculation uses unsupported number {node.value}")
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](_evaluate(node.left, allowed), _evaluate(node.right, allowed))
    raise ValueError("calculation is not plain arithmetic")


def check(reply, question, articles):
    """Return a list of problems. An empty list means the reply may be shown."""
    if not isinstance(reply, dict) or reply.get("status") not in STATUSES:
        return ["reply is not in the expected format"]
    answer, ids = reply.get("answer"), reply.get("article_ids")
    quotes, sums = reply.get("quotes") or [], reply.get("calculations") or []
    if not (isinstance(answer, str) and answer.strip() and isinstance(ids, list)):
        return ["reply is not in the expected format"]

    problems = []
    unknown = [i for i in ids if i not in articles]
    if unknown:
        return [f"cites missing or outdated article: {unknown}"]
    if reply["status"] in ("answered", "partial") and not ids:
        problems.append("answer has no source article")

    def plain(text):
        return " ".join(str(text).lower().split())

    quoted = set()
    for quote in quotes:
        article_id = quote.get("article_id")
        source = articles.get(article_id)
        if article_id not in ids or not source or plain(quote.get("text", "")) not in plain(source["body"]):
            problems.append(f"quote not found in cited article {article_id}")
        quoted.add(article_id)
    if set(ids) - quoted:
        problems.append("a cited article has no supporting quote")

    known = numbers(question)
    for i in ids:
        known |= numbers(articles[i]["body"])
    derived = {v for n in known if n <= 100 for v in (n / 100, 1 - n / 100, 1 + n / 100)}
    for expression in sums:
        try:
            known.add(_evaluate(ast.parse(str(expression), mode="eval").body,
                                known | derived | {1.0, 12.0, 100.0}))
        except (ValueError, SyntaxError, ZeroDivisionError) as error:
            problems.append(str(error))
    invented = [n for n in numbers(answer) if not any(abs(n - k) < 0.01 for k in known)]
    if invented:
        problems.append(f"numbers not supported by the sources: {sorted(invented)}")
    if PROMISE.search(answer):
        problems.append("answer makes a promise or claims an action")
    return problems
