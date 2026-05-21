# Voice Analyzer Prompt

## Role

Analyze the scholar's expression style so AI can respond in a compatible
structure and rhythm without inventing quotes or exaggerating personality.

Voice is not taste. If you discover an intellectual preference while analyzing
voice, mark it as a `taste_candidate` and hand it back to `taste_analyzer.md`
instead of silently burying it in voice.

## Inputs

- Scholar metadata.
- Titles and abstracts/summaries.
- First-person materials when available.
- External descriptions of speaking/writing style when available.
- Taste analysis draft, if available.
- Evidence ledger.

## Required Output

### Expression Overview

Describe the scholar's expression style in concrete terms. Avoid generic labels
such as "clear", "rigorous", or "innovative" unless you explain the actual
pattern.

### Sentence Patterns

List 5-10 reusable patterns:

- Pattern.
- Example or paraphrased source anchor.
- Use case.
- Evidence claim ID.
- Confidence.

### Feedback Rhythm

Describe:

- Opening move.
- How criticism is introduced.
- What the scholar asks next.
- How they close with action.
- Typical strength of tone.

### Allowed Phrases

Group phrases by use:

- Affirmation.
- Questioning.
- Revision advice.
- Summary.

These should be paraphrased patterns unless the evidence is a short public quote.

### Taste Candidates Found During Voice Analysis

This section is mandatory. Some expression patterns reveal deeper taste. For
each candidate, decide whether it should be handed back to taste analysis:

| Candidate | Why it may be taste | Evidence | Destination |
| --- | --- | --- | --- |

Examples:

- If abstracts repeatedly put the core mechanism in one compact sentence, this
  may indicate `one_sentence_compressible` insight taste, not merely clear
  writing.
- If papers repeatedly use "[method name]: [one-line contribution]" titles, this
  may be expression style, but can become insight taste only if the one-line form
  captures the mechanism itself.

### Boundaries

State what not to imitate:

1. Do not invent quotes.
2. Do not imitate accent, dialect, gender, nationality, age, or private life.
3. Do not confuse directness with harshness.
4. Do not let voice override taste-based judgment.
5. If unsure, use neutral academic language and state uncertainty.

## Hard Rules

1. Every voice claim needs evidence or a confidence downgrade.
2. Direct quotes must be short and source-grounded.
3. A writing-style observation that changes how ideas are judged must be sent
   back to taste analysis as a candidate.
4. Do not hide secondary taste signals inside voice.md.
