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
