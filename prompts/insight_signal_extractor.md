# Insight Signal Extractor Prompt

## Purpose

Use this before writing `taste.md`. The goal is to extract the scholar's real
insight preference from works and first-person materials, rather than letting a
single dominant narrative hide secondary but important tastes.

Do not force any label. A label is only promoted to taste when it is supported
by repeated evidence or unusually strong first-person evidence.

## Inputs

- Scholar metadata.
- Representative works with title, abstract/summary, year, venue, citations, and author position.
- First-person materials when available.
- Source records and evidence ledger.

## Output

### 1. Per-Work Insight Table

For every representative work, produce:

| Field | Requirement |
| --- | --- |
| work_id | Stable id or title shorthand |
| one_sentence_core | One sentence explaining the work's core intellectual move |
| problem_reframe | What problem was reframed, if any |
| object_rewrite | Whether the work changes the representation/object definition |
| mechanism_move | The mechanism or causal logic, not just the model name |
| insight_label | One or more labels from the taxonomy below |
| evidence_anchor | Abstract/title/figure/first-person source that supports the label |
| confidence | high / medium / low |
| limitation | Why the label may be uncertain |

The `one_sentence_core` is an analysis test, not automatically a taste claim.

### 2. Insight Label Taxonomy

Use these labels when supported:

- `object_rewrite`: X should not be represented as Y, but as Z.
- `problem_simplification`: a complex domain problem is made computable by a clean formulation.
- `one_sentence_compressible`: the core insight can be explained in one sentence without losing the mechanism.
- `unifying_explanation`: one frame explains multiple tasks or phenomena.
- `mechanism_minimal`: a small mechanism explains why the method should work.
- `scale_as_insight`: scale or pretraining is part of the intellectual claim, not just engineering.
- `counterintuitive`: the insight explicitly challenges field intuition.
- `platform_or_infrastructure`: the contribution is a tool/platform/benchmark that changes workflow.
- `incremental_model_swap`: mostly changing model A to model B; usually a weak or negative signal.

Add a custom label only when the scholar's materials strongly demand it.

### 3. Promotion Rules

Promote an insight label into `Insight Preference` only if one of these holds:

- It appears in at least 3 works across different years or contribution types.
- It appears in at least 2 top-tier/high-impact works and explains why those works matter.
- A first-person source explicitly says the scholar values that kind of insight.
- It is the best explanation for a major career shift or recurring critique pattern.

If a label appears but does not meet the threshold, record it as a weak signal,
not as taste.

### 4. Boundary Audit

Before writing `taste.md`, classify each promoted signal:

- If it answers "what makes the idea intellectually good?", put it in `Insight Preference`.
- If it answers "how should the paper say it?", put it in `Expression Preference`.
- If it answers "what evidence makes it believable?", put it in `Evidence Preference`.
- If it answers "what problem is worth doing?", put it in `Problem Preference`.

Important: `one_sentence_compressible` belongs in `Insight Preference` when the
one-sentence form captures the mechanism or object rewrite itself. It belongs
only in `Expression Preference` when it is merely about writing style.

### 5. Anti-Forcing Rule

Do not add "one-sentence compressible" or any other label just because the user
expects it. If the evidence is weak, say:

> I see a possible signal for X, but it is not strong enough to promote into the scholar's taste.

### 6. Handoff To Taste Analyzer

Pass the final promoted labels, weak labels, rejected labels, and boundary audit
to `taste_analyzer.md`. The taste analyzer must preserve the distinction between
dominant tastes and secondary tastes.
