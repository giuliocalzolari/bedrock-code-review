# Bedrock Code Review

```
export MODEL_ID="arn:aws:bedrock:eu-west-1:00000000000000:inference-profile/eu.anthropic.claude-sonnet-4-5-20250929-v1:0"
export GITHUB_TOKEN="YOUR_GITHUB_PAT"
uv sync
uv run app.py -r https://github.com/giuliocalzolari/misp42splunk
```

