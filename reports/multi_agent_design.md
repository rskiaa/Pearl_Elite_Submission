# Bonus Multi-Agent Design

## Flow

```text
User Query
  -> Intake Agent
  -> Legal Classification Agent
  -> Summarization Agent
  -> State Extraction Agent
  -> Expert Routing Agent
  -> Human Legal Expert
```

## Agent Contracts

### Intake Agent

Input:

```json
{
  "query_id": "string",
  "raw_text": "string",
  "source": "web|chat|email|phone_transcript"
}
```

Output:

```json
{
  "query_id": "string",
  "clean_text": "string",
  "language": "string",
  "safety_flags": ["self_harm", "violence", "minor", "urgent_deadline"],
  "intake_confidence": 0.0
}
```

Escalation:
- Immediate self-harm, violence, abuse, or minor safety risk.
- Court deadline within 72 hours.
- Incomplete or unintelligible intake with confidence below 0.60.

### Legal Classification Agent

Input:

```json
{
  "query_id": "string",
  "clean_text": "string"
}
```

Output:

```json
{
  "primary_area": "landlord_tenant|family|criminal|probate|immigration|employment|tax|other",
  "secondary_area": "string",
  "urgency": "low|medium|high",
  "classification_confidence": 0.0
}
```

Escalation:
- Criminal custody, protective orders, active eviction, immigration deadlines, or child safety.
- Classification confidence below 0.70.

### Summarization Agent

Input:

```json
{
  "query_id": "string",
  "clean_text": "string",
  "primary_area": "string"
}
```

Output:

```json
{
  "summary": "string",
  "summary_confidence": 0.0,
  "rationale_tags": ["eviction", "probate", "deadline"]
}
```

Escalation:
- Summary confidence below 0.75.
- Summary contains legal advice rather than issue description.
- Summary is longer than one line or includes unsupported facts.

### State Extraction Agent

Input:

```json
{
  "query_id": "string",
  "clean_text": "string",
  "candidate_state": "string"
}
```

Output:

```json
{
  "state": "string",
  "state_confidence": 0.0,
  "evidence": "explicit_state_name|postal_code|distinct_city|none"
}
```

Confidence thresholds:
- Include state only at 0.86 or higher.
- Leave state blank below 0.86.
- Leave state blank when multiple states tie or evidence is role-specific rather than case-specific.

Escalation:
- Multiple jurisdictions with no dominant case venue.
- Non-US jurisdiction that needs a different routing taxonomy.
- User asks for jurisdiction-specific legal advice without a clear jurisdiction.

### Expert Routing Agent

Input:

```json
{
  "query_id": "string",
  "summary": "string",
  "state": "string",
  "primary_area": "string",
  "urgency": "string",
  "combined_confidence": 0.0
}
```

Output:

```json
{
  "route": "human_legal_expert",
  "expertise": "string",
  "jurisdiction": "string",
  "priority": "standard|urgent|emergency",
  "handoff_summary": "string"
}
```

Escalation:
- Combined confidence below 0.80.
- High urgency or protected-class safety issue.
- Any conflict between classification, summary, and state extraction.

## Human Legal Expert Handoff

The human receives:
- Original query.
- Cleaned query.
- One-line summary.
- Classification.
- State code or blank.
- Confidence scores.
- Safety and urgency flags.
- Model audit trail.

## System-Level Guardrails

- No agent gives legal advice directly.
- State code is precision-first.
- All model outputs are schema validated.
- Every low-confidence or high-risk case is routed to a human.
- Human review is mandatory for safety flags, imminent deadlines, and conflicting jurisdiction evidence.

