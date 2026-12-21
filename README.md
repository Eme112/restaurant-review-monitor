# Restaurant Review Monitor

## Team
<!-- Owner: Emérico -->

## App
<!-- Owner: Emérico -->

## Problem
<!-- Owner: Sebastian -->

Restaurant owners get new Google Maps reviews every day, in many languages, and have no time to read them all. Figlmüller Wollzeile and Plachutta Wollzeile are two classic Viennese restaurants on the same street, both with a large international audience. We ask: **what do their customers praise, what do they criticize, and how do the two restaurants compare?** The app answers this automatically with AWS AI services and gives each owner a short, actionable report.

## Data
<!-- Owner: Shehryar -->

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

## Conclusion
<!-- Owner: Sebastian -->

Both restaurants are liked, but Plachutta's customers are clearly happier: an average rating of 4.48 and 80% positive reviews (Comprehend), against 3.93 and 61% for Figlmüller, which has more than twice the share of negative reviews (20% vs. 8%). Food is the main strength of both and the most mentioned topic, with 92% positive mentions at Plachutta (49 mentions) and 69% at Figlmüller (45). Figlmüller's weak points are service, with 29% of its 42 mentions negative (19% of 32 at Plachutta), and wait time, with 12 mentions and 42% negative (only 4 mentions at Plachutta). Plachutta's weak point is price: 78% of its 9 price mentions are negative (46% of 13 at Figlmüller), so its customers love the food but find it expensive. Figlmüller's owner should therefore focus on service and waiting times, and Plachutta's owner on price. **Limitation:** the samples are small and short (61 reviews for Figlmüller from 30 Nov – 20 Dec, 66 for Plachutta from only 13 – 20 Dec), most of them machine-translated, so the results may not represent the rest of the year.

## Costs
<!-- Owner: Shehryar -->
