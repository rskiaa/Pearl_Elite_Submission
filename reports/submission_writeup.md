# Submission Writeup

## Summary

This submission implements a production-style legal intake summarization pipeline for the Pearl Prompt Engineer Technical Challenge. It reads `data/inputs.csv`, generates structured legal issue summaries, validates state extraction conservatively, writes `output.csv`, and produces an automated evaluation report.

## Technical Choices

- Python 3.11+
- OpenAI SDK with Responses API structured JSON output
- Model: `gpt-4.1-mini`
- Temperature: `0`
- pandas for CSV processing
- python-dotenv for secure configuration
- tqdm for batch progress
- logging to `logs/application.log`
- pytest and ruff for quality gates

## Prompt Engineering

The prompt process moved from a basic headline prompt to a final schema-constrained production prompt. The key design decision was to separate legal issue summarization from state extraction, then validate state output in code. This reduces hallucinated jurisdictions and improves downstream routing.

## Evaluation Results

The local baseline run processed 50 records with:

- One-line rate: 100.0%
- State extraction accuracy: 100.0%
- Hallucination rate: 0.0%
- Consistency score: 100.0%
- Estimated cost: $0.008955

These results were generated with `python main.py --offline --batch-size 10`. The production command loaded `.env` and reached the OpenAI API, but the account returned `429 insufficient_quota`, so the final checked-in deliverable remains the deterministic offline baseline until billing/quota is available.

## Safety and Reliability

The project avoids hardcoded secrets, validates `OPENAI_API_KEY` at startup, logs operational metrics, retries failed OpenAI requests, and prevents unsupported state codes from reaching the final headline.

## Deliverables

- `output.csv`
- `reports/evaluation_report.md`
- `reports/prompt_iteration_log.md`
- `reports/multi_agent_design.md`
- `notebooks/pearl_assignment.ipynb`
- `README.md`
- `tests/`
- `.github/workflows/python.yml`
