#!/usr/bin/env python3
"""研究合并模块：合并多轨公开研究笔记，去重、审计、排序。"""

import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional


def merge_research_notes(
    raw_dir: str,
    output_dir: str,
    scholar_name: str = '',
) -> dict:
    raw = Path(raw_dir)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    all_notes = []
    if raw.exists():
        for f in sorted(raw.rglob('*.json')):
            try:
                data = json.loads(f.read_text(encoding='utf-8'))
                if isinstance(data, list):
                    all_notes.extend(data)
                elif isinstance(data, dict):
                    if 'sources' in data:
                        all_notes.extend(data['sources'])
                    else:
                        all_notes.append(data)
            except (json.JSONDecodeError, Exception):
                continue

    deduped = _deduplicate_notes(all_notes)
    audited = _audit_notes(deduped)
    by_track = _group_by_track(audited)

    merged = {
        'scholar_name': scholar_name,
        'total_raw': len(all_notes),
        'total_after_dedup': len(deduped),
        'total_after_audit': len(audited),
        'by_track': {track: len(notes) for track, notes in by_track.items()},
        'notes': audited,
        'merged_at': datetime.now().isoformat(),
    }

    (out / 'merged_research.json').write_text(
        json.dumps(merged, ensure_ascii=False, indent=2), encoding='utf-8'
    )

    for track, notes in by_track.items():
        track_file = out / f'{track}.json'
        track_file.write_text(
            json.dumps(notes, ensure_ascii=False, indent=2), encoding='utf-8'
        )

    return merged


def _deduplicate_notes(notes: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for note in notes:
        key = _note_key(note)
        if key not in seen:
            seen.add(key)
            unique.append(note)
    return unique


def _note_key(note: dict) -> str:
    title = note.get('title', '').lower().strip()
    url = note.get('url', '').lower().strip()
    note_type = note.get('type', '')
    return hashlib.md5(f"{note_type}:{title}:{url}".encode('utf-8')).hexdigest()


def _audit_notes(notes: list[dict]) -> list[dict]:
    audited = []
    for note in notes:
        rank = note.get('source_rank', 7)
        url = note.get('url', '')
        usable = note.get('usable_for_claims', True)

        if rank >= 7 and not note.get('local_path'):
            usable = False
            note['usable_for_claims'] = False
            note['audit_note'] = 'Secondary source: usable as lead only, not as core evidence'

        if url and not url.startswith(('http://', 'https://', 'doi:')):
            if url:
                note['audit_note'] = note.get('audit_note', '') + '; Suspicious URL format'

        if not url and not note.get('local_path') and rank >= 5:
            note['audit_note'] = note.get('audit_note', '') + '; No URL or local path, cannot verify'

        note['audited'] = True
        audited.append(note)

    return audited


def _group_by_track(notes: list[dict]) -> dict[str, list[dict]]:
    by_track = {}
    for note in notes:
        track = note.get('track', 'unknown')
        by_track.setdefault(track, []).append(note)
    return by_track
