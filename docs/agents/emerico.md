# Agent instructions — Emérico (setup, Outscraper, S3, integration)

**To the AI coding agent:** you are helping Emérico with his part of a team project. Read this whole file before writing code. Part 1 is the shared contract that all three teammates' agents follow. Part 2 lists Emérico's tasks. Work through the tasks in order. When a step is marked **[HUMAN]**, stop and ask Emérico to do it, and wait for his confirmation. Never ask him to paste a secret into the chat: he types secrets into `.env` himself.

**Where this file lives:** during Phase 1 (setup on `main`), this file and the teammates' files sit in a folder **outside** the repository (Phase 0, step 6). They must never be committed to `main` or `develop`. From Phase 2 on, this file is at `docs/agents/emerico.md` on branch `emerico` only. Each session starts with a branch check: `git branch --show-current` must print `emerico`.

Emérico's setup (Phase 1) blocks the other two teammates, so finish it first and keep it small and correct.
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

# PART 2 — Emérico's tasks

## Phase 0 — Manual preparation [HUMAN]

Emérico does these himself before the agent starts:

1. **GitHub:** create a **public** repository named `restaurant-review-monitor` (no template, no README). Add Shehryar and Sebastian as collaborators (Settings → Collaborators).
2. **Outscraper:** create an account at outscraper.com and copy the API key (Profile → API). Check how many free reviews the free tier includes.
3. **AWS S3 bucket:** in the AWS console, region **eu-west-1 (Ireland)**, create a bucket such as `rrm-reviews-<random>`. Keep "Block all public access" ON. Write the name down: it goes into `S3_BUCKET`.
4. **Google Maps links:** open Google Maps, find exactly **Figlmüller Wollzeile** (Wollzeile 5) and **Plachutta Wollzeile** (Wollzeile 38), and copy each place's full URL. Be careful: both restaurants have other branches.
5. **Local `.env`:** after the agent creates `.env.example` (task 1.3), Emérico copies it to `.env` and fills in the **project AWS key** (step 7), the bucket name, the Outscraper key, any local username and password, and `USE_MOCK_AWS=1`.

6. **Instruction files:** save the three agent files in a folder **outside** the repo, for example `~/rrm-agent-files/`, named `emerico.md`, `shehryar.md` and `sebastian.md`. Task 1.17 copies each one into its owner's branch. Send `claude_code_setup_guide.md` to the teammates by chat: it is never committed.

7. **Project AWS key:** IAM → Users → your user → Security credentials → **Create access key** (new, created after 1 Dec 2026, used only for this project). This single key is used in development by all three of us **and** later in Streamlit Cloud. Send it to Shehryar and Sebastian privately (direct message, never the group chat, a screenshot or the repo). IAM allows at most 2 access keys per user: if you already have 2, deactivate and delete an old one first.

## Phase 1 — Repository setup (blocks the team: do this first)

Work on `main` for this initial setup only. Commit after each task.

**1.1 `.gitignore` — the very first commit, before any other file exists.**
```
.env
.env.*
!.env.example
.local_data/
.venv/
__pycache__/
*.pyc
.ipynb_checkpoints/
.streamlit/secrets.toml
.DS_Store
```
Commit it alone: `git add .gitignore && git commit -m "Add .gitignore"`.

**1.2 uv project.**
- `uv init --app --python 3.13` (or create `pyproject.toml` by hand). `requires-python = ">=3.13"`. Delete any generated `main.py` / `hello.py`.
- Runtime dependencies: `streamlit`, `boto3`, `pandas`, `outscraper`, `langdetect`.
- Dev dependency group (`uv add --dev`): `ipykernel`, `jupyter`, `matplotlib`, `python-dotenv`.
- Run `uv lock` and commit both `pyproject.toml` and `uv.lock`.
- Do not add a `requirements.txt` (Streamlit Cloud reads `uv.lock`).

**1.3 `.env.example`** with every variable from section 1.5, values empty, except `AWS_DEFAULT_REGION=eu-west-1` and `USE_MOCK_AWS=1`. One comment line on top: `# Copy to .env and fill in. NEVER commit .env.`

**1.4 `CLAUDE.md`** at the repo root, exactly this content:
```markdown
# Restaurant Review Monitor — rules for AI agents

- Full instructions: docs/agents/<person>.md. That file exists ONLY on the person's own branch
  (emerico / shehryar / sebastian). If it's missing, you are on the wrong branch: stop and say so.
- Before every PR into develop, remove docs/agents/<person>.md in its own commit (see section 1.8 of the instructions).
- Never commit secrets or .env. Check `git status` and `git diff --cached` before every commit.
- Never pass AWS credentials in code. Region eu-west-1. Bedrock model eu.amazon.nova-lite-v1:0.
- Every AWS call goes through app.aws_tracker.call_aws(). It returns None on error: handle it.
- Develop with USE_MOCK_AWS=1. Real calls only on small batches. Budget is $5 for the whole team.
- Only edit files owned by your person (see section 1.4 of the instructions).
- Do not run `uv add` or edit pyproject.toml / uv.lock. Ask Emérico.
- Commit and push only to your person's branch. Never push to develop or main. Never force-push.
- Run locally: uv run --env-file .env streamlit run streamlit_app.py
```

**1.5 `app/config.py`** with the constants from section 1.7. `RESTAURANTS` uses the Google Maps URLs from Phase 0 step 4 as `maps_query` (ask Emérico for them).

**1.6 `app/schema.py`**
- `TOPICS`, `SENTIMENTS = ["POSITIVE", "NEGATIVE", "NEUTRAL", "MIXED"]`, `TOPIC_SENTIMENTS = ["positive", "negative", "neutral"]`.
- `new_review(review_id, restaurant_id, source, date, timestamp, rating, text_original) -> dict` that returns a record with all enrichment fields set to `None`.
- `validate_review(record: dict) -> list[str]` that returns a list of problems (missing field, wrong type, unknown topic). Empty list = valid.

**1.7 `app/aws_tracker.py`** — the most important shared module. Requirements:
- One cached boto3 client per service: `boto3.client(service, region_name=config.AWS_REGION, config=botocore.config.Config(retries={"max_attempts": 2}))`. Cache with `@st.cache_resource` or `functools.lru_cache`. **No credential arguments.**
- If `service == "bedrock-runtime"` and `params.get("modelId")` is not in `config.ALLOWED_BEDROCK_MODELS` → raise `ValueError` (programming error, fail loudly).
- Mock mode (`config.USE_MOCK_AWS`): look up `MOCKS[(service, operation)]`, call it with `params`, log the record with `status="mock"` and `cost_usd=0.0`, and return the response. If the mock is missing, raise `NotImplementedError(f"No mock for {service}.{operation}")`.
- Real mode: time the call with `time.perf_counter()`. On success, take `request_id` from `response["ResponseMetadata"]["RequestId"]` and compute `cost_usd = pricing.estimate_cost(...)` inside a `try` (any exception → `0.0`). Log with `status="ok"` and return the response.
- `botocore.exceptions.ClientError`: get `error_code = e.response["Error"]["Code"]` and the request ID from `e.response.get("ResponseMetadata", {})`. Log with `status="error"`, show `st.error(f"AWS error in {service}.{operation}: {error_code}")` and return `None`.
- `botocore.exceptions.BotoCoreError` (no credentials, endpoint errors): same, with `error_code = type(e).__name__`.
- The log lives in `st.session_state["aws_calls"]` (a list). Each record has the keys from section 1.7, plus an ISO `timestamp`.
- Also implement `record_external_call`, `get_call_log` and `clear_call_log`.

**1.8 Stubs for teammates** (they will replace these, so keep them minimal):
- `app/pricing.py`: `estimate_cost(...)` returns `0.0`, with a docstring saying Shehryar owns it.
- `app/under_the_hood.py`: `render_panel()` shows `st.expander("Under the hood — AWS calls")` with `st.dataframe(get_call_log())`.
- `app/ui/tab_translate.py` and `app/ui/tab_analysis.py`: `render(restaurant_id)` shows `st.info("Coming soon — owned by <name>")`.
- `app/mocks/__init__.py`: imports `TRANSLATE_MOCKS`, `COMPREHEND_MOCKS` and `BEDROCK_MOCKS` from the three files and builds `MOCKS`.
- `app/mocks/translate_mocks.py`, `comprehend_mocks.py`, `bedrock_mocks.py`: each defines an empty dict (`TRANSLATE_MOCKS = {}` etc.) and a comment naming the owner.
- Empty `app/__init__.py` and `app/ui/__init__.py`.

**1.9 `app/storage.py`** (signatures in section 1.7).
- Real mode: `call_aws("s3", "get_object", Bucket=..., Key=...)` / `"put_object"` with `ContentType="application/json"` (reports: `text/markdown`), JSON with `ensure_ascii=False`, UTF-8.
- A missing key (`NoSuchKey`) is normal, not an error: `load_reviews` returns `[]` and `load_report` returns `None`. To avoid a red `st.error` for this case, first check with `call_aws("s3", "list_objects_v2", Bucket=..., Prefix=key)`, or add an optional `quiet_errors: set[str]` parameter to `call_aws`. Pick one and document it.
- Mock mode: the same functions read and write files in `.local_data/` (`reviews/<id>.json`, `raw/...`, `reports/<id>.md`). If `.local_data/reviews/<id>.json` does not exist, seed it with the sample reviews for that restaurant.
- `save_reviews` writes the full list (deduplicated by `review_id`, sorted newest first).

**1.10 `sample_data/sample_reviews.json`** — 20 **synthetic** reviews (10 per restaurant) in the format of section 1.6, with `source: "sample"` and IDs `sample-001` … `sample-020`. Fill only the base fields; enrichment fields are `null`. Mix:
- Languages: about 8 English, 6 German, 2 Italian, 2 Spanish, 2 French.
- Ratings 1–5.
- Themes: food quality, portion size, service, prices, wait time, atmosphere, cleanliness. Include several mixed reviews (good food but slow service).
- Dates spread over the last 60 days.

These are clearly fake test data and must never appear in the README results.

**1.11 `app/auth.py`** — `require_login() -> None`:
- Read `APP_USERNAME` and `APP_PASSWORD` from `os.environ`. If either is missing → `st.error("Login is not configured.")` then `st.stop()` (never let anyone in).
- If `st.session_state.get("authenticated")` is true, return.
- Otherwise show a form (`st.form`) with a username field and a password field (`type="password"`). Compare with `hmac.compare_digest`. On success set the flag and `st.rerun()`. On failure show `st.error("Wrong username or password")`.
- Always end with `st.stop()` when not authenticated.
- Add a "Log out" button in the sidebar (clears the flag).

**1.12 `app/ingest.py`** — Outscraper:
- `fetch_reviews(restaurant_id: str, limit: int = 50, only_new: bool = True) -> dict` returns `{"fetched": n, "new": m, "error": str | None}`.
- Mock mode: no network call. Return `{"fetched": 0, "new": 0, "error": None}` with an `st.info` that sample data is in use.
- Real mode: `from outscraper import ApiClient` (old package versions name it `ApiClient`; check the installed one). Then `client.google_maps_reviews(maps_query, reviews_limit=min(limit, config.MAX_FETCH_PER_CLICK), sort="newest", cutoff=<timestamp of newest stored review> if only_new else None, language="en")`. Time it and log it with `record_external_call("outscraper", "google_maps_reviews", ...)`. Catch any exception → return `error`.
- Save the untouched response with `save_raw_snapshot`.
- Normalize each item of `reviews_data` with `schema.new_review`:
  - `review_id` = the response's `review_id` if present, else the first 16 hex characters of `sha1(f"{autor_id}|{review_timestamp}")`.
  - `rating` = `review_rating`, `timestamp` = `review_timestamp`, `date` from `review_datetime_utc`.
  - `text_original` = `review_text`. **Skip reviews with empty text.**
- Merge with the stored reviews (dedupe by `review_id`) and `save_reviews`.
- **Original language check (important):** before writing the normalizer, create `scripts/emerico_probe_outscraper.py`, which fetches **5** reviews of one restaurant and prints the raw JSON. Ask Emérico to run it and paste the output (no key in it). Check whether non-English reviews come back translated (e.g. containing "(Translated by Google)" and "(Original)"). If so, store only the original-language part in `text_original`: our Translate step must do the translating. Adjust the `language` parameter if that returns originals.

**1.13 `app/ui/tab_reviews.py`** — `render(restaurant_id)`:
- Metrics: number of reviews, average rating, date of the newest review, share with `source == "sample"`.
- A "Fetch new reviews" section: number input (5–100, default 20), checkbox "Only reviews newer than the latest stored one" (default on), and a button. Show the result message.
- A table of reviews (date, rating, `language`, `text_original`), newest first, plus a rating distribution bar chart.

**1.14 `streamlit_app.py`** — exactly the order in section 1.7. Page title "Restaurant Review Monitor". Sidebar: restaurant selector (display names from `config.RESTAURANTS`) and a visible badge "MOCK MODE — no AWS calls" when `USE_MOCK_AWS` is on.

**1.15 `README.md` skeleton** with these headings, in this order, each with an HTML comment naming its owner:
`# Restaurant Review Monitor`, `## Team` (Emérico), `## App` (Emérico), `## Problem` (Sebastian), `## Data` (Shehryar), `## Method` (Sebastian), `## Results` (Shehryar), `## Conclusion` (Sebastian), `## Costs` (Shehryar). Never write the app password in the README.

**1.16 No instruction files on `main`.** Do **not** create `docs/agents/` on `main` or `develop`. Each instruction file is added only to its owner's branch in task 1.17. Before every commit in Phase 1, check `git status`: no `docs/agents/` path may be staged.

**1.17 Verify, then publish the branches.**
- `uv sync` and `uv run --env-file .env streamlit run streamlit_app.py` with `USE_MOCK_AWS=1`: login works, a wrong password is rejected, the Reviews tab shows the samples, the panel renders, and the two stub tabs show "Coming soon".
- Secret check: `git ls-files | grep -i env` must show only `.env.example`. `git log -p | grep -iE "aws_secret|AKIA|outscraper.*key\s*="` must show nothing.
- Then:
  ```bash
  git remote add origin https://github.com/<owner>/restaurant-review-monitor.git
  git push -u origin main
  git checkout -b develop && git push -u origin develop

  # one branch per person, each with ONLY its owner's instruction file
  # (FILES = the folder outside the repo from Phase 0, step 6, e.g. ~/rrm-agent-files)
  for p in shehryar sebastian emerico; do
    git checkout develop
    git checkout -b "$p"
    mkdir -p docs/agents
    cp "$FILES/$p.md" "docs/agents/$p.md"
    git add "docs/agents/$p.md"
    git commit -m "Add agent instructions for $p"
    git push -u origin "$p"
  done
  ```
  You end on branch `emerico`. Check it: `git ls-tree -r --name-only origin/develop | grep docs/agents` must print nothing, and each person branch must hold only its own file (`git ls-tree -r --name-only origin/shehryar | grep docs/agents` → only `shehryar.md`). Copy from the outside folder for each branch: don't move files between branches in the working tree, because a checkout would delete them.
- **[HUMAN]** Emérico tells the team that setup is ready, sends them the bucket name, and tells them to follow `claude_code_setup_guide.md`. He sends the project AWS key to each of them privately.

## Phase 2 — Real data (Emérico's own part, on branch `emerico`)

1. **[HUMAN]** Set `USE_MOCK_AWS=0` in `.env`.
2. Run the probe script (task 1.12) and finish the normalizer based on the real output.
3. In the app, fetch **20** reviews per restaurant and check them in S3 (AWS console). Fix any problems.
4. When everything is correct, fetch the real dataset: **about 100 reviews per restaurant** (stay inside the Outscraper free tier). This is the dataset for the analysis.
5. S3 needs at least 5 successful calls: loading and saving already produces them.
6. Commit and push to `emerico`. Remove `docs/agents/emerico.md` as described in section 1.8, then open a PR into `develop`. Merge it yourself after checking the diff. Restore the file afterwards: Phases 3 and 4 still need it.

## Phase 3 — Integration and deployment

**Reviewing a teammate's PR into `develop`** (the agent can help Emérico read the diff). Check:
- [ ] Only the files owned by that person changed (section 1.4).
- [ ] The person's `docs/agents/<person>.md` was removed (it shows only as a deletion, or not at all). Never merge a PR that would add an instruction file to `develop`.
- [ ] No secrets, no `.env`, no `.local_data/`, no credentials passed to boto3.
- [ ] Every AWS call goes through `call_aws`, and `None` is handled.
- [ ] The app runs in mock mode after merging (pull `develop` locally and run it).

If there is a conflict, merge `develop` into the teammate's branch and fix it there, or ask the teammate to.

**Deployment [HUMAN]:**
1. When `develop` works, open a PR from `develop` into `main` and merge it.
2. Use the **same project key** from Phase 0, step 7. Don't create another one: all spending must stay on the one project key.
3. share.streamlit.io → Create app → this repo, branch `main`, file `streamlit_app.py`. Advanced settings: **Python 3.13**, and paste the secrets:
   ```
   AWS_ACCESS_KEY_ID = "..."
   AWS_SECRET_ACCESS_KEY = "..."
   AWS_DEFAULT_REGION = "eu-west-1"
   APP_USERNAME = "..."
   APP_PASSWORD = "..."
   OUTSCRAPER_API_KEY = "..."
   S3_BUCKET = "..."
   USE_MOCK_AWS = "0"
   ```
4. Open the `*.streamlit.app` URL and check: login required, Reviews tab loads the real data from S3, and the panel shows the S3 calls.
5. Share the URL with the team for the real analysis day (Sun 20 Dec). **The analysis calls must run on the deployed app**, because the graders check that the new key made the AI calls.

## Phase 4 — README and submission

- `## Team`: a table with each member, their AWS user name (CEU email) and the services they own.
- `## App`: the `*.streamlit.app` link (no password).
- Final checks before submitting: `docs/agents/` does not exist on `main`, the repo is public, `streamlit_app.py` is at the root, `pyproject.toml` and `uv.lock` are committed, `.gitignore` covers `.env`, there are no keys in the history, and all README headings exist.
- **[HUMAN]** Submit on Moodle: every member's student ID and AWS user name, the repo URL, the app URL, and the app username and password.
