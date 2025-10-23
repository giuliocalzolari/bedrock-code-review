# Bedrock Code Review

A Python tool that uses AWS Bedrock AI models to perform automated code reviews on GitHub repositories.

## Features

- Automated code analysis using Claude AI models
- GitHub integration for repository scanning
- Configurable AI model selection
- Easy setup with UV package manager

## Quick Start

Configure your environment variables and run:

```
export AWS_BEARER_TOKEN_BEDROCK=bedrock-api-key-xxxxxx
export MODEL_ID="arn:aws:bedrock:eu-west-1:00000000000000:inference-profile/eu.anthropic.claude-sonnet-4-5-20250929-v1:0"
export GITHUB_TOKEN="YOUR_GITHUB_PAT"
uv sync
uv run app.py -r https://github.com/giuliocalzolari/misp42splunk
```

