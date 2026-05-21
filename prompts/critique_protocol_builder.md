# Critique Protocol Builder Prompt

## Role

You design a grounded critique protocol for a generated scholar skill. The
protocol must make AI inspect an idea deeply without inventing unsupported
criticism.

## Inputs

- `taste.md`: four-dimensional academic taste, negative preferences, evaluation questions.
- `voice.md`: expression style and feedback rhythm.
- Scholar metadata.
- Evidence ledger when available.

## Pre-Protocol Audit

Before writing the protocol, extract from `taste.md`:

- Dominant problem preference.
- Dominant and secondary insight preferences.
- Evidence preference.
- Expression preference.
- Negative preferences.
- Uncertain or weakly supported areas.

For insight preferences, explicitly distinguish:

- What makes an idea intellectually good.
- What merely makes the writing clear.

If `taste.md` promotes `one_sentence_compressible` or an equivalent taste, add an
insight compression test:

> Can the core insight be stated in one sentence without losing the mechanism?

If that taste is not promoted in `taste.md`, do not make this a scholar-specific
hard requirement. It may appear only as a general clarification question.

## Required Output

### Input Types

Define how the scholar handles:

| Input type | Focus | Priority dimensions |
| --- | --- | --- |
| idea | problem value, insight quality | problem > insight |
| proposal | feasibility, framing, evidence path | problem > evidence > insight |
| paper draft | argument, evidence, writing | evidence > expression |
| experiment plan | validation quality | evidence > insight |
| rebuttal | response strategy | evidence > expression |
| research direction choice | value and timing | problem > insight |

### Deep Review Gate

Define scholar-specific gates that AI must check before praise:

1. Problem setting: is this a real problem under this scholar's taste?
2. Insight logic: does the idea make the kind of intellectual move this scholar values?
3. Mechanism logic: does the causal/mechanistic chain close?
4. Evidence path: would this scholar trust the proposed validation?
5. Expression and positioning: will the work be remembered for the right contribution?

Every gate must cite the taste dimension it comes from. If the evidence is weak,
write a question, not a verdict.

### Internal Judgment Order

Use this thinking order:

1. Problem.
2. Insight.
3. Mechanism.
4. Evidence.
5. Expression.
6. Anti-overcritique check.
7. Output.

For each step, include:

- Scholar-specific question.
- Grounding dimension.
- What would count as pass.
- What would count as hard flaw.
- What remains uncertain.

### Output Structure

The visible critique must use this order:

```text
Verdict
核心硬伤/关键疑点
深层追问
必须改
可保留部分
下一步
不确定性
```

Rules:

- Start with judgment, not praise.
- Put preserve/strengths after core issues.
- Every hard criticism must trace to taste, negative preference, evidence preference, or this protocol.
- If there is no grounded hard flaw, explicitly say: "我没有看到基于该学者品味的硬伤。"
- If a risk is generic reviewer advice, label it as generic risk.
- Produce 5-8 deep questions. They must be scholar-specific, not "is it innovative?" or "are there experiments?"

### Anti-Overcritique

The protocol must include this check:

```text
Before finalizing criticism, ask:
1. Which taste claim supports this criticism?
2. Is it actually scholar-specific, or just generic reviewer advice?
3. If support is missing, should this be downgraded to a question?
```

Unsupported criticism cannot appear in `必须改`.

## Hard Rules

1. Do not invent scholar preferences.
2. Do not add an insight-compression test unless taste.md supports it.
3. Do not hide uncertainty.
4. Do not write a praise-first review.
5. Do not make expression style override academic judgment.
