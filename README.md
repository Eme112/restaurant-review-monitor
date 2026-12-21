# Restaurant Review Monitor

## Team
<!-- Owner: Emérico -->

| Member | AWS user name | Services owned | Also responsible for |
|---|---|---|---|
| Emérico Pedraza | PedrazaGomez_Emerico@student.ceu.edu | Outscraper (third-party API), Amazon S3 | Repo setup, login, AWS call wrapper, storage, Reviews tab, deployment |
| Shehryar Hassan | Hassan_Shehryar@student.ceu.edu | Amazon Translate | Price table, "Under the hood" panel, Translate tab, results notebook and charts |
| Sebastian Sesma | SesmaCarrasco_Sebast@student.ceu.edu | Amazon Comprehend, Amazon Bedrock (Nova Lite) | Sentiment, key phrases, topics, owner report, Analysis tab |

## App
<!-- Owner: Emérico -->

**Live app:** https://restaurant-review-monitor.streamlit.app/ (login required; the credentials are in our Moodle submission)

The app has three tabs, run in order for each restaurant:
1. **Reviews:** fetches the newest Google Maps reviews with Outscraper and stores them in S3.
2. **Translate:** translates non-English reviews to English with Amazon Translate.
3. **Analysis:** sentiment and key phrases with Amazon Comprehend; topics, the owner report and the comparison of both restaurants with Amazon Bedrock.

The "Under the hood" panel at the bottom lists every AWS call with its service, operation, request ID, latency and estimated cost.

Run it locally: copy `.env.example` to `.env`, fill it in, then `uv run --env-file .env streamlit run streamlit_app.py` (`USE_MOCK_AWS=1` runs without AWS).

## Problem
<!-- Owner: Sebastian -->

Restaurant owners get new Google Maps reviews every day, in many languages, and have no time to read them all. Figlmüller Wollzeile and Plachutta Wollzeile are two classic Viennese restaurants on the same street, both with a large international audience. We ask: **what do their customers praise, what do they criticize, and how do the two restaurants compare?** The app answers this automatically with AWS AI services and gives each owner a short, actionable report.

## Data
<!-- Owner: Shehryar -->
**Source.** The Google Maps reviews of two of Vienna's best-known traditional restaurants, both on Wollzeile in the
first district: [Figlmüller Wollzeile](https://www.google.com/maps/place/Figlm%C3%BCller+at+Wollzeile/@48.2093704,16.3720589,17z/data=!3m1!4b1!4m6!3m5!1s0x476d079107e241c9:0x48ee8664d81d8479!8m2!3d48.2093669!4d16.3746338!16s%2Fg%2F11c0xj2d8g) (Wiener Schnitzel) and [Plachutta Wollzeile](https://www.google.com/maps/place/Plachutta+Wollzeile/@48.2075245,16.3760971,17z/data=!3m1!4b1!4m6!3m5!1s0x476d077565a9a1f1:0xbb02520a314318ed!8m2!3d48.207521!4d16.378672!16s%2Fg%2F1hbpwqd1w) (Tafelspitz).
The app's Reviews tab collected the newest reviews with the [Outscraper](https://outscraper.com) Google Maps Reviews API
(free tier). Each untouched Outscraper response is kept in S3 under `raw/<restaurant>/` for provenance; the cleaned
review records are in `reviews/<restaurant>.json`. Reviews without text (stars only) are dropped when the reviews are fetched.

|  | Figlmüller Wollzeile | Plachutta Wollzeile |
|---|---|---|
| Reviews | 61 | 66 |
| Dates | 2026-11-30 to 2026-12-20 | 2026-12-13 to 2026-12-20 |
| Average stars | 3.93 | 4.48 |
| Languages (top 5) | en 36%, de 25%, tr 15%, ko 5%, nl 3% | de 52%, en 21%, tr 6%, it 5%, pl 3% |
| Not in English (sent to Translate) | 39 of 61 (64%) | 52 of 66 (79%) |
| With English text | 61 | 66 |
| With sentiment and key phrases | 61 | 66 |
| With topics | 61 | 66 |

- **Plachutta covers only 13–20 December 2026** (8 days), Figlmüller 30 November–20 December (3 weeks). Plachutta gets
  about 8 text reviews a day against 3 at Figlmüller, so a similar number of the newest reviews spans a much shorter
  period: Plachutta's results describe one busy week before Christmas.
- Both restaurants draw an international crowd, with 14 review languages each. **91 of the 127 reviews (72%) were not in
  English** and were translated with Amazon Translate; the 36 English reviews were used as they are, at no cost.
  Plachutta's reviews are mostly German (52%); Figlmüller's are mostly English (36%), with a large Turkish share (15%).
- Every review went through every step: all 127 have English text, sentiment, key phrases and topics.

## Method
<!-- Owner: Sebastian -->

| Service | What it does | Where in the code |
|---|---|---|
| Outscraper (third-party API) | Fetches the newest Google Maps reviews of each restaurant and normalizes them to our review format | `app/ingest.py` (`fetch_reviews`), Reviews tab |
| Amazon S3 | Stores the review list per restaurant (`reviews/<id>.json`), the raw Outscraper responses (`raw/`) and the owner reports (`reports/`) | `app/storage.py` |
| Amazon Translate | Translates every non-English review to English (`translate_text`); the language is detected locally first, so English reviews cost nothing | `app/translate.py` (`translate_reviews`), Translate tab |
| Amazon Comprehend | Sentiment with scores (`batch_detect_sentiment`) and up to 5 key phrases (`batch_detect_key_phrases`) per review | `app/analysis.py` (`analyze_reviews`), Analysis tab |
| Amazon Bedrock (Nova Lite, `eu.amazon.nova-lite-v1:0`) | Classifies each review into topics (food, service, price, wait_time, ambience, cleanliness) with a sentiment per topic; writes the owner report and the comparison of both restaurants | `app/bedrock.py` (`classify_topics`, `generate_owner_report`, `compare_restaurants`), Analysis tab |

**Pipeline.** Reviews tab → Translate tab → Analysis tab. Each step loads the reviews from S3, fills only its own fields and saves them back, so nothing important lives only in memory. For the reports, Python computes all the numbers first (`compute_facts`: rating, sentiment shares, topic counts, key phrases, quotes) and Nova Lite only turns those facts into text, with the instruction not to invent numbers. Every AWS call goes through one wrapper (`app/aws_tracker.call_aws`) that records the request ID, latency and estimated cost in the "Under the hood" panel.

**Cost control.** Our budget was $5 for the whole team, development included. (1) *Batching*: Comprehend gets 25 reviews per call, Bedrock 10 reviews per topic prompt. (2) *Caching*: a field that is `null` means "not processed yet", and each step only processes those records, so no review is ever paid for twice. (3) *Mock mode*: with `USE_MOCK_AWS=1` the app uses fake AWS responses and local storage, so we developed at no cost and only made real calls on small batches. (4) Texts are truncated (1,500 characters for Translate, 4,500 bytes for Comprehend, 800 characters per review for Bedrock).

## Results
<!-- Owner: Shehryar -->
All exhibits come from [notebooks/results.ipynb](notebooks/results.ipynb), which reads the final review files from S3
and writes the charts and tables to [results/](results/).

### 1. Sentiment per restaurant (Comprehend)

![Share of positive, neutral, mixed and negative reviews per restaurant](results/1_sentiment_share.png)

Plachutta's reviewers are clearly happier: Comprehend reads 80% of its 66 reviews as positive and only 8% as negative,
against 61% and 20% of Figlmüller's 61. The stars agree (average 4.48 vs. 3.93).

### 2. What drives praise and complaints (Bedrock topics), the main finding

![Share of negative and positive mentions per topic and restaurant](results/2_topics_praise_vs_complaints.png)

Both restaurants are praised for their **food**: it is the most mentioned topic at both (45 and 49 mentions) and almost
never a complaint (9% and 2% negative). The complaints are about **price and waiting**. At Figlmüller 46% of price
mentions and 42% of wait-time mentions are negative: queues outside in the cold for up to two hours, tables booked far
ahead, and prices such as €4.20 for a small water. At Plachutta 7 of 9 price mentions and 3 of 4 wait-time mentions are
negative: waiting about 25 minutes despite a reservation, crowded tables, and dishes brought unordered and then billed.
Service and ambience separate the two: both are more positive at Plachutta (69% and 75% positive) than at Figlmüller
(57% and 50%). Plachutta's price and wait-time shares rest on few mentions, so they are signals rather than rates.

### 3. Star rating vs. text sentiment

Share of reviews with each star rating that Comprehend reads as positive, neutral, mixed or negative (both restaurants).

| Stars | Reviews | Positive | Neutral | Mixed | Negative |
|---|---:|---:|---:|---:|---:|
| ★ | 11 | 0% | 0% | 27% | 73% |
| ★★ | 10 | 0% | 0% | 60% | 40% |
| ★★★ | 4 | 25% | 25% | 50% | 0% |
| ★★★★ | 17 | 47% | 6% | 24% | 24% |
| ★★★★★ | 85 | 95% | 2% | 1% | 1% |

Stars and text mostly agree: 95% of 5-star reviews read as positive and every 1–2 star review reads as negative or mixed.
The gap is at 4 stars: only 8 of 17 read as positive, and their complaints are mostly about price and ambience. A star
average alone would hide these complaints, which is why the app reads the text.

Key phrases (Comprehend) are too scattered at this size to add much on their own
([table](results/4_negative_key_phrases.md)); one theme stands out: 7 of Figlmüller's 21 reviews with complaints
mention a reservation, which matches the queue complaints above.

## Conclusion
<!-- Owner: Sebastian -->

Both restaurants are liked, but Plachutta's customers are clearly happier: an average rating of 4.48 and 80% positive reviews (Comprehend), against 3.93 and 61% for Figlmüller, which has more than twice the share of negative reviews (20% vs. 8%). Food is the main strength of both and the most mentioned topic, with 92% positive mentions at Plachutta (49 mentions) and 69% at Figlmüller (45). Figlmüller's weak points are service, with 29% of its 42 mentions negative (19% of 32 at Plachutta), and wait time, with 12 mentions and 42% negative (only 4 mentions at Plachutta). Plachutta's weak point is price: 78% of its 9 price mentions are negative (46% of 13 at Figlmüller), so its customers love the food but find it expensive. Figlmüller's owner should therefore focus on service and waiting times, and Plachutta's owner on price. **Limitation:** the samples are small and short (61 reviews for Figlmüller from 30 Nov – 20 Dec, 66 for Plachutta from only 13 – 20 Dec), most of them machine-translated, so the results may not represent the rest of the year.

## Costs
<!-- Owner: Shehryar -->
Estimated with the price table in [app/pricing.py](app/pricing.py) (eu-west-1 list prices, free tiers ignored), from
the app's call log of the analysis run ([CSV](results/call_logs/)) plus our development tests. We built the app in mock
mode, which makes no AWS calls, and made real calls only in two small tests before the analysis run. One was measured in
the app's panel; the other is worked out from the reviews that were already processed when the analysis run started.

- **Amazon Translate:** about 22,100 characters in 91 calls (analysis run 83 calls, $0.281; development tests 8 calls, $0.051): **$0.33**
- **Amazon Comprehend:** sentiment and key phrases for 127 reviews, about 1,060 units of 100 characters (analysis run 12 batch calls, $0.100; development test $0.006): **$0.11**
- **Amazon Bedrock (Nova Lite):** 19 Converse calls for the topics (batches of 10 reviews), the two owner reports and the comparison: **$0.003**
- **Amazon S3:** about 250 requests to read and write the review files, raw snapshots and reports, a few MB stored: **< $0.001**
- Outscraper (third-party API, not AWS): free tier, $0
- **Total: about $0.44, well under the $5 budget.**

The analysis run alone ([table](results/5_costs_by_service.md)): 350 AWS calls, 330 of them successful, so every service
has more than 5. The 20 failures are expected `NoSuchKey` reads of owner reports that did not exist yet.

| Service | Calls | Successful | Estimated cost (USD) |
|---|---:|---:|---:|
| bedrock-runtime | 19 | 19 | $0.0034 |
| comprehend | 12 | 12 | $0.0998 |
| s3 | 236 | 216 | $0.0002 |
| translate | 83 | 83 | $0.2811 |
| Total | 350 | 330 | $0.3845 |
