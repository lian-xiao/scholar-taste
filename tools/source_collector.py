#!/usr/bin/env json3
"""公开资料收集模块：汇总公开页面、访谈、博客、课程、主页链接。"""

import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional

SOURCE_RANKS = {
    'user_provided': 1,
    'scholar_own': 2,
    'academic_db': 3,
    'official_page': 4,
    'quality_review': 5,
    'general_media': 6,
    'secondary_source': 7,
}

SOURCE_TRACKS = {
    'works': '论文、著作、数据集、软件、重要项目',
    'first_person': '演讲、访谈、博客、课程、序言、公开信、讲座视频字幕',
    'expression_dna': '标题风格、摘要风格、常用概念、反复措辞、经典名言',
    'decision_records': '研究路线转折、公开争论、实验室文化、审稿/编委/项目选择',
    'external_views': '同行评价、学生回忆、书评、论文综述、领域定位',
    'timeline': '学术阶段、主题演化、品位变化',
}


def collect_public_sources(
    query: dict,
    mode: str = 'local_first',
    output_dir: str = None,
) -> dict:
    name = query.get('name', '')
    institution = query.get('institution', '')
    field = query.get('field', '')

    if not name:
        return {'status': 'error', 'message': 'Scholar name is required', 'sources': []}

    sources = []

    sources.extend(_collect_works_sources(name, institution, field))
    sources.extend(_collect_first_person_sources(name, institution))
    sources.extend(_collect_expression_dna_sources(name))
    sources.extend(_collect_timeline_sources(name, institution))

    if mode == 'deep':
        sources.extend(_collect_decision_records_sources(name, institution))
        sources.extend(_collect_external_views_sources(name, institution))

    for s in sources:
        s['source_id'] = _source_id(s)
        s['collected_at'] = datetime.now().isoformat()
        s['privacy'] = 'public'
        s['usable_for_claims'] = s.get('source_rank', 7) <= 5

    result = {
        'status': 'collected',
        'scholar_name': name,
        'mode': mode,
        'total_sources': len(sources),
        'by_track': {},
        'sources': sources,
    }

    track_counts = {}
    for s in sources:
        track = s.get('track', 'unknown')
        track_counts[track] = track_counts.get(track, 0) + 1
    result['by_track'] = track_counts

    if output_dir:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / 'public_sources.json').write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8'
        )

    return result


def save_source_note(source: dict, output_dir: str) -> str:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    sid = source.get('source_id', _source_id(source))
    path = out / f'{sid}.json'
    path.write_text(json.dumps(source, ensure_ascii=False, indent=2), encoding='utf-8')
    return str(path)


def _source_id(source: dict) -> str:
    raw = f"{source.get('type', '')}:{source.get('title', '')}:{source.get('url', '')}"
    return f"src_{hashlib.md5(raw.encode('utf-8')).hexdigest()[:8]}"


def _collect_works_sources(name: str, institution: str, field: str) -> list[dict]:
    sources = []
    sources.append({
        'type': 'academic_db',
        'track': 'works',
        'title': f'Semantic Scholar: {name}',
        'url': f'https://api.semanticscholar.org/graph/v1/author/search?query={name}',
        'source_rank': 3,
        'notes': 'Search for author publications via Semantic Scholar API',
        'local_path': '',
        'date': '',
    })
    sources.append({
        'type': 'academic_db',
        'track': 'works',
        'title': f'DBLP: {name}',
        'url': f'https://dblp.org/search?q={name}',
        'source_rank': 3,
        'notes': 'Search for author publications via DBLP',
        'local_path': '',
        'date': '',
    })
    sources.append({
        'type': 'academic_db',
        'track': 'works',
        'title': f'OpenAlex: {name}',
        'url': f'https://api.openalex.org/works?search={name}',
        'source_rank': 3,
        'notes': 'Search for author works via OpenAlex API',
        'local_path': '',
        'date': '',
    })
    return sources


def _collect_first_person_sources(name: str, institution: str) -> list[dict]:
    sources = []
    sources.append({
        'type': 'official_page',
        'track': 'first_person',
        'title': f'Google Scholar Profile: {name}',
        'url': f'https://scholar.google.com/scholar?q=author:{name}',
        'source_rank': 4,
        'notes': 'May contain talk announcements, course links',
        'local_path': '',
        'date': '',
    })
    if institution:
        sources.append({
            'type': 'official_page',
            'track': 'first_person',
            'title': f'{institution} Faculty Page: {name}',
            'url': '',
            'source_rank': 2,
            'notes': f'Check {institution} website for faculty page, course pages, lab page',
            'local_path': '',
            'date': '',
        })
    sources.append({
        'type': 'general_media',
        'track': 'first_person',
        'title': f'YouTube Talks: {name}',
        'url': f'https://www.youtube.com/results?search_query={name}+talk+lecture',
        'source_rank': 6,
        'notes': 'Search for recorded talks, keynotes, interviews',
        'local_path': '',
        'date': '',
    })
    return sources


def _collect_expression_dna_sources(name: str) -> list[dict]:
    return [{
        'type': 'derived',
        'track': 'expression_dna',
        'title': f'Expression DNA from publications: {name}',
        'url': '',
        'source_rank': 3,
        'notes': 'Derived from title/abstract patterns in collected works',
        'local_path': '',
        'date': '',
    }]


def _collect_timeline_sources(name: str, institution: str) -> list[dict]:
    return [{
        'type': 'derived',
        'track': 'timeline',
        'title': f'Academic timeline: {name}',
        'url': '',
        'source_rank': 3,
        'notes': 'Derived from publication year distribution and topic shifts',
        'local_path': '',
        'date': '',
    }]


def _collect_decision_records_sources(name: str, institution: str) -> list[dict]:
    sources = []
    sources.append({
        'type': 'general_media',
        'track': 'decision_records',
        'title': f'Public debates/controversies: {name}',
        'url': '',
        'source_rank': 6,
        'notes': 'Search for public statements, editorial decisions, program committee roles',
        'local_path': '',
        'date': '',
    })
    return sources


def _collect_external_views_sources(name: str, institution: str) -> list[dict]:
    sources = []
    sources.append({
        'type': 'quality_review',
        'track': 'external_views',
        'title': f'Peer reviews and citations: {name}',
        'url': '',
        'source_rank': 5,
        'notes': 'Look for review papers that position this scholar, student testimonials',
        'local_path': '',
        'date': '',
    })
    return sources
