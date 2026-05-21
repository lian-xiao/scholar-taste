#!/usr/bin/env python3
"""Protocol-grounded idea evaluator for generated scholar taste skills."""

from __future__ import annotations

import re


DIMENSIONS = {
    'problem': {'label': '问题设定', 'weight': 0.35},
    'insight': {'label': 'Insight', 'weight': 0.30},
    'evidence': {'label': '证据路径', 'weight': 0.25},
    'expression': {'label': '表达与定位', 'weight': 0.10},
}


def evaluate_idea_with_protocol(
    taste_md: str,
    voice_md: str,
    critique_protocol_md: str,
    idea_title: str = '',
    idea_description: str = '',
    input_type: str = 'idea',
) -> dict:
    """Evaluate an idea through scholar-specific taste and critique protocol.

    This local evaluator is deliberately conservative. It can surface grounded
    risks and deep questions, but it must not invent scholar-specific criticism
    when the supplied taste/protocol has no evidence for it.
    """
    title = idea_title or '未命名'
    description = idea_description or ''
    combined_taste = f'{taste_md}\n\n{critique_protocol_md}'
    sparse_input = _is_sparse(description)

    dimensions = {}
    core_flaws = []
    grounding = []

    for dim_key, meta in DIMENSIONS.items():
        section = _dimension_context(combined_taste, dim_key)
        assessment = _assess_dimension(dim_key, section, description, sparse_input)
        dimensions[dim_key] = assessment
        grounding.extend(assessment.get('grounding', []))
        if assessment['hard_flaw']:
            core_flaws.append({
                'dimension': dim_key,
                'issue': assessment['comment'],
                'confidence': assessment['confidence'],
                'grounding': assessment['grounding'],
            })

    overall_score = sum(dimensions[k]['score'] * DIMENSIONS[k]['weight'] for k in DIMENSIONS)
    deep_questions = _generate_deep_questions(combined_taste, dimensions, input_type)
    uncertainty = _generate_uncertainty(taste_md, description, sparse_input, core_flaws)

    grounded_flaws = [f for f in core_flaws if f.get('grounding') and f.get('confidence') != 'low']
    anti_overcritique = {
        'status': 'pass' if not grounded_flaws else 'grounded_flaws_present',
        'message': (
            '我没有看到基于该学者品味的硬伤；以下主要是需要澄清的深层问题。'
            if not grounded_flaws else
            '核心批判均带有学者品位依据；避免额外硬凑未被证据支持的问题。'
        ),
    }

    if sparse_input:
        verdict = '信息不足，不能给出确定 verdict；需要先补足问题、机制和证据路径。'
        action = 'ask_for_context'
        must_change = []
    elif grounded_flaws:
        verdict = f'当前版本有基于该学者品位的核心疑点：{grounded_flaws[0]["issue"]}'
        action = 'major_revision'
        must_change = [_must_change_from_flaw(f) for f in grounded_flaws[:3]]
    elif overall_score >= 7.0:
        verdict = '没有看到基于该学者品位的硬伤，但仍需要回答关键机制和证据问题。'
        action = 'refine'
        must_change = []
    else:
        verdict = '目前更像未定型方向；应先澄清核心问题和证据路径，再判断是否值得推进。'
        action = 'clarify'
        must_change = []

    preserve = _extract_preserve_points(description, dimensions, grounded_flaws)
    weaknesses = [f['issue'] for f in core_flaws] or anti_overcritique['message']
    suggestions = must_change or deep_questions[:3]

    return {
        'scholar': 'scholar',
        'idea': {'title': title, 'description': description},
        'input_type': input_type,
        'overall_score': round(overall_score, 1),
        'verdict': verdict,
        'action': action,
        'dimensions': dimensions,
        'strengths': preserve,
        'weaknesses': weaknesses if isinstance(weaknesses, list) else [weaknesses],
        'suggestions': suggestions,
        'core_flaws': core_flaws,
        'deep_questions': deep_questions,
        'must_change': must_change,
        'preserve': preserve,
        'grounding': grounding,
        'anti_overcritique_check': anti_overcritique,
        'uncertainty': uncertainty,
        'critique_protocol': {
            'output_order': [
                'Verdict',
                '核心硬伤/关键疑点',
                '深层追问',
                '必须改',
                '可保留部分',
                '下一步',
                '不确定性',
            ],
            'required_review_order': list(DIMENSIONS.keys()),
        },
        'scholar_context_prompt': f'{taste_md}\n\n{voice_md}\n\n{critique_protocol_md}',
    }


def format_evaluation_report(result: dict) -> str:
    """Render the protocol evaluator output as a readable report."""
    idea = result.get('idea', {})
    lines = [
        f"Idea: {idea.get('title', '未命名')}",
        '',
        f"Verdict: {result.get('verdict', '')}",
        f"Score: {result.get('overall_score', 0)}/10",
        '',
        '核心硬伤/关键疑点:',
    ]

    flaws = result.get('core_flaws') or []
    if flaws:
        for flaw in flaws:
            lines.append(f"- [{flaw.get('dimension')}] {flaw.get('issue')} (confidence={flaw.get('confidence')})")
            grounding = flaw.get('grounding') or []
            if grounding:
                lines.append(f"  依据: {_format_grounding(grounding)}")
    else:
        lines.append(f"- {result.get('anti_overcritique_check', {}).get('message', '未发现有依据的硬伤')}")

    lines.extend(['', '深层追问:'])
    for question in result.get('deep_questions', [])[:8]:
        lines.append(f"- {question}")

    lines.extend(['', '必须改:'])
    must_change = result.get('must_change') or []
    if must_change:
        for item in must_change:
            lines.append(f"- {item}")
    else:
        lines.append('- 暂无有足够学者品位依据的强制修改项。')

    lines.extend(['', '可保留部分:'])
    for item in result.get('preserve', []) or ['暂未看到可明确保留的具体部分。']:
        lines.append(f"- {item}")

    lines.extend(['', '不确定性:'])
    for item in result.get('uncertainty', []) or ['无额外不确定性。']:
        lines.append(f"- {item}")

    return '\n'.join(lines)


def _is_sparse(text: str) -> bool:
    meaningful = re.sub(r'\s+', '', text or '')
    return len(meaningful) < 80


def _dimension_context(text: str, dimension: str) -> str:
    aliases = {
        'problem': ['problem', '问题', '选题', '问题设定'],
        'insight': ['insight', '洞察', '核心观点', '机制'],
        'evidence': ['evidence', '证据', '实验', '验证'],
        'expression': ['expression', '表达', '写作', '定位', '叙事'],
    }[dimension]
    lines = []
    for line in text.splitlines():
        lower = line.lower()
        if any(alias.lower() in lower for alias in aliases):
            lines.append(line.strip())
    return '\n'.join(lines) or text[:2000]


def _assess_dimension(dim_key: str, section: str, description: str, sparse_input: bool) -> dict:
    positive = _extract_signals(section, positive=True)
    negative = _extract_signals(section, positive=False)
    idea_text = description.lower()

    grounding = []
    score = 5.0
    confidence = 'medium'
    hard_flaw = False
    comment = f'{DIMENSIONS[dim_key]["label"]}仍需进一步澄清。'

    for signal in negative:
        matches = _signal_matches(signal, idea_text)
        if matches:
            score = 3.0
            confidence = 'high'
            hard_flaw = True
            comment = f'与该学者负偏好冲突：{signal[:120]}'
            grounding.append({'dimension': dim_key, 'type': 'negative_preference', 'evidence': signal, 'matched_terms': matches})
            break

    if not hard_flaw:
        for signal in positive:
            matches = _signal_matches(signal, idea_text)
            if matches:
                score = 7.0
                confidence = 'medium'
                comment = f'与该学者正向偏好部分贴合：{signal[:120]}'
                grounding.append({'dimension': dim_key, 'type': 'taste_preference', 'evidence': signal, 'matched_terms': matches})
                break

    if sparse_input:
        score = min(score, 5.0)
        confidence = 'low'
        hard_flaw = False
        comment = f'{DIMENSIONS[dim_key]["label"]}信息不足，不能形成确定判断。'

    return {
        'score': score,
        'comment': comment,
        'confidence': confidence,
        'grounding': grounding,
        'hard_flaw': hard_flaw,
    }


def _extract_signals(text: str, positive: bool) -> list[str]:
    positive_markers = ['偏好', '喜欢', '重视', '强调', 'prefer', 'value', 'favor']
    negative_markers = ['回避', '反对', '避免', '不喜欢', '不偏好', 'avoid', 'dislike', 'negative', 'reject']
    markers = positive_markers if positive else negative_markers
    exclude = negative_markers if positive else []
    signals = []
    for line in text.splitlines():
        stripped = line.strip(' -:\t')
        lower = stripped.lower()
        if any(m in lower for m in markers) and not any(m in lower for m in exclude):
            signals.append(stripped)
    return signals[:12]


def _signal_matches(signal: str, idea_text: str) -> list[str]:
    terms = _meaningful_terms(signal)
    return [term for term in terms if term.lower() in idea_text][:8]


def _meaningful_terms(text: str) -> list[str]:
    stop = {
        '偏好', '喜欢', '重视', '强调', '回避', '反对', '避免', '问题', '证据', '表达',
        '学者', '研究', '工作', 'idea', 'the', 'and', 'with', 'that', 'this',
        'preference', 'evidence', 'problem', 'insight', 'should', 'must',
    }
    raw_terms = re.findall(r'[A-Za-z][A-Za-z0-9_-]{3,}|[\u4e00-\u9fff]{2,}', text)
    terms = []
    for term in raw_terms:
        if term.lower() not in stop and term not in terms:
            terms.append(term)
    return terms[:20]


def _generate_deep_questions(text: str, dimensions: dict, input_type: str) -> list[str]:
    questions = []
    for line in text.splitlines():
        stripped = line.strip(' -0123456789.、\t')
        if ('?' in stripped or '？' in stripped) and len(stripped) > 8:
            questions.append(stripped)
        if len(questions) >= 8:
            break

    defaults = [
        '这个 idea 的问题设定为什么是该学者会承认的真问题，而不是已有方向的换壳？',
        '核心 insight 改变了对机制的理解，还是只是在方法层面拼装组件？',
        '因果链条中最脆弱的假设是什么，失败时会暴露哪一段逻辑不成立？',
        '按该学者信任的证据类型，最小但有杀伤力的验证实验是什么？',
        '如果结果成立，它会推翻或重排哪一个已有判断？',
        '这个工作最后被记住的是问题、机制、证据，还是只是一个技术设置？',
        f'作为 {input_type}，当前最需要补充的边界条件是什么？',
        '哪些部分只是通用 reviewer 会问的问题，哪些才是该学者品位真正关心的问题？',
    ]
    for question in defaults:
        if question not in questions:
            questions.append(question)
        if len(questions) >= 8:
            break
    return questions[:8]


def _generate_uncertainty(taste_md: str, description: str, sparse_input: bool, core_flaws: list[dict]) -> list[str]:
    items = []
    if sparse_input:
        items.append('用户输入过短，缺少问题设定、机制逻辑或证据路径，不能给出确定 verdict。')
    if not core_flaws:
        items.append('没有找到足够学者品位依据来下定论的硬伤。')
    if not taste_md.strip() or len(taste_md) < 200:
        items.append('taste.md 本身较薄，学者品位依据可能不足。')
    return items


def _must_change_from_flaw(flaw: dict) -> str:
    return f'先修正 {flaw.get("dimension")} 维度的问题：{flaw.get("issue")}'


def _extract_preserve_points(description: str, dimensions: dict, grounded_flaws: list[dict]) -> list[str]:
    preserve = []
    for key, assessment in dimensions.items():
        if assessment['score'] >= 6.5 and assessment.get('grounding'):
            preserve.append(f'{DIMENSIONS[key]["label"]}中与学者品位贴合的部分可以保留，但需要更具体化。')
    if not preserve and description and not grounded_flaws:
        preserve.append('可以保留当前 idea 的探索意图，但不要在证据不足时提前包装成确定贡献。')
    return preserve[:3]


def _format_grounding(grounding: list[dict]) -> str:
    parts = []
    for item in grounding[:2]:
        parts.append(f"{item.get('dimension')}/{item.get('type')}: {item.get('evidence', '')[:80]}")
    return '; '.join(parts)
