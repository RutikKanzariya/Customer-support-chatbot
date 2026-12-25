import io
import json
import os
import unittest
import urllib.error
from unittest import mock

from bot import llm
from bot.articles import load_articles
from bot.engine import Bot
from bot.guard import check

ARTICLES = load_articles()


def reply(answer, ids=("A01",), quote="Plus: 300 Mbps, Rs 899 per month", status="answered", sums=()):
    return {"status": status, "answer": answer, "article_ids": list(ids),
            "quotes": [{"article_id": i, "text": quote} for i in ids], "calculations": list(sums)}


class Articles(unittest.TestCase):
    def test_outdated_articles_are_never_loaded(self):
        self.assertEqual(len(ARTICLES), 37)
        self.assertFalse({"A02", "A09", "A29"} & set(ARTICLES))


class Guard(unittest.TestCase):
    def test_good_answer_passes(self):
        self.assertEqual(check(reply("Plus is Rs 899 a month."), "price?", ARTICLES), [])

    def test_bad_answers_are_caught(self):
        cases = {
            "invented price": reply("Plus is Rs 799 a month."),
            "outdated source": reply("Plus is Rs 899.", ids=("A02",)),
            "invented quote": reply("Plus is Rs 899.", quote="Plus is free"),
            "no source": reply("Yes.", ids=()),
            "promise": reply("I have upgraded you. Plus is Rs 899."),
            "bad sum": reply("It is Rs 450.", sums=("900/2",)),
        }
        for name, bad in cases.items():
            with self.subTest(name):
                self.assertTrue(check(bad, "price?", ARTICLES))

    def test_supported_calculation_passes(self):
        good = reply("That is Rs 809.10 before GST.", sums=("899*(1-0.10)",))
        good["article_ids"].append("A31")
        good["quotes"].append({"article_id": "A31", "text": "get 10% off"})
        self.assertEqual(check(good, "price for age 62?", ARTICLES), [])


class Engine(unittest.TestCase):
    def test_bad_ai_reply_becomes_dont_know(self):
        bot = Bot(use_llm=True, ask=lambda system, question: reply("Plus is Rs 777 a month."))
        result = bot.answer("price?")
        self.assertEqual((result["status"], result["article_ids"]), ("not_covered", []))


class GroqClient(unittest.TestCase):
    """The network is faked: this checks our request and parsing, not the model."""

    def test_retries_after_rate_limit_then_parses_reply(self):
        body = {"choices": [{"message": {"content": '{"status": "refused"}'}}]}
        limit = urllib.error.HTTPError("u", 429, "slow down", {}, io.BytesIO(b""))
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": "test"}), \
                mock.patch("time.sleep"), \
                mock.patch("urllib.request.urlopen",
                           side_effect=[limit, io.BytesIO(json.dumps(body).encode())]) as call:
            self.assertEqual(llm.ask("rules", "question"), {"status": "refused"})
        self.assertEqual(call.call_count, 2)
        sent = json.loads(call.call_args_list[-1].args[0].data.decode())
        self.assertEqual(sent["model"], llm.MODEL)
        self.assertEqual(sent["response_format"], {"type": "json_object"})


if __name__ == "__main__":
    unittest.main()
