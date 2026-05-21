#!/usr/bin/env python3
"""变更报告模块：对比更新前后的 scholar skill 产物，生成用户可理解的改动说明。"""

import json
from pathlib import Path
from datetime import datetime
from typing import Optional


def build_change_summary(
    old_dir: str,
    new_dir: str,
    update_type: str,
    new_evidence: list[dict] = None,
    correction: dict = None,
) -> dict:
    old = Path(old_dir)
    new = Path(new_dir)

    summary = {
        'update_type': update_type,
        'timestamp': datetime.now().isoformat(),
        'taste': _diff_file(old / 'taste.md', new / 'taste.md'),
        'voice': _diff_file(old / 'voice.md', new / 'voice.md'),
        'critique_protocol': _diff_file(old / 'critique_protocol.md', new / 'critique_protocol.md'),
        'evidence_ledger': _diff_ledger(old / 'evidence_ledger.json', new / 'evidence_ledger.json'),
        'new_evidence_count': len(new_evidence) if new_evidence else 0,
        'correction': correction,
        'unchanged_core': [],
        'still_uncertain': [],
    }

    old_taste = (old / 'taste.md').read_text(encoding='utf-8') if (old / 'taste.md').exists() else ''
    new_taste = (new / 'taste.md').read_text(encoding='utf-8') if (new / 'taste.md').exists() else ''

    if old_taste and new_taste:
        summary['unchanged_core'] = _find_unchanged_sections(old_taste, new_taste)

    old_ledger = _load_json(old / 'evidence_ledger.json')
    new_ledger = _load_json(new / 'evidence_ledger.json')
    if old_ledger and new_ledger:
        old_low = {cid for cid, c in old_ledger.get('claims', {}).items() if c.get('confidence') == 'low'}
        new_low = {cid for cid, c in new_ledger.get('claims', {}).items() if c.get('confidence') == 'low'}
        still_low = old_low & new_low
        if still_low:
            summary['still_uncertain'] = list(still_low)

    return summary


def render_user_change_report(summary: dict, language: str = 'zh-CN') -> str:
    if language == 'zh-CN':
        return _render_zh(summary)
    return _render_en(summary)


def _render_zh(summary: dict) -> str:
    lines = []

    type_labels = {
        'reinforce': '补强证据（核心品味未变）',
        'refine': '修正品味',
        'contradict': '推翻旧判断',
        'expand': '扩展评价协议',
        'voice_only': '仅调整表达方式',
        'no_change': '无实质变化',
    }

    lines.append(f"更新性质：{type_labels.get(summary['update_type'], summary['update_type'])}")
    lines.append("")

    taste_diff = summary.get('taste', {})
    if taste_diff.get('changed'):
        lines.append("### Academic Taste 变化")
        if taste_diff.get('added_lines'):
            lines.append("新增内容：")
            for line in taste_diff['added_lines'][:5]:
                lines.append(f"  + {line.strip()}")
        if taste_diff.get('removed_lines'):
            lines.append("删除/修改内容：")
            for line in taste_diff['removed_lines'][:5]:
                lines.append(f"  - {line.strip()}")
        lines.append("")

    voice_diff = summary.get('voice', {})
    if voice_diff.get('changed'):
        lines.append("### Voice 变化")
        if voice_diff.get('added_lines'):
            for line in voice_diff['added_lines'][:3]:
                lines.append(f"  + {line.strip()}")
        lines.append("")

    cp_diff = summary.get('critique_protocol', {})
    if cp_diff.get('changed'):
        lines.append("### Critique Protocol 变化")
        if cp_diff.get('added_lines'):
            for line in cp_diff['added_lines'][:3]:
                lines.append(f"  + {line.strip()}")
        lines.append("")

    evidence_diff = summary.get('evidence_ledger', {})
    if evidence_diff.get('new_claims') or evidence_diff.get('updated_claims'):
        lines.append("### Evidence 变化")
        if evidence_diff.get('new_claims'):
            lines.append(f"  新增 {len(evidence_diff['new_claims'])} 条 claim")
        if evidence_diff.get('updated_claims'):
            lines.append(f"  更新 {len(evidence_diff['updated_claims'])} 条 claim")
        if evidence_diff.get('weakened_claims'):
            lines.append(f"  削弱 {len(evidence_diff['weakened_claims'])} 条 claim")
        lines.append("")

    if summary.get('new_evidence_count', 0) > 0:
        lines.append(f"新增 {summary['new_evidence_count']} 条来源证据")
        lines.append("")

    if summary.get('unchanged_core'):
        lines.append("### 保留不变的底层品味")
        for item in summary['unchanged_core'][:5]:
            lines.append(f"  - {item}")
        lines.append("")

    if summary.get('still_uncertain'):
        lines.append("### 仍不确定")
        for cid in summary['still_uncertain'][:5]:
            lines.append(f"  - {cid}")
        lines.append("")

    if summary.get('correction'):
        c = summary['correction']
        lines.append("### 用户纠偏")
        lines.append(f"  目标：{c.get('target', 'unknown')}")
        if c.get('wrong'):
            lines.append(f"  原来不对的：{c['wrong']}")
        if c.get('correct'):
            lines.append(f"  应该是：{c['correct']}")
        lines.append("")

    return '\n'.join(lines)


def _render_en(summary: dict) -> str:
    lines = [f"Update type: {summary['update_type']}", ""]

    for key in ('taste', 'voice', 'critique_protocol'):
        diff = summary.get(key, {})
        if diff.get('changed'):
            label = key.replace('_', ' ').title()
            lines.append(f"### {label} Changed")
            if diff.get('added_lines'):
                for line in diff['added_lines'][:3]:
                    lines.append(f"  + {line.strip()}")
            lines.append("")

    return '\n'.join(lines)


def _diff_file(old_path: Path, new_path: Path) -> dict:
    old_text = old_path.read_text(encoding='utf-8') if old_path.exists() else ''
    new_text = new_path.read_text(encoding='utf-8') if new_path.exists() else ''

    if old_text == new_text:
        return {'changed': False, 'added_lines': [], 'removed_lines': []}

    old_lines = set(old_text.splitlines())
    new_lines = set(new_text.splitlines())

    added = [l for l in new_text.splitlines() if l.strip() and l not in old_lines]
    removed = [l for l in old_text.splitlines() if l.strip() and l not in new_lines]

    return {
        'changed': bool(added or removed),
        'added_lines': added[:20],
        'removed_lines': removed[:20],
    }


def _diff_ledger(old_path: Path, new_path: Path) -> dict:
    old_ledger = _load_json(old_path)
    new_ledger = _load_json(new_path)

    if not old_ledger and not new_ledger:
        return {'new_claims': [], 'updated_claims': [], 'weakened_claims': []}

    old_claims = old_ledger.get('claims', {}) if old_ledger else {}
    new_claims = new_ledger.get('claims', {}) if new_ledger else {}

    new_claim_ids = [cid for cid in new_claims if cid not in old_claims]
    updated_claim_ids = []
    weakened_claim_ids = []

    for cid in old_claims:
        if cid in new_claims:
            old_conf = old_claims[cid].get('confidence', 'medium')
            new_conf = new_claims[cid].get('confidence', 'medium')
            conf_order = {'high': 3, 'medium': 2, 'low': 1}
            if conf_order.get(new_conf, 2) < conf_order.get(old_conf, 2):
                weakened_claim_ids.append(cid)
            elif old_claims[cid] != new_claims[cid]:
                updated_claim_ids.append(cid)

    return {
        'new_claims': new_claim_ids,
        'updated_claims': updated_claim_ids,
        'weakened_claims': weakened_claim_ids,
    }


def _find_unchanged_sections(old_text: str, new_text: str) -> list[str]:
    old_sections = _split_sections(old_text)
    new_sections = _split_sections(new_text)

    unchanged = []
    for heading, content in old_sections.items():
        if heading in new_sections and new_sections[heading].strip() == content.strip():
            unchanged.append(heading)
    return unchanged


def _split_sections(text: str) -> dict[str, str]:
    sections = {}
    current_heading = '_preamble'
    current_lines = []

    for line in text.splitlines():
        if line.startswith('#'):
            if current_lines:
                sections[current_heading] = '\n'.join(current_lines)
            current_heading = line.strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        sections[current_heading] = '\n'.join(current_lines)

    return sections


def _load_json(path: Path) -> Optional[dict]:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            return None
    return None
