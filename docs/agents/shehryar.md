# Agent instructions — Shehryar (Translate, costs, "Under the hood" panel, results)

**To the AI coding agent:** you are helping Shehryar with his part of a team project. Read this whole file before writing code. Part 1 is the shared contract that all three teammates' agents follow. Part 2 lists Shehryar's tasks. Work through them in order. When a step is marked **[HUMAN]**, stop and ask Shehryar to do it, and wait for his confirmation. Never ask him to paste a secret into the chat: he types secrets into `.env` himself.

**First, a branch check:** `git branch --show-current` must print `shehryar`, and this file must be at `docs/agents/shehryar.md`. If not, stop and tell Shehryar he is on the wrong branch.

**Start only after Emérico's setup is on `develop`.** Check that `app/aws_tracker.py`, `app/storage.py` and `sample_data/sample_reviews.json` exist. If they don't, stop and tell Shehryar.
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

# PART 2 — Shehryar's tasks

Your files: `app/translate.py`, `app/pricing.py`, `app/under_the_hood.py`, `app/ui/tab_translate.py`, `app/mocks/translate_mocks.py`, `notebooks/results.ipynb`, `results/`, any `scripts/shehryar_*.py`. In `README.md`: the **Data**, **Results** and **Costs** sections only.

These items are graded: the panel (8 pts), cost per call from a price table (5 pts), the results charts (15 pts) and the costs section (3 pts). They matter.

## Step 0 — Start [HUMAN + agent]

- **[HUMAN]** Follow `docs/agents/claude_code_setup_guide.md`. You should be on branch `shehryar` with `.env` containing `USE_MOCK_AWS=1`.
- Agent: run `git checkout shehryar && git pull origin develop`, then `uv sync`. Start the app in mock mode and confirm it loads.

## Step 1 — Translate mocks (`app/mocks/translate_mocks.py`)

`TRANSLATE_MOCKS = {("translate", "translate_text"): mock_translate_text}`.

The mock returns:
```python
{"TranslatedText": "[MOCK EN] " + params["Text"],
 "SourceLanguageCode": params.get("SourceLanguageCode", "auto"),
 "TargetLanguageCode": "en",
 "ResponseMetadata": {"RequestId": f"mock-{uuid4()}"}}
```

## Step 2 — Translation logic (`app/translate.py`)

`translate_reviews(reviews: list[dict], max_items: int = 20) -> tuple[list[dict], dict]`

Processes only records where `text_en is None`, at most `max_items` per run. For each record:
1. Detect the language with `langdetect` (set `DetectorFactory.seed = 0` for stable results; wrap in try/except, fallback `"unknown"`). Normalize codes to what Translate accepts (`zh-cn` → `zh`, `zh-tw` → `zh-TW`). Store the code in `language`.
2. If the language is `"en"`: `text_en = text_original`. **No AWS call** (this saves money).
3. Otherwise: `call_aws("translate", "translate_text", Text=text[:1500], SourceLanguageCode=<code>, TargetLanguageCode="en")`. Use `"auto"` only if detection failed (auto mode may also call Comprehend internally). Store `response["TranslatedText"]` in `text_en`. If the response says a different `SourceLanguageCode`, keep the response's code in `language`.
4. If `call_aws` returns `None`, leave `text_en` as `None` and count a failure. Continue with the next review.

Return the updated list and stats: `{"processed", "translated", "already_english", "failed", "characters_sent"}`.

## Step 3 — Translate tab (`app/ui/tab_translate.py`)

`render(restaurant_id)`:
- Load reviews with `storage.load_reviews`.
- Show counts: total, already translated, pending, and pending non-English when known. Show a language distribution bar chart for reviews that have a `language`.
- Slider "Reviews to process this run" (1–100, default 20).
- **Before the button**, an estimated cost: sum the characters of the pending texts in the batch (capped at 1500 each) × the Translate price from `pricing.py`. This shows the budget is managed.
- Button "Translate pending reviews" → `translate_reviews` → `storage.save_reviews` → show the stats with `st.success` / `st.warning`.
- A table of translated reviews: language, `text_original`, `text_en`.

## Step 4 — Price table and cost estimate (`app/pricing.py`)

Replace the stub. Requirements:
- A `PRICES` dict at the top of the file. Each entry gets a comment with the source URL and the date checked. **[HUMAN + agent]** Verify every price on the official AWS pricing pages for **eu-west-1** (Bedrock Nova uses the EU cross-region profile; check its price). The values below are starting points, not verified:

| Service / operation | Price basis | Starting value (verify) |
|---|---|---|
| translate `translate_text` | per character | $15 per 1M characters |
| comprehend `detect_sentiment`, `detect_key_phrases`, `detect_dominant_language` | per unit of 100 characters, **minimum 3 units per document** | $0.0001 per unit |
| comprehend `batch_detect_sentiment`, `batch_detect_key_phrases` | same, summed over every text in `TextList` | same |
| bedrock-runtime `converse`, Nova Lite | per 1K input / output tokens, from `response["usage"]` | about $0.00006 in / $0.00024 out |
| bedrock-runtime `converse`, Nova Micro | same | about $0.000035 in / $0.00014 out |
| s3 `put_object`, `list_objects_v2` | per request | $0.005 per 1,000 |
| s3 `get_object`, `head_object` | per request | $0.0004 per 1,000 |

- `estimate_cost(service, operation, params, response) -> float` computes from `params` (characters, text lists) and `response` (Bedrock `usage.inputTokens` / `usage.outputTokens`, keyed by `params["modelId"]`). Unknown operation → `0.0`. It must never raise.
- Also expose `estimate_translate_cost(characters: int) -> float` for the Translate tab.
- Add `scripts/shehryar_check_pricing.py`, which prints the estimate for a few hand-made examples (1,000 characters through Translate; one 250-character text through Comprehend = 3 units; a Bedrock usage of 1,000 in / 300 out). Check the numbers by hand.

## Step 5 — "Under the hood" panel (`app/under_the_hood.py`)

`render_panel() -> None`, rendered at the bottom of every page:
- `st.expander("Under the hood — every AWS call", expanded=False)`.
- At the top, metrics: total AWS calls, successful calls, errors, total estimated cost (USD, 6 decimals).
- The main table, newest first, **one row per call**: time, service, operation, request ID, latency (ms), status, error code, estimated cost (USD). External calls (Outscraper) are shown too, with status `external`. Mock calls show status `mock`.
- A summary table per service: calls, successful calls, total cost.
- Buttons: "Download call log (CSV)" (`st.download_button`) and "Clear log".
- When the log is empty: `st.caption("No AWS calls yet in this session.")`.

This panel is graded (service, operation, request ID and latency for each call, plus cost per call), so every column must be visible.

## Step 6 — Test and deliver the app part

1. Mock mode: run Translate on the sample reviews. English reviews are copied, the others get `[MOCK EN]`, and the panel shows mock rows.
2. **[HUMAN]** Set `USE_MOCK_AWS=0` locally (with the project AWS key from Emérico and the bucket name in `.env`). Translate **5** real reviews. Check the panel: real request IDs, latency and cost. Then set `USE_MOCK_AWS=1` again.
3. Run the definition-of-done checklist (section 1.10). Commit, push to `shehryar`, remove `docs/agents/shehryar.md` (section 1.8), and open a PR into `develop` titled "Shehryar: Translate, pricing, Under the hood panel".

## Step 7 — Results notebook (after the real analysis on Sun 20 Dec)

`notebooks/results.ipynb`. The notebook runs outside Streamlit, so it reads the data straight from S3 with plain boto3: `load_dotenv()`, `boto3.client("s3", region_name="eu-west-1")`, `get_object` for `reviews/figlmueller.json` and `reviews/plachutta.json`. These reads are allowed outside `call_aws`. **Never commit the review data itself.** Only commit the notebook and the exported figures.

Build a pandas DataFrame with both restaurants and export at least these exhibits to `results/` (PNG with matplotlib, readable titles and axis labels, restaurant names in the legend):

1. **Sentiment share per restaurant**: a 100% stacked horizontal bar (POSITIVE / NEUTRAL / MIXED / NEGATIVE), with n per restaurant in the label.
2. **What drives praise and complaints**: for each topic, the share of mentions that are negative vs positive per restaurant (grouped bars, topics on the y-axis, sorted by negative share). This is the main finding.
3. **Star rating vs. Comprehend sentiment**: a crosstab table (rows = stars 1–5, columns = sentiment, cells = %), exported as a markdown table for the README. It shows how far the stars agree with the text.
4. *(Optional)* The most frequent negative key phrases per restaurant (top 10 table).
5. **Cost table**: from the call-log CSV downloaded from the deployed app after the analysis run (Step 8), calls and cost per service.

Each exhibit gets one or two sentences of interpretation in the notebook (markdown cells). Use only real data (`source == "outscraper"`), never the samples.

## Step 8 — README sections (Data, Results, Costs)

- **[HUMAN]** After the team's analysis run on the deployed app, download the call log CSV from the panel and save it locally (not committed if it contains anything sensitive; request IDs are fine). Also check the real spend in the AWS console (Billing → Cost Explorer, if you have access).
- `## Data`: the source (Google Maps reviews collected with [Outscraper](https://outscraper.com)), links to both Google Maps pages, the date range, the number of reviews per restaurant, the language mix, and how many needed translation.
- `## Results`: embed the PNGs (`![...](results/...png)`) and the tables, each with 1–2 sentences of interpretation. Link the notebook: `[notebooks/results.ipynb](notebooks/results.ipynb)`. At least 3 charts or tables (15 points).
- `## Costs`: one line per service plus a total, covering development and all trial and error, e.g. `Translate: ~45,000 characters over ~120 calls: $0.68`. Use the call log plus an allowance for development runs. **The total must stay under $5.**
- Commit, push to `shehryar`, remove `docs/agents/shehryar.md` (section 1.8), and open a PR into `develop`.
