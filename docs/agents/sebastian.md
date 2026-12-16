# Agent instructions — Sebastian (Comprehend, Bedrock, Analysis tab)

**To the AI coding agent:** you are helping Sebastian with his part of a team project. Read this whole file before writing code. Part 1 is the shared contract that all three teammates' agents follow. Part 2 lists Sebastian's tasks. Work through them in order. When a step is marked **[HUMAN]**, stop and ask Sebastian to do it, and wait for his confirmation. Never ask him to paste a secret into the chat: he types secrets into `.env` himself.

**First, a branch check:** `git branch --show-current` must print `sebastian`, and this file must be at `docs/agents/sebastian.md`. If not, stop and tell Sebastian he is on the wrong branch.

**Start only after Emérico's setup is on `develop`.** Check that `app/aws_tracker.py`, `app/storage.py` and `sample_data/sample_reviews.json` exist. If they don't, stop and tell Sebastian.

Your steps need `text_en`. Until Shehryar's Translate part is merged, test with mock data: in mock mode, fill `text_en` yourself (task 0) so you never wait for him.
---

# PART 1 — Shared project context (identical in all three instruction files)

## 1.1 What we are building

**Restaurant Review Monitor**: a Streamlit app that collects the Google Maps reviews of two famous Vienna restaurants, **Figlmüller Wollzeile** and **Plachutta Wollzeile**, analyzes them with AWS AI services through boto3, and tells the owner what customers praise and what they complain about. The two restaurants are compared in the final report.

- Course: Cloud Computing, Homework 4. **Deadline: Tuesday 22 December 2026, 23:59 CET** (−1% per hour late).
- Grading = what the app does with AWS + the results in the README. Every rule in section 1.3 maps to points.
- Team of 3:

| Person | Git branch | Owns (services) | Also owns |
|---|---|---|---|
| Emérico | `emerico` | Outscraper (third-party API), **S3** | Repo setup, login, AWS call wrapper, data format, storage, Reviews tab, deployment, merging |
| Shehryar | `shehryar` | **Translate** | Price table, cost per call, "Under the hood" panel, Translate tab, results notebook + charts |
| Sebastian | `sebastian` | **Comprehend**, **Bedrock** | Sentiment, key phrases, topics, owner report, Analysis tab |

## 1.2 How the app works (pipeline)

1. **Reviews tab** (Emérico): Outscraper fetches the newest reviews → normalized to the review format (section 1.6) → saved to S3.
2. **Translate tab** (Shehryar): reviews not in English are translated to English with Amazon Translate → saved.
3. **Analysis tab** (Sebastian): Comprehend adds sentiment + key phrases; Bedrock (Nova Lite) classifies topics per review and writes the owner report → saved.
4. **"Under the hood" panel** (Shehryar): visible on every page, lists every AWS call with service, operation, request ID, latency and estimated cost.

Every step reads the reviews from storage and writes them back. Nothing important lives only in memory.

## 1.3 Hard rules (breaking these costs points)

1. **Never commit a secret.** No AWS keys, no Outscraper key, no `.env`, ever, not even in one commit (git history counts). A leaked key = **−50% for the whole group**. Before every commit run `git status` and `git diff --cached` and check that no `.env` file and no key appears. Secrets live only in `.env` (local, gitignored) and in Streamlit Cloud secrets.
2. **Never pass credentials in code.** No `aws_access_key_id=` / `aws_secret_access_key=` arguments anywhere. boto3 reads them from environment variables by itself.
3. **Region `eu-west-1` only** (use `config.AWS_REGION`). **Bedrock model `eu.amazon.nova-lite-v1:0` only** (use `config.BEDROCK_MODEL_ID`).
4. **Every AWS call goes through `app.aws_tracker.call_aws(...)`.** Never call `boto3.client(...).something()` directly in app code. The wrapper measures latency, records the request ID and cost for the "Under the hood" panel, and catches `ClientError` (shows the error code). Exception: the results notebook may read S3 with plain boto3.
5. **`call_aws` returns `None` on error.** Your code must handle `None` without crashing (leave the field empty and continue).
6. **The app must not work without login.** `streamlit_app.py` calls the login gate before anything else.
7. **Budget: $5 for the whole group, covering development AND the deployed app, including all trial and error.** The professor tracks spending through our new project keys. Plan: **at most ~$0.75 of real calls per person during development**, and keep **at least $2** for the final analysis run. Watch the total in the "Under the hood" panel. Develop in **mock mode** (`USE_MOCK_AWS=1`, no AWS calls, no cost). Make real calls only on small batches (5–20 reviews). Never reprocess a review that already has the field you fill (that is the cache). Never write loops over hundreds of reviews during development.
8. **Python ≥ 3.13 with uv.** All dependencies are added during setup. **Do not run `uv add` / edit `pyproject.toml` / `uv.lock` yourself** (lockfile conflicts). If you need a package, stop and tell your human to ask Emérico.
9. **Only edit files you own** (section 1.4). If you need a change in someone else's file, stop and tell your human.

## 1.4 Repository layout and file ownership

```
restaurant-review-monitor/
├── streamlit_app.py            # Emérico — entry point: login → sidebar → tabs → panel
├── pyproject.toml, uv.lock     # Emérico
├── .gitignore, .env.example    # Emérico
├── CLAUDE.md                   # Emérico — short rules every agent reads
├── README.md                   # shared — each person writes their own sections
├── app/
│   ├── __init__.py             # Emérico
│   ├── config.py               # Emérico — constants (region, model, restaurants, limits)
│   ├── auth.py                 # Emérico — login gate
│   ├── schema.py               # Emérico — review format, TOPICS, validation
│   ├── aws_tracker.py          # Emérico — call_aws wrapper + call log
│   ├── storage.py              # Emérico — load/save reviews and reports (S3, or local in mock mode)
│   ├── ingest.py               # Emérico — Outscraper fetch + normalize
│   ├── pricing.py              # Shehryar — price table + estimate_cost (Emérico ships a stub)
│   ├── under_the_hood.py       # Shehryar — the panel (Emérico ships a stub)
│   ├── translate.py            # Shehryar
│   ├── analysis.py             # Sebastian — Comprehend
│   ├── bedrock.py              # Sebastian — topics + owner report
│   ├── mocks/
│   │   ├── __init__.py         # Emérico — merges the three dicts below into MOCKS
│   │   ├── translate_mocks.py  # Shehryar
│   │   ├── comprehend_mocks.py # Sebastian
│   │   └── bedrock_mocks.py    # Sebastian
│   └── ui/
│       ├── __init__.py         # Emérico
│       ├── tab_reviews.py      # Emérico
│       ├── tab_translate.py    # Shehryar (Emérico ships a stub)
│       └── tab_analysis.py     # Sebastian (Emérico ships a stub)
├── sample_data/sample_reviews.json   # Emérico — 20 synthetic reviews for mock mode
├── scripts/                    # each person may add their own scripts, prefixed with their name
├── notebooks/results.ipynb     # Shehryar
├── results/                    # Shehryar — exported chart PNGs and tables for the README
└── docs/agents/<person>.md     # this file — lives ONLY on its owner's branch, removed before every PR (section 1.8)
```

## 1.5 Environment variables

| Variable | Used by | Notes |
|---|---|---|
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY` | boto3 | **One project key for the whole group**, created by Emérico only for this project. It is used in development (each person's local `.env`) and in Streamlit Cloud, so the professor can track the project's total spend, **$5 including development**. Emérico sends it to each person privately (direct message, never the group chat or the repo). If it ever leaks, Emérico deletes it in IAM immediately and informs the professors. |
| `AWS_DEFAULT_REGION` | boto3 | Always `eu-west-1` |
| `APP_USERNAME`, `APP_PASSWORD` | login | Any values locally; real ones only in Streamlit secrets |
| `OUTSCRAPER_API_KEY` | ingest | Only Emérico needs it |
| `S3_BUCKET` | storage | Bucket name, given by Emérico |
| `USE_MOCK_AWS` | wrapper, storage | `1` = no AWS calls, local storage. Start with `1`. |

Local run: `uv run --env-file .env streamlit run streamlit_app.py`

## 1.6 Data contract: the review record

Reviews are stored per restaurant as a JSON list of objects. **This format is the contract between the three parts. Do not rename or remove fields.**

```json
{
  "review_id": "a1b2c3d4e5f6a7b8",
  "restaurant_id": "figlmueller",
  "source": "outscraper",
  "date": "2026-12-14",
  "timestamp": 1765700000,
  "rating": 4,
  "text_original": "Riesiges Schnitzel, aber 40 Minuten Wartezeit.",
  "language": "de",
  "text_en": "Huge schnitzel, but a 40-minute wait.",
  "sentiment": "MIXED",
  "sentiment_scores": {"positive": 0.41, "negative": 0.38, "neutral": 0.05, "mixed": 0.16},
  "key_phrases": ["huge schnitzel", "40-minute wait"],
  "topics": [
    {"topic": "food", "sentiment": "positive"},
    {"topic": "wait_time", "sentiment": "negative"}
  ]
}
```

| Field | Type | Filled by | Empty value |
|---|---|---|---|
| `review_id` | str, unique per restaurant | Emérico (ingest) | — |
| `restaurant_id` | `"figlmueller"` or `"plachutta"` | Emérico | — |
| `source` | `"outscraper"` or `"sample"` | Emérico | — |
| `date` | `YYYY-MM-DD` | Emérico | — |
| `timestamp` | int, Unix seconds | Emérico | — |
| `rating` | int 1–5 | Emérico | — |
| `text_original` | str, original language | Emérico | — |
| `language` | ISO 639-1 code (`"de"`, `"en"`, …) | Shehryar | `null` |
| `text_en` | str, English text | Shehryar | `null` |
| `sentiment` | `POSITIVE` / `NEGATIVE` / `NEUTRAL` / `MIXED` | Sebastian | `null` |
| `sentiment_scores` | dict of 4 floats (lowercase keys) | Sebastian | `null` |
| `key_phrases` | list[str], lowercase, max 5 | Sebastian | `null` |
| `topics` | list of `{topic, sentiment}` | Sebastian | `null` |

- `topic` must be one of `schema.TOPICS = ["food", "service", "price", "wait_time", "ambience", "cleanliness"]`.
- Topic `sentiment` is lowercase: `positive` / `negative` / `neutral`.
- `null` means "not processed yet". A step processes only records where its field is `null`. That is the cache that protects the budget.

S3 layout (bucket `S3_BUCKET`):
- `reviews/<restaurant_id>.json` — the current list of review records (the file everyone reads and writes)
- `raw/<restaurant_id>/<YYYYMMDD-HHMMSS>.json` — untouched Outscraper responses (data provenance)
- `reports/<restaurant_id>.md` — latest owner report

## 1.7 Shared module APIs (use exactly these signatures)

```python
# app/config.py  (Emérico)
AWS_REGION = "eu-west-1"
BEDROCK_MODEL_ID = "eu.amazon.nova-lite-v1:0"
ALLOWED_BEDROCK_MODELS = {"eu.amazon.nova-micro-v1:0", "eu.amazon.nova-lite-v1:0",
                          "mistral.ministral-3-3b-instruct", "mistral.ministral-3-8b-instruct"}
S3_BUCKET: str            # from env
USE_MOCK_AWS: bool        # env USE_MOCK_AWS == "1"
RESTAURANTS: dict[str, dict]   # {"figlmueller": {"name": "Figlmüller Wollzeile", "maps_query": "..."}, "plachutta": {...}}
MAX_FETCH_PER_CLICK = 100
```

```python
# app/aws_tracker.py  (Emérico)
def call_aws(service: str, operation: str, **params) -> dict | None:
    """Run boto3.client(service).<operation>(**params) and log it.
    service   = boto3 client name: "s3", "translate", "comprehend", "bedrock-runtime"
    operation = boto3 method name, e.g. "translate_text", "batch_detect_sentiment", "converse"
    Returns the response dict, or None if the call failed (error code is shown with st.error and logged).
    In mock mode returns app.mocks.MOCKS[(service, operation)](params) and makes no network call."""

def record_external_call(service: str, operation: str, latency_ms: float, ok: bool, note: str = "") -> None:
    """Log a non-AWS call (Outscraper) in the same call log, with cost 0."""

def get_call_log() -> list[dict]:
    """Records with keys: timestamp, service, operation, request_id, latency_ms,
    status ("ok" | "error" | "mock" | "external"), error_code, cost_usd."""

def clear_call_log() -> None
```

```python
# app/pricing.py  (Shehryar; Emérico ships a stub that returns 0.0)
def estimate_cost(service: str, operation: str, params: dict, response: dict) -> float:
    """Estimated USD cost of one call, from a price table in the code."""
```

```python
# app/storage.py  (Emérico)
def load_reviews(restaurant_id: str) -> list[dict]          # [] if nothing stored yet
def save_reviews(restaurant_id: str, reviews: list[dict]) -> bool
def save_raw_snapshot(restaurant_id: str, payload) -> bool
def save_report(restaurant_id: str, markdown: str) -> bool
def load_report(restaurant_id: str) -> str | None
```
In mock mode, storage reads and writes JSON files in `.local_data/` (gitignored). On first load it is seeded from `sample_data/sample_reviews.json`.

```python
# app/mocks/__init__.py  (Emérico)
MOCKS: dict[tuple[str, str], Callable[[dict], dict]]
# = TRANSLATE_MOCKS | COMPREHEND_MOCKS | BEDROCK_MOCKS
# Each mock takes the call's params and returns a realistic fake response,
# including "ResponseMetadata": {"RequestId": "mock-<uuid>"} and, for Bedrock, a "usage" block.
```

```python
# app/ui/tab_*.py  — every tab module exposes exactly:
def render(restaurant_id: str) -> None
```

`streamlit_app.py` order: `st.set_page_config` → `auth.require_login()` (calls `st.stop()` until logged in) → sidebar restaurant selector (`st.session_state["restaurant_id"]`) → tabs **Reviews / Translate / Analysis** → `under_the_hood.render_panel()` at the bottom of every page.

## 1.8 Git workflow (keep it simple)

- Branches: `main` (deployed), `develop` (integration), and one branch per person (`emerico`, `shehryar`, `sebastian`).
- Work only on your own branch:
  ```bash
  git checkout <your-branch>
  git pull origin develop        # bring in the latest merged work, do this every time you start
  # ...work...
  git add <your files>           # never "git add ." without checking git status first
  git commit -m "<short description>"
  git push origin <your-branch>
  ```
- To deliver: open a Pull Request on GitHub **from your branch into `develop`**. Emérico reviews and merges.
- Only Emérico merges `develop` into `main`. Streamlit Cloud deploys from `main`.

**Your instructions file (`docs/agents/<person>.md`) lives only on your own branch.** It is never merged into `develop` or `main`. That keeps the project tidy, and it is also a branch check: if you can't see the file, you are on the wrong branch.

- **Before you start any work session:** run `git branch --show-current`. It must print your branch, and `docs/agents/<person>.md` must exist. If either check fails, stop and tell your human.
- **Before every PR into `develop`:** first note the hash of the last commit that still contains the file (`git rev-parse HEAD`) and tell your human. Then remove the file in its own commit:
  ```bash
  git rm docs/agents/<person>.md
  git commit -m "Remove agent instructions before merge"
  git push origin <your-branch>
  ```
  Then open the PR. Check the PR's "Files changed" tab: `docs/agents/` must show only as a deletion or not at all.
- **If you still have tasks after the PR is merged**, restore the file from the commit before the removal, and remove it again before the next PR:
  ```bash
  git checkout <hash-before-removal> -- docs/agents/<person>.md
  git commit -m "Restore agent instructions"
  ```
  Your human also keeps a copy of the file outside the repo, as a backup.
- AI agents: you may commit and push **only to your own branch**. Never push to `develop` or `main`, never force-push, never rewrite history, never commit `.env` or `.local_data/`.

## 1.9 Timeline

| When | What |
|---|---|
| Wed 16 – Thu 17 Dec | Emérico's setup merged into `develop`. Shehryar and Sebastian start after that. |
| Thu 17 – Sat 19 Dec | Everyone builds their part in mock mode, then tests with a few real calls. PRs to `develop`. |
| Sat 19 Dec | Integration and deployment to Streamlit Cloud. |
| Sun 20 Dec | Real analysis of both restaurants on the deployed app (≥30 successful AWS calls, ≥5 per service). |
| Mon 21 Dec | Charts and README. |
| Tue 22 Dec | Final check and submission (before 23:59 CET). |

## 1.10 Definition of done (for every part)

- Works with `USE_MOCK_AWS=1` without AWS credentials and without errors.
- Works for real on a small batch (5–20 reviews).
- Handles `None` from `call_aws` without crashing.
- Only your own files are changed. No secrets anywhere in the diff.
- Your instructions file was removed before the PR (section 1.8).
- Short docstrings on public functions. No dead code, no debugging prints.

---

# PART 2 — Sebastian's tasks

Your files: `app/analysis.py`, `app/bedrock.py`, `app/ui/tab_analysis.py`, `app/mocks/comprehend_mocks.py`, `app/mocks/bedrock_mocks.py`, any `scripts/sebastian_*.py`. In `README.md`: the **Problem**, **Method** and **Conclusion** sections only.

You own two of the four AWS services, so each needs at least 5 successful real calls on the deployed app.

## Step 0 — Start [HUMAN + agent]

- **[HUMAN]** Follow `docs/agents/claude_code_setup_guide.md`. You should be on branch `sebastian` with `.env` containing `USE_MOCK_AWS=1`.
- Agent: run `git checkout sebastian && git pull origin develop`, then `uv sync`. Start the app in mock mode and confirm it loads.
- **Task 0 (temporary, while Translate is not merged):** add a small dev helper `scripts/sebastian_fake_translate.py` that copies `text_original` into `text_en` for the reviews in `.local_data/` (mock mode only). Never run it against S3.

## Step 1 — Mocks (`app/mocks/comprehend_mocks.py`, `app/mocks/bedrock_mocks.py`)

Mocks must be deterministic and look like the real API responses. Every response includes `"ResponseMetadata": {"RequestId": f"mock-{uuid4()}"}`.

- `("comprehend", "batch_detect_sentiment")`: for each text in `TextList`, pick a sentiment with a simple keyword rule (e.g. "slow", "rude", "expensive", "dirty", "wait" → NEGATIVE; "delicious", "great", "friendly" → POSITIVE; both → MIXED; else NEUTRAL). Return `{"ResultList": [{"Index": i, "Sentiment": ..., "SentimentScore": {"Positive": .., "Negative": .., "Neutral": .., "Mixed": ..}}], "ErrorList": []}`.
- `("comprehend", "batch_detect_key_phrases")`: return `{"ResultList": [{"Index": i, "KeyPhrases": [{"Text": ..., "Score": 0.99}, ...]}], "ErrorList": []}`, using 2–3 short word groups from the text.
- `("bedrock-runtime", "converse")`: read the prompt text. If it asks for topic classification, parse the review IDs in it and return valid JSON with one `food/positive` topic per ID. Otherwise return a short markdown owner report. The response shape is `{"output": {"message": {"role": "assistant", "content": [{"text": ...}]}}, "usage": {"inputTokens": 500, "outputTokens": 200, "totalTokens": 700}, "stopReason": "end_turn"}`.

## Step 2 — Comprehend (`app/analysis.py`)

`analyze_reviews(reviews: list[dict], max_items: int = 50) -> tuple[list[dict], dict]`:
- Pending = records with `text_en` not `None` **and** (`sentiment is None` or `key_phrases is None`), up to `max_items`.
- Texts: `text_en` truncated **safely to 4,500 UTF-8 bytes** (the Comprehend limit is 5,000 bytes per document; truncate by bytes, not characters).
- Batches of **25** (the batch API maximum):
  - `call_aws("comprehend", "batch_detect_sentiment", TextList=texts, LanguageCode="en")`
  - `call_aws("comprehend", "batch_detect_key_phrases", TextList=texts, LanguageCode="en")`
- Map results by `Index`. `sentiment` = `Sentiment`. `sentiment_scores` = the 4 scores with lowercase keys, rounded to 3 decimals. `key_phrases` = the top 5 phrases by `Score`, lowercased and deduplicated.
- Entries in `ErrorList`, or a `None` response → leave those fields `None` and count failures.
- Return the stats: `{"processed", "sentiment_done", "key_phrases_done", "failed", "calls"}`.

Why batches: fewer calls, same price per character. With ~200 reviews that is about 8 calls per operation, comfortably above the 5-call minimum.

## Step 3 — Bedrock (`app/bedrock.py`)

Use the Converse API with `modelId=config.BEDROCK_MODEL_ID`, `inferenceConfig={"maxTokens": ..., "temperature": 0}`. Helper `_ask(system: str, user: str, max_tokens: int) -> str | None` calls `call_aws("bedrock-runtime", "converse", ...)` and returns `response["output"]["message"]["content"][0]["text"]`, or `None`.

**3a. Topic classification:** `classify_topics(reviews, max_items: int = 40, batch_size: int = 10) -> tuple[list[dict], dict]`
- Pending = records with `text_en` and `topics is None`.
- One prompt per batch of 10 reviews. Each review is given as `ID: <review_id>` + text truncated to 800 characters.
- The system prompt says: you classify restaurant reviews. Allowed topics: `food, service, price, wait_time, ambience, cleanliness`. For each review return only the topics actually mentioned, each with sentiment `positive|negative|neutral`. An empty list is allowed. **Return only JSON**: `[{"review_id": "...", "topics": [{"topic": "...", "sentiment": "..."}]}]`.
- Robust parsing: strip code fences, extract the first `[` … last `]`, `json.loads`. Drop topics not in `schema.TOPICS` and normalize the sentiment to lowercase. Reviews missing from the answer keep `topics = None` (they get retried next run). If parsing fails, show an `st.warning` and leave the batch as `None`.
- Return the stats: `{"processed", "classified", "failed", "calls"}`.

**3b. Owner report:** `generate_owner_report(restaurant_id: str, reviews: list[dict]) -> str | None`
- **First compute the facts in Python**, so the model writes and Python counts:
  - n reviews, average rating, sentiment shares (%)
  - for each topic: mentions, % negative, % positive
  - top 10 key phrases in NEGATIVE and in POSITIVE reviews
  - 5 short quotes from the most negative and 5 from the most positive reviews (by score, max 200 characters each)
- Send these facts as a compact JSON block to Nova Lite. Ask for markdown with exactly three sections: **What is working** (3 bullets), **What is not working** (3 bullets), **Top 3 actions for the owner** (concrete, actionable). Max 250 words. **Use only the numbers in the facts and do not invent any.**
- Prepend a small facts table (rendered by Python, not the model) and `storage.save_report(restaurant_id, markdown)`. Return the markdown.

**3c. Comparison (strongly recommended, feeds the Conclusion):** `compare_restaurants(facts_a: dict, facts_b: dict) -> str | None`. One Bedrock call with both fact blocks: "Where does each restaurant win and lose with customers? 5 bullets, numbers only from the facts." Refactor the fact computation into `compute_facts(reviews) -> dict` so 3b and 3c share it.

## Step 4 — Analysis tab (`app/ui/tab_analysis.py`)

`render(restaurant_id)`:
- Progress counters: total reviews, with `text_en`, with sentiment, with key phrases, with topics. If many reviews lack `text_en`: `st.info("Run the Translate tab first.")`.
- **Step A** — slider (5–100, default 25) + button "Run Comprehend (sentiment + key phrases)" → `analyze_reviews` → `save_reviews` → stats.
- **Step B** — slider (10–100, default 20) + button "Classify topics with Bedrock" → `classify_topics` → `save_reviews` → stats.
- **Results in the app** (in-app quick view; the README charts are made separately by Shehryar): sentiment distribution (`st.bar_chart`), a topic × sentiment count table, and the top negative key phrases.
- **Step C** — button "Generate owner report" → show it with `st.markdown`. Show the last saved report (`load_report`) on page load.
- **Step D** — button "Compare both restaurants" (loads both restaurants' reviews) → show the result.
- A download button for the enriched reviews of this restaurant as JSON (handy for checking, never committed).

## Step 5 — Test and deliver

1. Mock mode: run Task 0 helper → Step A → Step B → report → comparison. No errors, the panel shows mock rows, and the fields fill in the stored JSON (`.local_data/reviews/...`).
2. **[HUMAN]** Set `USE_MOCK_AWS=0` locally (with the project AWS key from Emérico and the bucket name in `.env`), on **10 real reviews** that already have `text_en` (after Shehryar's part is merged, or with English reviews only). Run A, B and the report. Check the panel: real request IDs, latency and cost. Read the Bedrock output and tune the prompts if the topics look wrong. Then set `USE_MOCK_AWS=1` again.
3. Run the definition-of-done checklist (section 1.10). Commit, push to `sebastian`, remove `docs/agents/sebastian.md` (section 1.8), and open a PR into `develop` titled "Sebastian: Comprehend, Bedrock, Analysis tab".

## Step 6 — Real analysis day (Sun 20 Dec, on the deployed app)

Together with the team, on the **deployed** `*.streamlit.app` (it uses the graded new access key), for each restaurant: Translate → Comprehend → topics → owner report, then the comparison. Use batches large enough to process the whole dataset (~100 reviews per restaurant), and check the panel for errors. Comprehend and Bedrock will each get well over 5 successful calls.

## Step 7 — README sections (Problem, Method, Conclusion)

- `## Problem`: the question in 2–4 sentences. *Restaurant owners get reviews every day in many languages and can't read them all. What do customers of Figlmüller and Plachutta, two classic Viennese restaurants on the same street, praise and criticize, and how do the two compare?*
- `## Method`: a table of **service → what it does → where in the code**. Outscraper (fetch), S3 (storage), Translate (to English), Comprehend (sentiment, key phrases), Bedrock Nova Lite (topics, owner report, comparison). Add one paragraph on the pipeline and cost control (batching, caching by `null` fields, mock mode).
- `## Conclusion`: 4–6 sentences with the actual findings and their numbers (from Shehryar's results and the comparison output), plus one limitation (e.g. sample size, a short time window, reviews only from the newest period).
- Commit, push to `sebastian`, remove `docs/agents/sebastian.md` (section 1.8), and open a PR into `develop`.
