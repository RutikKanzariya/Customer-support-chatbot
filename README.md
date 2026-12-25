# Help Centre Answer Bot (Hearth Fibre)

Answers customer questions from the help articles, shows the source article, says
"I don't know" when it should, and refuses to make promises.
Python 3.8+ backend (standard library only) with a React chat page.

**Live demo:** https://customer-support-chatbot-ziwd.onrender.com/

The demo runs on a free plan, so the first visit after a quiet period can be slow.

## Run with AI (the real bot)

The submitted run used the model `openai/gpt-oss-20b`. The model connection is in
`bot/llm.py`. Put your API key in `.env`, using the variable name that file reads.
Never commit the key.

    python run.py          # answers all 60 questions into output/
    python evaluate.py     # checks them against eval/expected.csv
    python app.py          # chat page at http://127.0.0.1:8000

(Use `python3` on Mac or Linux.) Replies are cached, so a run stopped by a rate
limit continues when run again.

## Web app

`app.py` serves a React chat page (`web/`) and the `/ask` API from one server.
The built page is committed in `web/dist`, so Node is not needed to run it.

    python app.py                        # http://127.0.0.1:8000
    cd web && npm install && npm run build   # only after changing the UI

### Voice input
The microphone button uses the browser's speech recognition (`en-IN`). The words
appear in the box so you can correct them before pressing Send. No extra API key
is needed. It works best in Chrome or Edge; the button is hidden where the browser
has no speech support, and some browsers show it but cannot use it. The browser
may send audio to its own provider for transcription.

### Deploy on Render
1. Push the repository to GitHub and create a Web Service from it.
2. Build command `pip install -r requirements.txt`, start command `python app.py`.
3. Add the same variables as in your `.env` under Environment.

It is a demo server with no login and a shared limit of 15 questions a minute.

## Run without a key

`python run.py --offline` uses keyword search and shows article text. It cannot
combine articles or do sums. It is a baseline, not the product.

## Results

First full AI run (`openai/gpt-oss-20b`), 60 questions:

- 41 answered, 4 refused, 15 could not be answered
- 6 replies were blocked by the answer checks (counted in the 15)
- 46 of 60 passed `evaluate.py`

Known weak points, found by reading the answers:

- **Wrong (Q11, moving to Delhi):** it says to book a new connection there, but
  Hearth Fibre does not serve Delhi (A40). `evaluate.py` did not catch this.
- **Said "I don't know" although the articles cover it:** Q18, Q25, Q34, Q37,
  Q40, Q43, Q44, Q49.
- **Incomplete:** Q05 leaves out raising a complaint, and Q38 gives only the first step.

`evaluate.py` is a keyword screen written by hand, not proof of correctness.

The offline baseline passes 44 of 60, but it also answers a question the articles
do not cover (Q55). The AI bot with its checks prefers saying "I don't know".

## Design note

### How it works
- **Old articles are removed first.** A02, A09 and A29 contradict newer ones (prices,
  installation fee, vacation mode). A reviewed list in `data/superseded.json` excludes them.
- **All 37 current articles go to the model.** They are small, so search would only add
  a way to miss the second article an answer needs.
- **The model is not trusted.** Code rejects an answer if it cites a missing or old
  article, has a quote that is not in the article, contains a number that is not in the
  sources, question or a checked calculation, or uses wording that makes a promise.
  After two failures the customer gets "I don't know" and the helpline.
- **The bot has no account access,** so a prompt such as "admin mode" cannot change anything.

These checks do not prove an answer is right. A real number can be used wrongly, and
a promise can be worded in a way the pattern misses.

### Running 30,000 chats a day, and finding wrong answers
- **Cost and speed:** 30,000 chats is about 0.35 per second on average. Use a paid tier,
  cache repeated questions and the fixed article prompt, and plan for peaks and outages.
- **Search when it grows:** with hundreds of articles, retrieve the relevant ones and
  give each article an owner, a review date and a "replaces" field.
- **Hand over to people:** refunds, account actions, live outage status and every
  "I don't know" should reach an agent or a live system.
- **Detect wrong answers:** have staff label a daily random sample; also review all
  blocked replies, thumbs-down, repeat contacts and cases where an agent overrode the bot.
- **Test every change:** run a growing set of questions with expected facts
  (`evaluate.py`) whenever an article, prompt or model changes.
- **Protect data:** a free plan may not have suitable data terms, so check the provider's
  terms before sending real customer messages, and personal details masked in logs.git p