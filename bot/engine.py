"""One entry point used by the batch run and the chat page."""
import os

from . import llm, offline
from .articles import load_articles
from .guard import FALLBACK, check


class Bot:
    def __init__(self, use_llm=None, ask=llm.ask):
        self.articles = load_articles()
        self.use_llm = bool(os.environ.get("GROQ_API_KEY")) if use_llm is None else use_llm
        self.ask = ask
        self.system = llm.build_prompt(self.articles)

    @property
    def mode(self):
        return f"AI ({llm.MODEL})" if self.use_llm else "basic offline (no AI)"

    def answer(self, question):
        if not self.use_llm:
            return offline.answer(question, self.articles)
        problems = []
        for _ in range(2):  # one more try if the first reply fails the checks
            reply = self.ask(self.system, question)
            problems = check(reply, question, self.articles)
            if not problems:
                if reply["status"] == "not_covered":
                    reply["article_ids"] = []
                return reply
        return {"status": "not_covered", "answer": FALLBACK, "article_ids": [],
                "blocked": problems}
