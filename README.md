# Pearl Legal Issue Summarizer

Production-quality prompt engineering submission for the Pearl Prompt Engineer Technical Challenge.

The system converts noisy legal intake questions into one-line legal issue headlines and appends a US state code only when the evidence is highly confident.

## Architecture

```text
data/inputs.csv
  -> main.py
  -> PromptManager
  -> LegalSummarizer
  -> OpenAI Responses API with structured JSON
  -> StateExtractor validation
  -> output.csv
  -> Evaluator
  -> reports/evaluation_report.md
```

## Project Structure

```text
.
├── data/inputs.csv
├── main.py
├── src/
│   ├── evaluator.py
│   ├── prompt_manager.py
│   ├── prompts.py
│   ├── state_extractor.py
│   ├── summarizer.py
│   └── utils.py
├── tests/
├── reports/
├── notebooks/pearl_assignment.ipynb
├── .github/workflows/python.yml
├── .env.example
└── requirements.txt
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## OpenAI API Setup

1. Create an OpenAI account.
2. Generate an API key from: https://platform.openai.com/api-keys
3. Copy:

```bash
cp .env.example .env
```

4. Add your API key:

```text
OPENAI_API_KEY=sk-...
```

5. Run:

```bash
python main.py
```

6. Never commit `.env` to GitHub.

If `OPENAI_API_KEY` is missing, startup raises:

```text
OPENAI_API_KEY not found. Create a .env file based on .env.example.
```

## Usage

Production OpenAI-backed run:

```bash
python main.py --batch-size 10
```

Local deterministic baseline, useful for CI-style smoke testing without a secret:

```bash
python main.py --offline --batch-size 10
```

Regenerate evaluation from an existing output file:

```bash
python -m src.evaluate_outputs --input output.csv
```

## Prompt Engineering Approach

Five prompt versions are documented in `reports/prompt_iteration_log.md`:

- V1: basic summarization baseline.
- V2: legal issue extraction.
- V3: conservative state detection.
- V4: few-shot structured examples.
- V5: final production prompt with strict JSON output.

The final prompt returns:

```json
{
  "summary": "...",
  "state": "...",
  "confidence": 0.0
}
```

The pipeline then formats the final headline:

```text
Eviction of tenant after probate (NV)
```

## Evaluation Methodology

The evaluator computes:

- Summary length.
- One-line rate.
- State extraction accuracy against conservative input evidence.
- Hallucination rate for unsupported state codes.
- Consistency score for non-empty, properly sized, non-hallucinated headlines.

Current local baseline results are in `reports/evaluation_report.md`.

## Cost Control

Default model:

```python
MODEL = "gpt-4.1-mini"
temperature = 0
```

The pipeline logs:

- Records processed.
- Estimated input tokens.
- Estimated output tokens.
- Estimated cost.

Runtime logs are written to `logs/application.log`.

## Failure Mode Analysis

Important failure modes and mitigations:

- State hallucination: state output is validated against deterministic evidence.
- Multi-state text: repeated or dominant jurisdiction evidence is required.
- Ambiguous abbreviations: risky postal codes are ignored unless explicit as full state names.
- Non-US jurisdictions: state remains blank.
- Vague legal questions: summary stays broad rather than inventing facts.

## Testing and CI

```bash
python -m pytest -q
python -m ruff check .
```

GitHub Actions runs linting and tests on push and pull request.

## Future Improvements

- Add human-labeled gold state and issue-category annotations.
- Track exact token usage from API responses instead of estimates.
- Add issue-category F1 and state precision/recall by category.
- Store prompt experiment outputs for regression comparisons.
- Add a review queue for low-confidence or urgent legal intakes.

