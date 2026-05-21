#!/usr/bin/env python3
"""出版物解析模块：DOI、BibTeX、标题列表、JSON paper metadata 统一归一。"""

import json
import re
import hashlib
from pathlib import Path
from typing import Optional

from .paper_parser import normalize_paper, parse_bib_file, parse_paper_titles
from .paper_fetcher import fetch_s2_paper_by_title, enrich_papers


def normalize_work(raw: dict, target_author: str = '') -> dict:
    if not raw:
        return {}

    title = raw.get('title', '').strip()
    if not title:
        return {}

    authors = raw.get('authors', [])
    if isinstance(authors, str):
        authors = [a.strip() for a in re.split(r'\s+and\s+|,\s*', authors) if a.strip()]

    wid = raw.get('id') or f"work_{hashlib.md5(title.lower().encode('utf-8')).hexdigest()[:8]}"
    year = _extract_year(raw)
    venue = raw.get('venue', raw.get('journal', raw.get('booktitle', '')))
    if isinstance(venue, list):
        venue = venue[0] if venue else ''
    venue = str(venue).strip()

    abstract = raw.get('abstract', '').strip()
    summary = raw.get('summary', '').strip()
    citation_count = raw.get('citation_count', raw.get('citationCount', 0))
    if citation_count is None:
        citation_count = 0

    doi = raw.get('doi', '')
    url = raw.get('url', '')
    arxiv_id = raw.get('arxiv_id', '')
    if not url and arxiv_id:
        url = f'https://arxiv.org/abs/{arxiv_id}'
    if not url and doi:
        url = f'https://doi.org/{doi}'

    wtype = _infer_work_type(raw)
    author_position = _tag_author_position(authors, target_author)

    source_ids = raw.get('source_ids', [])
    if raw.get('source'):
        sid = f"src_{raw['source']}"
        if sid not in source_ids:
            source_ids.append(sid)

    return {
        'id': wid,
        'title': title,
        'year': year,
        'type': wtype,
        'authors': authors,
        'venue': venue,
        'publisher': raw.get('publisher', ''),
        'citation_count': citation_count,
        'doi': doi,
        'url': url,
        'abstract': abstract,
        'summary': summary or (abstract[:300] if abstract else ''),
        'author_position': author_position,
        'source_ids': source_ids,
        'metadata': {k: v for k, v in raw.items() if k not in (
            'id', 'title', 'year', 'type', 'authors', 'venue', 'publisher',
            'citation_count', 'doi', 'url', 'abstract', 'summary',
            'author_position', 'source_ids',
        )},
    }


def merge_works(existing: list[dict], new: list[dict]) -> list[dict]:
    title_map = {}
    for w in existing:
        key = w.get('title', '').lower().strip()
        if key:
            title_map[key] = w

    added = 0
    updated = 0
    for w in new:
        key = w.get('title', '').lower().strip()
        if not key:
            continue
        if key not in title_map:
            title_map[key] = w
            added += 1
        else:
            old = title_map[key]
            old_meta = sum(1 for k in ('abstract', 'year', 'authors', 'venue', 'citation_count', 'doi', 'url')
                          if old.get(k))
            new_meta = sum(1 for k in ('abstract', 'year', 'authors', 'venue', 'citation_count', 'doi', 'url')
                          if w.get(k))
            if new_meta > old_meta:
                title_map[key] = w
                updated += 1

    merged = list(title_map.values())
    merged.sort(key=lambda w: -(w.get('year') or 0))
    return merged


def tag_author_position(works: list[dict], target_author: str) -> list[dict]:
    if not target_author:
        return works

    for w in works:
        if not w.get('author_position') or w.get('author_position') == 'unknown':
            w['author_position'] = _tag_author_position(w.get('authors', []), target_author)
    return works


def resolve_from_bibtex(bib_path: str, target_author: str = '') -> list[dict]:
    raw_papers = parse_bib_file(bib_path)
    works = []
    for raw in raw_papers:
        normalized = normalize_paper(raw)
        work = normalize_work(normalized, target_author)
        if work:
            works.append(work)
    return works


def resolve_from_titles(title_path: str, target_author: str = '',
                        enrich: bool = True) -> list[dict]:
    raw_papers = parse_paper_titles(title_path)
    works = []
    for raw in raw_papers:
        work = normalize_work(raw, target_author)
        if work:
            works.append(work)

    if enrich:
        incomplete = [w for w in works if not w.get('abstract') or not w.get('year')]
        if incomplete:
            print(f"[补全] {len(incomplete)} works missing metadata, enriching via S2...")
            for w in incomplete:
                result = fetch_s2_paper_by_title(w['title'])
                if result:
                    if not w.get('abstract') and result.get('abstract'):
                        w['abstract'] = result['abstract']
                        w['summary'] = result['abstract'][:300]
                    if not w.get('year') and result.get('year'):
                        w['year'] = result['year']
                    if not w.get('venue') and result.get('venue'):
                        w['venue'] = result['venue']
                    if not w.get('citation_count') and result.get('citation_count'):
                        w['citation_count'] = result['citation_count']
                    if not w.get('doi') and result.get('doi'):
                        w['doi'] = result['doi']
                    if not w.get('authors') and result.get('authors'):
                        w['authors'] = result['authors']
                        w['author_position'] = _tag_author_position(result['authors'], target_author)

    return works


def _extract_year(raw: dict) -> Optional[int]:
    for field in ('year', 'date', 'published'):
        val = raw.get(field, '')
        if val:
            m = re.search(r'(\d{4})', str(val))
            if m:
                return int(m.group(1))
    return None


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


def _infer_work_type(raw: dict) -> str:
    wtype = raw.get('type', '').lower()
    if wtype in ('paper', 'book', 'dataset', 'software', 'lecture', 'essay'):
        return wtype

    pub_types = raw.get('publication_types', [])
    if 'Book' in pub_types:
        return 'book'

    title = (raw.get('title', '') or '').lower()
    if any(k in title for k in ('dataset', 'benchmark')):
        return 'dataset'
    if any(k in title for k in ('toolkit', 'framework', 'library', 'platform')):
        return 'software'

    return 'paper'
