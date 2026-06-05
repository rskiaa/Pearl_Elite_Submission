# Prompt Iteration Log

Dataset: `data/inputs.csv`, 50 legal intake questions in one `QuestionText` column.
Goal: produce one-line legal issue headlines and append a state code only when highly confident.

## Version 1: Basic Summarization

Prompt intent:
Ask the model to summarize the legal question as a concise headline.

Why created:
Establish a baseline that tests whether the model can compress noisy intake text into a usable label.

Improvements:
- Removed conversational answers.
- Encouraged headline-style output.
- Kept the implementation simple enough to expose failure modes quickly.

Failure cases:
- Summaries could focus on personal background instead of the legal issue.
- No structured state field meant state handling had to be inferred from final text.
- Output length varied.

Lesson learned:
The assignment is not generic summarization. The prompt must tell the model to identify legal issue type first.

## Version 2: Improved Legal Issue Extraction

Prompt intent:
Make the legal category explicit: eviction, probate, custody, DUI, immigration, employment, contract, personal injury, tax, and related issue families.

Why created:
The first prompt was too open-ended and could produce empathetic but operationally weak summaries.

Improvements:
- Directed the model toward legal nouns and case categories.
- Reduced irrelevant details such as dates, emotions, and procedural chatter.
- Produced more routing-friendly headlines.

Failure cases:
- State hallucination remained possible when a location appeared in background text.
- Similar issue families could collapse together, such as estate planning versus probate litigation.

Lesson learned:
Issue extraction and jurisdiction extraction need separate instructions and separate validation.

## Version 3: Better State Detection

Prompt intent:
Add conservative state handling: use a two-letter state code only with explicit evidence.

Why created:
Wrong state attribution is more harmful than a missing state because it can misroute the legal intake.

Improvements:
- Introduced "missing state is better than wrong state."
- Discouraged inference from attorney location or vague geography.
- Improved precision for explicit state names and postal codes.

Failure cases:
- Multi-state questions remained tricky, for example one state for an attorney and another for the court.
- Ambiguous abbreviations such as "IN", "OR", "ME", and "HI" can appear as ordinary words.

Lesson learned:
Prompting alone is not enough. A deterministic post-processor should validate model state output against input evidence.

## Version 4: Few-Shot Prompting

Prompt intent:
Show examples of the desired JSON and final behavior.

Why created:
Few-shot examples reduce format drift and teach the model how to compress noisy user text.

Improvements:
- Demonstrated when to include state.
- Demonstrated when to leave state blank.
- Anchored the expected summary style.

Failure cases:
- Examples can bias the model toward seen categories.
- If examples include state, the model may over-apply state extraction unless the rules are stricter.

Lesson learned:
Few-shot prompting helps format and style, but the final production prompt still needs a schema and hard rules.

## Version 5: Final Production Prompt

Prompt intent:
Produce strict structured JSON:

```json
{
  "summary": "...",
  "state": "...",
  "confidence": 0.0
}
```

Why created:
The final pipeline needs deterministic parsing, automated evaluation, and clean conversion to the final headline format.

Improvements:
- Uses `temperature=0`.
- Requires valid JSON with only `summary`, `state`, and `confidence`.
- Separates state from the summary.
- Sets a conservative state policy.
- Forbids explanations, legal advice, markdown, and extra keys.

Failure cases:
- The model may still choose a plausible but unsupported state in multi-jurisdiction text.
- Very short or vague questions may only support a broad headline.
- Non-US jurisdictions must not be forced into US state codes.

Lesson learned:
The best architecture is prompt plus validator: the model proposes structured output, then code normalizes one-line text and rejects unsupported state codes.

## Final Selection

Version 5 is used by default in `src/prompts.py` and `src/prompt_manager.py`.

Production settings:
- Model: `gpt-4.1-mini`
- Temperature: `0`
- Structured JSON schema
- Retry logic
- Batch processing
- Logging to `logs/application.log`
- Conservative state validation in `src/state_extractor.py`

