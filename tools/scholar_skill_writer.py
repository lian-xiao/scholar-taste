#!/usr/bin/env python3
"""学者 Skill 写入模块：生成和更新 scholars/{slug}/ 目录下的所有产物。"""

import json
import shutil
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional


SKILL_MD_TEMPLATE = """---
name: scholar-{slug}
description: {display_name} 的学术品位与表达方式 skill。用于以该学者的判断标准点评研究 idea、proposal、论文方案、实验设计和学术表达。
user-invocable: true
---

# {display_name}

{identity}

---

## PART A：Academic Taste

{taste}

---

## PART B：Voice

{voice}

---

## PART C：Critique Protocol

{critique_protocol}

---

## Operating Rules

1. 先用 PART A 判断学术价值，不要先模仿语气。
2. 进入 PART C 的深审门槛：先找核心硬伤/关键疑点，再决定是否值得肯定。
3. 每条批判必须追溯到 PART A 的品味、负偏好或证据偏好；依据不足时只能追问，不能下定论。
4. 不要先夸再轻描淡写建议；可保留部分必须放在核心问题之后，并且要具体。
5. 最后用 PART B 调整表达方式。
6. 不确定该学者具体看法时必须说明不确定。
7. 不得编造该学者论文、著作、语录或私人信息。
8. 引用证据时优先引用 `evidence_ledger.json` 中已有锚点。
9. 不要输出通用 AI 建议，必须体现该学者的区分性品位。
10. 不能为了显得严厉而强行找问题；没有品味证据支撑的批判只能标为通用风险或待确认问题。
"""

MANIFEST_TEMPLATE = {
    "schema_version": "1.0",
    "artifacts": {
        "combined_skill": "SKILL.md",
        "taste": "taste.md",
        "voice": "voice.md",
        "critique_protocol": "critique_protocol.md",
        "sources": "sources.jsonl",
        "evidence_ledger": "evidence_ledger.json",
    },
    "quality": {
        "source_grounding": "pending",
        "voice_grounding": "pending",
        "taste_specificity": "pending",
        "copyright_safety": "pending",
    },
}


def create_scholar_skill(
    base_dir: str,
    slug: str,
    meta: dict,
    artifacts: dict,
) -> str:
    skill_dir = Path(base_dir) / slug
    skill_dir.mkdir(parents=True, exist_ok=True)

    for subdir in ('materials', 'research', 'research/raw', 'research/merged', 'research/reviews', 'versions'):
        (skill_dir / subdir).mkdir(parents=True, exist_ok=True)

    display_name = meta.get('display_name', meta.get('name', slug))
    identity = meta.get('identity', f'{display_name}是一位学者。')

    taste = artifacts.get('taste', '')
    voice = artifacts.get('voice', '')
    critique_protocol = artifacts.get('critique_protocol', '')

    skill_content = SKILL_MD_TEMPLATE.format(
        slug=slug,
        display_name=display_name,
        identity=identity,
        taste=taste,
        voice=voice,
        critique_protocol=critique_protocol,
    )
    (skill_dir / 'SKILL.md').write_text(skill_content, encoding='utf-8')

    if taste:
        (skill_dir / 'taste.md').write_text(taste, encoding='utf-8')
    if voice:
        (skill_dir / 'voice.md').write_text(voice, encoding='utf-8')
    if critique_protocol:
        (skill_dir / 'critique_protocol.md').write_text(critique_protocol, encoding='utf-8')

    sources = artifacts.get('sources', [])
    _write_sources_jsonl(sources, skill_dir / 'sources.jsonl')

    ledger = artifacts.get('evidence_ledger', {})
    if ledger:
        (skill_dir / 'evidence_ledger.json').write_text(
            json.dumps(ledger, ensure_ascii=False, indent=2), encoding='utf-8'
        )

    meta_data = _build_meta(meta, slug, artifacts)
    (skill_dir / 'meta.json').write_text(
        json.dumps(meta_data, ensure_ascii=False, indent=2), encoding='utf-8'
    )

    manifest = _build_manifest(artifacts)
    (skill_dir / 'manifest.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8'
    )

    change_log = "# Change Log\n\n## v1 — " + datetime.now().strftime('%Y-%m-%d') + "\n\nInitial creation.\n"
    (skill_dir / 'change_log.md').write_text(change_log, encoding='utf-8')

    return str(skill_dir)


def update_scholar_skill(
    skill_dir: str,
    patches: dict,
    correction: Optional[dict] = None,
) -> dict:
    p = Path(skill_dir)
    if not p.exists():
        return {'status': 'failed', 'message': f'{skill_dir} does not exist'}

    meta_path = p / 'meta.json'
    if not meta_path.exists():
        return {'status': 'failed', 'message': 'meta.json not found'}

    old_meta = json.loads(meta_path.read_text(encoding='utf-8'))
    old_version = old_meta.get('version', 'v1')

    version_dir = p / 'versions' / f'{old_version}'
    version_dir.mkdir(parents=True, exist_ok=True)
    for f in p.iterdir():
        if f.is_file() and f.name != 'versions':
            shutil.copy2(f, version_dir / f.name)

    new_version_num = _increment_version(old_version)
    changed_files = []

    if patches.get('taste'):
        (p / 'taste.md').write_text(patches['taste'], encoding='utf-8')
        changed_files.append('taste.md')

    if patches.get('voice'):
        (p / 'voice.md').write_text(patches['voice'], encoding='utf-8')
        changed_files.append('voice.md')

    if patches.get('critique_protocol'):
        (p / 'critique_protocol.md').write_text(patches['critique_protocol'], encoding='utf-8')
        changed_files.append('critique_protocol.md')

    if patches.get('evidence_ledger'):
        (p / 'evidence_ledger.json').write_text(
            json.dumps(patches['evidence_ledger'], ensure_ascii=False, indent=2), encoding='utf-8'
        )
        changed_files.append('evidence_ledger.json')

    if patches.get('sources'):
        existing_sources = _read_sources_jsonl(p / 'sources.jsonl')
        existing_ids = {s.get('source_id') for s in existing_sources}
        new_sources = [s for s in patches['sources'] if s.get('source_id') not in existing_ids]
        all_sources = existing_sources + new_sources
        _write_sources_jsonl(all_sources, p / 'sources.jsonl')
        changed_files.append('sources.jsonl')

    update_type = _determine_update_type(patches, correction)

    display_name = old_meta.get('display_name', old_meta.get('name', ''))
    identity = old_meta.get('identity', '')
    taste = (p / 'taste.md').read_text(encoding='utf-8') if (p / 'taste.md').exists() else ''
    voice = (p / 'voice.md').read_text(encoding='utf-8') if (p / 'voice.md').exists() else ''
    critique_protocol = (p / 'critique_protocol.md').read_text(encoding='utf-8') if (p / 'critique_protocol.md').exists() else ''

    skill_content = SKILL_MD_TEMPLATE.format(
        slug=old_meta.get('slug', ''),
        display_name=display_name,
        identity=identity,
        taste=taste,
        voice=voice,
        critique_protocol=critique_protocol,
    )
    (p / 'SKILL.md').write_text(skill_content, encoding='utf-8')
    changed_files.append('SKILL.md')

    new_meta = dict(old_meta)
    new_meta['version'] = new_version_num
    new_meta['updated_at'] = datetime.now().isoformat()
    if correction:
        new_meta['corrections_count'] = new_meta.get('corrections_count', 0) + 1
    meta_path.write_text(json.dumps(new_meta, ensure_ascii=False, indent=2), encoding='utf-8')

    change_summary = _build_change_summary(old_version, new_version_num, update_type, patches, correction)
    summary_dir = p / 'versions' / f'{old_version}_to_{new_version_num}'
    summary_dir.mkdir(parents=True, exist_ok=True)
    (summary_dir / 'change_summary.json').write_text(
        json.dumps(change_summary, ensure_ascii=False, indent=2), encoding='utf-8'
    )

    _append_change_log(p, old_version, new_version_num, update_type, change_summary)

    user_summary = _render_user_change_summary(change_summary)

    return {
        'status': 'updated' if changed_files else 'no_change',
        'old_version': old_version,
        'new_version': new_version_num,
        'update_type': update_type,
        'changed_files': changed_files,
        'change_summary_path': str(summary_dir / 'change_summary.json'),
        'user_visible_summary': user_summary,
    }


def list_scholar_skills(base_dir: str) -> list[dict]:
    base = Path(base_dir)
    if not base.exists():
        return []

    skills = []
    for d in sorted(base.iterdir()):
        if d.is_dir() and (d / 'meta.json').exists():
            try:
                meta = json.loads((d / 'meta.json').read_text(encoding='utf-8'))
                skills.append({
                    'slug': d.name,
                    'name': meta.get('display_name', meta.get('name', d.name)),
                    'version': meta.get('version', 'unknown'),
                    'field': meta.get('field', ''),
                    'institution': meta.get('institution', ''),
                    'updated_at': meta.get('updated_at', ''),
                })
            except (json.JSONDecodeError, Exception):
                skills.append({'slug': d.name, 'name': d.name, 'version': 'unknown'})
    return skills


def _build_meta(meta: dict, slug: str, artifacts: dict) -> dict:
    sources = artifacts.get('sources', [])
    ledger = artifacts.get('evidence_ledger', {})
    claims = ledger.get('claims', {}) if isinstance(ledger, dict) else {}

    source_counts = {}
    for s in sources:
        st = s.get('type', 'other')
        source_counts[st] = source_counts.get(st, 0) + 1

    thin_dimensions = []
    if not artifacts.get('voice') or len(artifacts.get('voice', '')) < 100:
        thin_dimensions.append('voice')
    if not artifacts.get('critique_protocol') or len(artifacts.get('critique_protocol', '')) < 100:
        thin_dimensions.append('critique_protocol')

    return {
        'name': meta.get('name', slug),
        'display_name': meta.get('display_name', meta.get('name', slug)),
        'slug': slug,
        'field': meta.get('field', ''),
        'institution': meta.get('institution', ''),
        'language': meta.get('language', 'zh-CN'),
        'research_mode': meta.get('research_mode', 'local_first'),
        'distill_depth': meta.get('distill_depth', 'standard'),
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat(),
        'version': 'v1',
        'material_sufficiency_score': meta.get('material_sufficiency_score', 0),
        'source_counts': source_counts,
        'thin_dimensions': thin_dimensions,
        'corrections_count': 0,
    }


def _build_manifest(artifacts: dict) -> dict:
    manifest = dict(MANIFEST_TEMPLATE)
    quality = manifest['quality']

    taste = artifacts.get('taste', '')
    voice = artifacts.get('voice', '')
    sources = artifacts.get('sources', [])
    ledger = artifacts.get('evidence_ledger', {})

    quality['source_grounding'] = 'pass' if sources else 'warn'
    quality['voice_grounding'] = 'pass' if len(voice) > 100 else ('warn' if voice else 'fail')
    quality['taste_specificity'] = 'pass' if len(taste) > 200 else 'warn'
    quality['copyright_safety'] = 'pass'

    return manifest


def _write_sources_jsonl(sources: list, path: Path):
    lines = []
    for s in sources:
        lines.append(json.dumps(s, ensure_ascii=False))
    path.write_text('\n'.join(lines) + '\n' if lines else '', encoding='utf-8')


def _read_sources_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    sources = []
    for line in path.read_text(encoding='utf-8').strip().split('\n'):
        if line.strip():
            try:
                sources.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return sources


def _increment_version(version: str) -> str:
    if version.startswith('v'):
        try:
            num = int(version[1:])
            return f'v{num + 1}'
        except ValueError:
            return 'v2'
    return 'v2'


def _determine_update_type(patches: dict, correction: Optional[dict]) -> str:
    if correction:
        target = correction.get('target', '')
        if target == 'voice':
            return 'voice_only'
        if target == 'taste':
            return 'refine'
        return 'refine'

    has_taste = bool(patches.get('taste'))
    has_voice = bool(patches.get('voice'))
    has_protocol = bool(patches.get('critique_protocol'))

    if has_taste:
        return 'refine'
    if has_voice and not has_taste:
        return 'voice_only'
    if has_protocol and not has_taste:
        return 'expand'
    return 'reinforce'


def _build_change_summary(old_ver: str, new_ver: str, update_type: str,
                          patches: dict, correction: Optional[dict]) -> dict:
    summary = {
        'old_version': old_ver,
        'new_version': new_ver,
        'update_type': update_type,
        'timestamp': datetime.now().isoformat(),
        'taste_changed': bool(patches.get('taste')),
        'voice_changed': bool(patches.get('voice')),
        'critique_protocol_changed': bool(patches.get('critique_protocol')),
        'evidence_changed': bool(patches.get('evidence_ledger')),
        'sources_added': len(patches.get('sources', [])),
    }

    if correction:
        summary['correction'] = {
            'target': correction.get('target', ''),
            'wrong': correction.get('wrong', ''),
            'correct': correction.get('correct', ''),
        }

    return summary


def _render_user_change_summary(summary: dict) -> str:
    lines = [
        f"已更新 scholar skill，从 {summary['old_version']} 到 {summary['new_version']}。",
        f"",
        f"本次更新性质：{summary['update_type']}",
        f"",
        f"改动了哪里：",
    ]

    if summary.get('taste_changed'):
        lines.append("1. Academic Taste：已修改")
    if summary.get('voice_changed'):
        lines.append("2. Voice：已修改")
    if summary.get('critique_protocol_changed'):
        lines.append("3. Critique Protocol：已修改")
    if summary.get('evidence_changed'):
        lines.append("4. Evidence：已更新")

    if summary.get('sources_added', 0) > 0:
        lines.append(f"\n新增 {summary['sources_added']} 条来源。")

    if summary.get('correction'):
        c = summary['correction']
        lines.append(f"\n纠偏目标：{c.get('target', 'unknown')}")
        if c.get('wrong'):
            lines.append(f"  原来不对的：{c['wrong']}")
        if c.get('correct'):
            lines.append(f"  应该是：{c['correct']}")

    return '\n'.join(lines)


def _append_change_log(skill_dir: Path, old_ver: str, new_ver: str,
                       update_type: str, summary: dict):
    log_path = skill_dir / 'change_log.md'
    existing = ''
    if log_path.exists():
        existing = log_path.read_text(encoding='utf-8')

    entry = f"\n## {old_ver} -> {new_ver} | {datetime.now().strftime('%Y-%m-%d')}\n\n"
    entry += f"Update type: {update_type}\n\n"

    if summary.get('taste_changed'):
        entry += "### Taste Changes\n- Updated\n\n"
    if summary.get('voice_changed'):
        entry += "### Voice Changes\n- Updated\n\n"
    if summary.get('critique_protocol_changed'):
        entry += "### Critique Protocol Changes\n- Updated\n\n"
    if summary.get('evidence_changed'):
        entry += "### Evidence Changes\n- Updated\n\n"
    if summary.get('correction'):
        c = summary['correction']
        entry += f"### Correction\n- Target: {c.get('target', '')}\n- Wrong: {c.get('wrong', '')}\n- Correct: {c.get('correct', '')}\n\n"

    log_path.write_text(existing + entry, encoding='utf-8')
