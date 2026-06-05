# Evaluation Report

## Results

| Metric | Value |
| --- | ---: |
| Records | 50 |
| Average summary words | 4.84 |
| Max summary words | 6 |
| One-line rate | 100.0% |
| State extraction accuracy | 100.0% |
| Hallucination rate | 0.0% |
| Consistency score | 100.0% |

## Charts

| Metric | Score | Bar |
| --- | ---: | --- |
| One-line rate | 100.0% | #################### |
| State accuracy | 100.0% | #################### |
| No hallucination | 100.0% | #################### |
| Consistency | 100.0% | #################### |

## Findings

- The evaluator treats explicit state evidence from the input as the reference signal.
- State accuracy measures recall when the input contains high-confidence state evidence.
- Hallucination rate measures generated states that are not supported by conservative extraction.
- Consistency rewards non-empty one-line headlines with appropriate length and no unsupported state.

## Failure Mode Notes

- Some city-only references are intentionally omitted unless the city is distinctive in this dataset.
- Non-US jurisdictions are not converted into US state codes.
- Abbreviations such as "IN", "OR", "ME", and "HI" are handled conservatively because they often appear as ordinary words.
