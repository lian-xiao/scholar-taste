#!/usr/bin/env python3
"""代表作选择模块：按多桶策略从学者作品中选择代表作。"""

import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional

from .paper_fetcher import enrich_papers


BUCKETS = {
    'high_impact',
    'recent_signal',
    'first_or_corresponding',
    'self_claimed',
    'turning_point',
    'book_or_system',
    'negative_or_boundary',
}

WORK_TYPES = {'paper', 'book', 'dataset', 'software', 'lecture', 'essay'}

RECENT_YEARS = 5
HIGH_IMPACT_MIN_CITATIONS = 50


def _work_id(title: str) -> str:
    return f"work_{hashlib.md5(title.lower().strip().encode('utf-8')).hexdigest()[:8]}"


def _tag_author_position(authors: list, target_author: str) -> str:
    if not authors or not target_author:
        return 'unknown'
    target_lower = target_author.lower()
    for i, a in enumerate(authors):
        if target_lower in a.lower():
            if i == 0:
                return 'first'
            if i == len(authors) - 1:
                return 'last'
            return 'middle'
    return 'unknown'


def _is_recent(year: Optional[int], current_year: int = None) -> bool:
    if year is None:
        return False
    cy = current_year or datetime.now().year
    return (cy - year) <= RECENT_YEARS


def _is_high_impact(citation_count: Optional[int]) -> bool:
    return citation_count is not None and citation_count >= HIGH_IMPACT_MIN_CITATIONS


def _is_book_or_system(work: dict) -> bool:
    wtype = work.get('type', '').lower()
    if wtype in ('book', 'dataset', 'software'):
        return True
    venue = (work.get('venue', '') or '').lower()
    title = (work.get('title', '') or '').lower()
    if any(k in title for k in ('system', 'platform', 'toolkit', 'framework', 'benchmark', 'dataset', 'library')):
        return True
    pub_types = work.get('publication_types', [])
    if 'Book' in pub_types:
        return True
    return False


def select_representative_works(
    works: list[dict],
    sources: list[dict] = None,
    target_author: str = '',
    depth: str = 'standard',
) -> dict:
    if not works:
        return {
            'selected_works': [],
            'coverage': {},
            'thin_buckets': list(BUCKETS),
            'total_available': 0,
        }

    max_per_bucket = {
        'quick': {'high_impact': 3, 'recent_signal': 3, 'first_or_corresponding': 2},
        'standard': {'high_impact': 8, 'recent_signal': 6, 'first_or_corresponding': 5,
                     'self_claimed': 3, 'book_or_system': 3, 'turning_point': 2},
        'deep': {b: 15 for b in BUCKETS},
    }.get(depth, {'high_impact': 8, 'recent_signal': 6, 'first_or_corresponding': 5})

    bucketed = {b: [] for b in BUCKETS}

    for w in works:
        title = w.get('title', '').strip()
        if not title:
            continue

        wid = w.get('id') or _work_id(title)
        authors = w.get('authors', [])
        year = w.get('year')
        citations = w.get('citation_count', 0)
        position = w.get('author_position') or _tag_author_position(authors, target_author)

        entry = {
            'id': wid,
            'title': title,
            'year': year,
            'type': _infer_work_type(w),
            'bucket': [],
            'authors': authors,
            'venue': w.get('venue', ''),
            'citation_count': citations or 0,
            'url': w.get('url', w.get('arxiv_id', '') and f"https://arxiv.org/abs/{w['arxiv_id']}"),
            'abstract_or_summary': w.get('abstract', '')[:500] if w.get('abstract') else '',
            'why_selected': '',
            'author_position': position,
            'source_ids': w.get('source_ids', []),
        }

        if _is_high_impact(citations):
            entry['bucket'].append('high_impact')
            entry['why_selected'] = f"高被引 ({citations} citations)"

        if _is_recent(year):
            entry['bucket'].append('recent_signal')
            if not entry['why_selected']:
                entry['why_selected'] = f"近{RECENT_YEARS}年发表 ({year})"

        if position in ('first', 'last'):
            entry['bucket'].append('first_or_corresponding')
            if not entry['why_selected']:
                entry['why_selected'] = f"{'一作' if position == 'first' else '通讯作者'}"

        if _is_book_or_system(w):
            entry['bucket'].append('book_or_system')
            if not entry['why_selected']:
                entry['why_selected'] = '著作/系统/数据集'

        for b in entry['bucket']:
            if len(bucketed[b]) < max_per_bucket.get(b, 10):
                bucketed[b].append(entry)

    selected_ids = set()
    selected_works = []
    for bucket_name in ('high_impact', 'first_or_corresponding', 'recent_signal',
                        'book_or_system', 'self_claimed', 'turning_point', 'negative_or_boundary'):
        for entry in bucketed[bucket_name]:
            if entry['id'] not in selected_ids:
                selected_ids.add(entry['id'])
                selected_works.append(entry)

    coverage = {}
    for b in BUCKETS:
        count = len(bucketed[b])
        if count > 0:
            coverage[b] = count

    thin_buckets = [b for b in BUCKETS if b not in coverage]

    return {
        'selected_works': selected_works,
        'coverage': coverage,
        'thin_buckets': thin_buckets,
        'total_available': len(works),
    }


def _infer_work_type(work: dict) -> str:
    wtype = work.get('type', '').lower()
    if wtype in WORK_TYPES:
        return wtype
    pub_types = work.get('publication_types', [])
    if 'Book' in pub_types:
        return 'book'
    venue = (work.get('venue', '') or '').lower()
    title = (work.get('title', '') or '').lower()
    if any(k in title for k in ('dataset', 'benchmark')):
        return 'dataset'
    if any(k in title for k in ('toolkit', 'framework', 'library', 'platform')):
        return 'software'
    return 'paper'


def format_works_for_analysis(selection_result: dict) -> str:
    lines = ["# Representative Works\n"]
    works = selection_result.get('selected_works', [])
    coverage = selection_result.get('coverage', {})
    thin = selection_result.get('thin_buckets', [])

    lines.append(f"Total selected: {len(works)} works\n")

    if coverage:
        lines.append("## Coverage by Bucket")
        for bucket, count in coverage.items():
            lines.append(f"- **{bucket}**: {count} works")
    if thin:
        lines.append(f"\n**Thin buckets** (no works): {', '.join(thin)}")

    lines.append("\n## Works Detail\n")

    by_bucket = {}
    for w in works:
        for b in w.get('bucket', ['unbucketed']):
            by_bucket.setdefault(b, []).append(w)

    for bucket_name in ('high_impact', 'first_or_corresponding', 'recent_signal',
                        'book_or_system', 'self_claimed', 'turning_point', 'negative_or_boundary'):
        bucket_works = by_bucket.get(bucket_name, [])
        if not bucket_works:
            continue
        lines.append(f"### {bucket_name.replace('_', ' ').title()}")
        for w in bucket_works:
            pos = w.get('author_position', 'unknown')
            lines.append(f"- **{w['title']}** ({w.get('year', '?')})")
            lines.append(f"  - Venue: {w.get('venue', 'N/A')} | Citations: {w.get('citation_count', 0)} | Position: {pos}")
            if w.get('abstract_or_summary'):
                lines.append(f"  - Abstract: {w['abstract_or_summary'][:200]}...")
            if w.get('why_selected'):
                lines.append(f"  - Why: {w['why_selected']}")
        lines.append("")

    return '\n'.join(lines)
