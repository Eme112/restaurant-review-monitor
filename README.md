# Restaurant Review Monitor

## Team
<!-- Owner: Emérico -->

## App
<!-- Owner: Emérico -->

## Problem
<!-- Owner: Sebastian -->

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
