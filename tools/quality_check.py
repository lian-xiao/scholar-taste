#!/usr/bin/env python3
"""质量检查模块：对生成的 scholar skill 做硬性验收。"""

import json
import re
from pathlib import Path
from typing import Optional


TEMPLATE_PHRASES = [
    '重视创新',
    '关注前沿',
    '注重严谨',
    '理论与实践结合',
    '追求创新和严谨',
    '重视创新和严谨',
    '理论与实践相结合',
    '关注前沿技术',
    '注重理论与实践',
    '重视基础研究',
    '追求卓越',
    '勇于创新',
    '治学严谨',
    '学术视野广阔',
    '研究功底深厚',
]

DIRECTION_AS_TASTE_PHRASES = [
    '他做',
    '他研究',
    '他从事',
    '他的方向是',
    '他的研究领域是',
    'he works on',
    'his research is',
    'his field is',
]

TOOL_AS_TASTE_PHRASES = [
    '他用',
    '他使用',
    '他采用',
    '他基于',
    'he uses',
    'he applies',
    'based on',
]


def check_skill(skill_dir: str) -> dict:
    p = Path(skill_dir)
    if not p.exists():
        return {'status': 'fail', 'checks': [{'name': 'directory_exists', 'status': 'fail', 'message': f'{skill_dir} does not exist'}], 'required_fixes': [f'{skill_dir} does not exist']}

    checks = []
    required_fixes = []

    checks.append(_check_skill_md(p))
    checks.append(_check_taste_md(p))
    checks.append(_check_voice_md(p))
    checks.append(_check_critique_protocol_md(p))
    checks.append(_check_manifest_json(p))
    checks.append(_check_meta_json(p))
    checks.append(_check_evidence_ledger(p))
    checks.append(_check_sources_jsonl(p))
    checks.append(_check_no_template_phrases(p))
    checks.append(_check_no_direction_as_taste(p))
    checks.append(_check_no_tool_as_taste(p))
    checks.append(_check_no_fabricated_urls(p))
    checks.append(_check_no_long_quotes(p))
    checks.append(_check_claim_grounding(p))
    checks.append(_check_insight_signal_analysis(p))
    checks.append(_check_deep_critique_protocol(p))

    for c in checks:
        if c['status'] == 'fail' and c.get('required', True):
            required_fixes.append(f"[{c['name']}] {c['message']}")

    overall = 'pass'
    if required_fixes:
        overall = 'fail'
    elif any(c['status'] == 'warn' for c in checks):
        overall = 'warn'

    return {
        'status': overall,
        'checks': checks,
        'required_fixes': required_fixes,
    }


def _check_skill_md(p: Path) -> dict:
    skill_file = p / 'SKILL.md'
    if not skill_file.exists():
        return {'name': 'skill_md_exists', 'status': 'fail', 'message': 'SKILL.md missing', 'required': True}

    content = skill_file.read_text(encoding='utf-8')
    if not content.strip():
        return {'name': 'skill_md_not_empty', 'status': 'fail', 'message': 'SKILL.md is empty', 'required': True}

    if content.startswith('---'):
        end = content.find('---', 3)
        if end == -1:
            return {'name': 'skill_md_frontmatter', 'status': 'fail', 'message': 'SKILL.md frontmatter not closed', 'required': True}
        frontmatter = content[3:end].strip()
        if 'name:' not in frontmatter:
            return {'name': 'skill_md_frontmatter_name', 'status': 'fail', 'message': 'SKILL.md frontmatter missing name field', 'required': True}
        if 'description:' not in frontmatter:
            return {'name': 'skill_md_frontmatter_desc', 'status': 'warn', 'message': 'SKILL.md frontmatter missing description field'}
    else:
        return {'name': 'skill_md_frontmatter', 'status': 'warn', 'message': 'SKILL.md missing YAML frontmatter'}

    has_part_a = 'PART A' in content or 'Academic Taste' in content
    has_part_b = 'PART B' in content or 'Voice' in content
    has_part_c = 'PART C' in content or 'Critique Protocol' in content
    if not (has_part_a and has_part_b and has_part_c):
        missing = []
        if not has_part_a:
            missing.append('PART A (Academic Taste)')
        if not has_part_b:
            missing.append('PART B (Voice)')
        if not has_part_c:
            missing.append('PART C (Critique Protocol)')
        return {'name': 'skill_md_structure', 'status': 'fail', 'message': f'SKILL.md missing sections: {", ".join(missing)}', 'required': True}

    return {'name': 'skill_md_structure', 'status': 'pass', 'message': 'SKILL.md structure valid'}


def _check_taste_md(p: Path) -> dict:
    taste_file = p / 'taste.md'
    if not taste_file.exists():
        return {'name': 'taste_md_exists', 'status': 'fail', 'message': 'taste.md missing', 'required': True}

    content = taste_file.read_text(encoding='utf-8')
    if len(content.strip()) < 100:
        return {'name': 'taste_md_content', 'status': 'fail', 'message': 'taste.md too short (<100 chars), likely empty', 'required': True}

    has_problem = '问题偏好' in content or 'problem_preference' in content.lower() or 'Problem Preference' in content
    has_insight = 'insight偏好' in content or 'insight_preference' in content.lower() or 'Insight Preference' in content
    has_evidence = '证据偏好' in content or 'evidence_preference' in content.lower() or 'Evidence Preference' in content
    has_negative = '负偏好' in content or 'negative' in content.lower() or 'Negative' in content
    has_eval = '评价问题' in content or 'evaluation' in content.lower() or 'Evaluation Questions' in content

    missing = []
    if not has_problem:
        missing.append('problem preference')
    if not has_insight:
        missing.append('insight preference')
    if not has_evidence:
        missing.append('evidence preference')
    if not has_negative:
        missing.append('negative preferences')
    if not has_eval:
        missing.append('evaluation questions')

    if len(missing) >= 3:
        return {'name': 'taste_md_dimensions', 'status': 'fail', 'message': f'taste.md missing key dimensions: {", ".join(missing)}', 'required': True}
    if missing:
        return {'name': 'taste_md_dimensions', 'status': 'warn', 'message': f'taste.md missing some dimensions: {", ".join(missing)}'}

    return {'name': 'taste_md_dimensions', 'status': 'pass', 'message': 'taste.md has required dimensions'}


def _check_voice_md(p: Path) -> dict:
    voice_file = p / 'voice.md'
    if not voice_file.exists():
        return {'name': 'voice_md_exists', 'status': 'fail', 'message': 'voice.md missing', 'required': True}

    content = voice_file.read_text(encoding='utf-8')
    if len(content.strip()) < 50:
        return {'name': 'voice_md_content', 'status': 'warn', 'message': 'voice.md very short, may be limited'}

    has_limitation = '禁止' in content or '不能' in content or '不要' in content or 'limit' in content.lower()
    if not has_limitation:
        return {'name': 'voice_md_boundaries', 'status': 'warn', 'message': 'voice.md missing boundary/limitation section'}

    return {'name': 'voice_md', 'status': 'pass', 'message': 'voice.md present with boundaries'}


def _check_critique_protocol_md(p: Path) -> dict:
    cp_file = p / 'critique_protocol.md'
    if not cp_file.exists():
        return {'name': 'critique_protocol_exists', 'status': 'fail', 'message': 'critique_protocol.md missing', 'required': True}

    content = cp_file.read_text(encoding='utf-8')
    if len(content.strip()) < 50:
        return {'name': 'critique_protocol_content', 'status': 'warn', 'message': 'critique_protocol.md very short'}

    has_verdict = 'verdict' in content.lower() or '结论' in content
    has_uncertainty = '不确定' in content or 'uncertainty' in content.lower()
    if not has_verdict:
        return {'name': 'critique_protocol_verdict', 'status': 'warn', 'message': 'critique_protocol.md missing verdict structure'}

    return {'name': 'critique_protocol', 'status': 'pass', 'message': 'critique_protocol.md present'}


def _check_deep_critique_protocol(p: Path) -> dict:
    files = []
    for fname in ('SKILL.md', 'critique_protocol.md'):
        f = p / fname
        if f.exists():
            files.append(f.read_text(encoding='utf-8'))
    if not files:
        return {'name': 'deep_critique_protocol', 'status': 'pass', 'message': 'No protocol files to check'}

    content = '\n'.join(files)
    praise_markers = ['保留部分', '可保留', '优势', '值得肯定', 'strength']
    critique_markers = ['核心硬伤', '关键疑点', '深层追问', '必须改', '不确定', 'core flaw', 'must_change']
    evidence_markers = ['依据', '品味', '负偏好', '证据偏好', 'grounding', 'negative preference']

    has_praise = any(m in content for m in praise_markers)
    has_critique = any(m in content for m in critique_markers)
    has_evidence_constraint = any(m in content for m in evidence_markers)
    has_anti_overcritique = (
        '强行找问题' in content
        or '不能为了显得严厉' in content
        or 'anti-overcritique' in content.lower()
        or '没有品味证据支撑' in content
    )

    if has_praise and not has_critique:
        return {
            'name': 'deep_critique_protocol',
            'status': 'fail',
            'message': 'Protocol has praise markers but no core critique/deep-question/uncertainty structure',
            'required': True,
        }
    missing = []
    if not has_critique:
        missing.append('deep critique structure')
    if not has_evidence_constraint:
        missing.append('evidence/taste grounding constraint')
    if not has_anti_overcritique:
        missing.append('anti-overcritique rule')
    if missing:
        return {
            'name': 'deep_critique_protocol',
            'status': 'warn',
            'message': 'Missing: ' + ', '.join(missing),
        }
    return {'name': 'deep_critique_protocol', 'status': 'pass', 'message': 'Deep critique protocol present'}


def _check_manifest_json(p: Path) -> dict:
    mf = p / 'manifest.json'
    if not mf.exists():
        return {'name': 'manifest_exists', 'status': 'warn', 'message': 'manifest.json missing (recommended)'}

    try:
        data = json.loads(mf.read_text(encoding='utf-8'))
    except json.JSONDecodeError:
        return {'name': 'manifest_valid', 'status': 'fail', 'message': 'manifest.json is not valid JSON', 'required': True}

    artifacts = data.get('artifacts', {})
    required_artifacts = ['taste', 'voice', 'critique_protocol']
    missing = [a for a in required_artifacts if a not in artifacts]
    if missing:
        return {'name': 'manifest_artifacts', 'status': 'warn', 'message': f'manifest.json missing artifact refs: {", ".join(missing)}'}

    return {'name': 'manifest', 'status': 'pass', 'message': 'manifest.json valid'}


def _check_meta_json(p: Path) -> dict:
    mf = p / 'meta.json'
    if not mf.exists():
        return {'name': 'meta_exists', 'status': 'fail', 'message': 'meta.json missing', 'required': True}

    try:
        data = json.loads(mf.read_text(encoding='utf-8'))
    except json.JSONDecodeError:
        return {'name': 'meta_valid', 'status': 'fail', 'message': 'meta.json is not valid JSON', 'required': True}

    required_fields = ['name', 'slug', 'version']
    missing = [f for f in required_fields if f not in data]
    if missing:
        return {'name': 'meta_fields', 'status': 'fail', 'message': f'meta.json missing required fields: {", ".join(missing)}', 'required': True}

    return {'name': 'meta', 'status': 'pass', 'message': 'meta.json valid'}


def _check_evidence_ledger(p: Path) -> dict:
    el = p / 'evidence_ledger.json'
    if not el.exists():
        return {'name': 'evidence_ledger_exists', 'status': 'warn', 'message': 'evidence_ledger.json missing (recommended for traceability)'}

    try:
        data = json.loads(el.read_text(encoding='utf-8'))
    except json.JSONDecodeError:
        return {'name': 'evidence_ledger_valid', 'status': 'fail', 'message': 'evidence_ledger.json is not valid JSON', 'required': True}

    claims = data.get('claims', {})
    referenced_claims = set()
    for fname in ('taste.md', 'voice.md', 'critique_protocol.md', 'SKILL.md'):
        f = p / fname
        if f.exists():
            referenced_claims.update(re.findall(r'claim_\w+', f.read_text(encoding='utf-8')))
    if not claims:
        if referenced_claims:
            return {
                'name': 'evidence_ledger_claims',
                'status': 'fail',
                'message': f'Generated files reference {len(referenced_claims)} claim IDs, but evidence_ledger.json has no claims',
                'required': True,
            }
        return {'name': 'evidence_ledger_claims', 'status': 'warn', 'message': 'evidence_ledger.json has no claims'}

    ungrounded = sum(1 for c in claims.values() if not c.get('support'))
    if ungrounded > len(claims) * 0.5:
        return {'name': 'evidence_ledger_grounding', 'status': 'warn', 'message': f'{ungrounded}/{len(claims)} claims have no supporting evidence'}

    return {'name': 'evidence_ledger', 'status': 'pass', 'message': f'evidence_ledger.json has {len(claims)} claims'}


def _check_sources_jsonl(p: Path) -> dict:
    sf = p / 'sources.jsonl'
    if not sf.exists():
        return {'name': 'sources_exists', 'status': 'warn', 'message': 'sources.jsonl missing (recommended for source tracking)'}

    content = sf.read_text(encoding='utf-8').strip()
    if not content:
        return {'name': 'sources_content', 'status': 'warn', 'message': 'sources.jsonl is empty'}

    lines = [l for l in content.split('\n') if l.strip()]
    bad_lines = 0
    for line in lines:
        try:
            json.loads(line)
        except json.JSONDecodeError:
            bad_lines += 1

    if bad_lines > 0:
        return {'name': 'sources_valid', 'status': 'warn', 'message': f'{bad_lines}/{len(lines)} lines in sources.jsonl are not valid JSON'}

    return {'name': 'sources', 'status': 'pass', 'message': f'sources.jsonl has {len(lines)} entries'}


def _check_no_template_phrases(p: Path) -> dict:
    files_to_check = ['taste.md', 'SKILL.md']
    found = []

    for fname in files_to_check:
        fpath = p / fname
        if not fpath.exists():
            continue
        content = fpath.read_text(encoding='utf-8')
        for phrase in TEMPLATE_PHRASES:
            if phrase in content:
                context_start = max(0, content.index(phrase) - 30)
                context_end = min(len(content), content.index(phrase) + len(phrase) + 30)
                context = content[context_start:context_end].replace('\n', ' ')
                found.append(f'"{phrase}" found in {fname}: ...{context}...')

    if found:
        return {'name': 'template_phrases', 'status': 'warn',
                'message': f'Found {len(found)} template-like phrases without specific evidence: {"; ".join(found[:3])}'}

    return {'name': 'template_phrases', 'status': 'pass', 'message': 'No obvious template phrases detected'}


def _check_no_fabricated_urls(p: Path) -> dict:
    sf = p / 'sources.jsonl'
    if not sf.exists():
        return {'name': 'fabricated_urls', 'status': 'pass', 'message': 'No sources.jsonl to check'}

    content = sf.read_text(encoding='utf-8').strip()
    empty_urls = 0
    suspicious_urls = 0

    for line in content.split('\n'):
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
            url = entry.get('url', '')
            if url == '' or url == 'http://' or url == 'https://':
                empty_urls += 1
            elif url and not url.startswith(('http://', 'https://', 'doi:')):
                suspicious_urls += 1
        except json.JSONDecodeError:
            continue

    issues = []
    if empty_urls > 0:
        issues.append(f'{empty_urls} entries with empty URLs')
    if suspicious_urls > 0:
        issues.append(f'{suspicious_urls} entries with suspicious URLs')

    if issues:
        return {'name': 'fabricated_urls', 'status': 'warn', 'message': '; '.join(issues)}

    return {'name': 'fabricated_urls', 'status': 'pass', 'message': 'No fabricated or empty URLs detected'}


def _check_no_long_quotes(p: Path) -> dict:
    files_to_check = ['taste.md', 'voice.md']
    found = []

    for fname in files_to_check:
        fpath = p / fname
        if not fpath.exists():
            continue
        content = fpath.read_text(encoding='utf-8')
        quote_blocks = re.findall(r'[""\u201c\u201d](.{100,})[""\u201c\u201d]', content)
        for q in quote_blocks:
            found.append(f'{fname}: long quote ({len(q)} chars)')

    if found:
        return {'name': 'long_quotes', 'status': 'warn', 'message': f'Found {len(found)} potentially long quotes that may violate copyright: {"; ".join(found[:3])}'}

    return {'name': 'long_quotes', 'status': 'pass', 'message': 'No excessively long quotes detected'}


def _check_no_direction_as_taste(p: Path) -> dict:
    taste_file = p / 'taste.md'
    if not taste_file.exists():
        return {'name': 'direction_as_taste', 'status': 'pass', 'message': 'No taste.md to check'}

    content = taste_file.read_text(encoding='utf-8')
    found = []

    for phrase in DIRECTION_AS_TASTE_PHRASES:
        idx = 0
        while True:
            idx = content.find(phrase, idx)
            if idx < 0:
                break
            line_start = content.rfind('\n', 0, idx) + 1
            line_end = content.find('\n', idx)
            line = content[line_start:line_end].strip()

            if any(kw in line for kw in ('偏好', '品位', 'taste', 'preference', '为什么')):
                pass
            else:
                found.append(f'{phrase} in taste.md without taste explanation: "{line[:80]}"')
            idx += len(phrase)

    if len(found) >= 3:
        return {'name': 'direction_as_taste', 'status': 'fail',
                'message': f'Direction-as-taste detected: {len(found)} instances. Taste should explain WHY, not just WHAT direction.',
                'required': True}
    if found:
        return {'name': 'direction_as_taste', 'status': 'warn',
                'message': f'Possible direction-as-taste: {found[0]}'}

    return {'name': 'direction_as_taste', 'status': 'pass', 'message': 'No direction-as-taste errors detected'}


def _check_no_tool_as_taste(p: Path) -> dict:
    taste_file = p / 'taste.md'
    if not taste_file.exists():
        return {'name': 'tool_as_taste', 'status': 'pass', 'message': 'No taste.md to check'}

    content = taste_file.read_text(encoding='utf-8')
    found = []

    for phrase in TOOL_AS_TASTE_PHRASES:
        idx = 0
        while True:
            idx = content.find(phrase, idx)
            if idx < 0:
                break
            line_start = content.rfind('\n', 0, idx) + 1
            line_end = content.find('\n', idx)
            line = content[line_start:line_end].strip()

            if any(kw in line for kw in ('为什么', '选择', 'why', 'chose', '偏好', '品位')):
                pass
            else:
                found.append(f'{phrase} in taste.md without taste explanation: "{line[:80]}"')
            idx += len(phrase)

    if len(found) >= 3:
        return {'name': 'tool_as_taste', 'status': 'fail',
                'message': f'Tool-as-taste detected: {len(found)} instances. Taste should explain WHY this tool/method, not just THAT it is used.',
                'required': True}
    if found:
        return {'name': 'tool_as_taste', 'status': 'warn',
                'message': f'Possible tool-as-taste: {found[0]}'}

    return {'name': 'tool_as_taste', 'status': 'pass', 'message': 'No tool-as-taste errors detected'}


def _check_claim_grounding(p: Path) -> dict:
    el = p / 'evidence_ledger.json'
    taste_file = p / 'taste.md'
    if not el.exists() or not taste_file.exists():
        return {'name': 'claim_grounding', 'status': 'pass', 'message': 'Missing files, skipping claim grounding check'}

    try:
        data = json.loads(el.read_text(encoding='utf-8'))
    except json.JSONDecodeError:
        return {'name': 'claim_grounding', 'status': 'warn', 'message': 'evidence_ledger.json is not valid JSON'}

    claims = data.get('claims', {})
    if not claims:
        return {'name': 'claim_grounding', 'status': 'warn', 'message': 'No claims in evidence_ledger.json'}

    taste_content = taste_file.read_text(encoding='utf-8')
    referenced_claims = set(re.findall(r'claim_\w+', taste_content))
    ledger_claims = set(claims.keys())

    unreferenced = ledger_claims - referenced_claims
    if len(unreferenced) > len(ledger_claims) * 0.5:
        return {'name': 'claim_grounding', 'status': 'warn',
                'message': f'{len(unreferenced)}/{len(ledger_claims)} claims in ledger not referenced in taste.md'}

    ungrounded = [cid for cid, c in claims.items() if not c.get('support')]
    if len(ungrounded) > len(ledger_claims) * 0.3:
        return {'name': 'claim_grounding', 'status': 'fail',
                'message': f'{len(ungrounded)}/{len(ledger_claims)} claims have no supporting evidence',
                'required': True}

    return {'name': 'claim_grounding', 'status': 'pass',
            'message': f'Claim grounding OK: {len(referenced_claims)}/{len(ledger_claims)} referenced, {len(ungrounded)} ungrounded'}


def _check_insight_signal_analysis(p: Path) -> dict:
    """Check that taste.md did not skip per-work insight aggregation."""
    taste_file = p / 'taste.md'
    if not taste_file.exists():
        return {'name': 'insight_signal_analysis', 'status': 'pass', 'message': 'No taste.md to check'}

    content = taste_file.read_text(encoding='utf-8')
    lower = content.lower()

    has_insight_section = 'insight preference' in lower or 'insight 偏好' in content or 'Insight 偏好' in content
    has_aggregation = (
        'Taste Signal Aggregation' in content
        or '信号聚合' in content
        or 'promoted' in lower
        or 'weak_signal' in lower
    )
    has_per_work = (
        'Insight label' in content
        or 'insight label' in lower
        or '逐作品' in content
        or '代表作拆解' in content
    )
    has_boundary = (
        'Boundary' in content
        or '边界' in content
        or 'expression preference' in lower and 'insight preference' in lower
    )
    has_secondary = (
        'secondary' in lower
        or 'dominant' in lower
        or '主导' in content
        or '次级' in content
        or 'secondary insight' in lower
    )

    missing = []
    if not has_insight_section:
        missing.append('Insight Preference section')
    if not has_per_work:
        missing.append('per-work insight labels')
    if not has_aggregation:
        missing.append('taste signal aggregation')
    if not has_boundary:
        missing.append('insight/expression boundary audit')
    if not has_secondary:
        missing.append('dominant vs secondary insight distinction')

    if len(missing) >= 3:
        return {
            'name': 'insight_signal_analysis',
            'status': 'fail',
            'message': 'Missing insight extraction mechanics: ' + ', '.join(missing),
            'required': True,
        }
    if missing:
        return {
            'name': 'insight_signal_analysis',
            'status': 'warn',
            'message': 'Missing insight extraction mechanics: ' + ', '.join(missing),
        }
    return {
        'name': 'insight_signal_analysis',
        'status': 'pass',
        'message': 'taste.md includes per-work insight aggregation and boundary audit',
    }
