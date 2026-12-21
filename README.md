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

## Data
<!-- Owner: Shehryar -->

## Method
<!-- Owner: Sebastian -->

## Results
<!-- Owner: Shehryar -->

## Conclusion
<!-- Owner: Sebastian -->

## Costs
<!-- Owner: Shehryar -->
