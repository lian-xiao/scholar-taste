#!/usr/bin/env python3
"""论文自动抓取模块：支持 arXiv 和 Semantic Scholar API。"""

import json
import re
import time
import urllib.request
import urllib.parse
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional


ARXIV_API = 'http://export.arxiv.org/api/query'
S2_API = 'https://api.semanticscholar.org/graph/v1'
USER_AGENT = 'Scholar-Taste/1.0 (Academic Research Tool)'
_MAX_RETRIES = 3
_RETRY_DELAY = 3


def _get_json(url: str, timeout: int = 30) -> dict:
    for attempt in range(_MAX_RETRIES):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode('utf-8'))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = _RETRY_DELAY * (attempt + 1) * 2
                print(f"  [API] 429 限流，等待 {wait}s 后重试 ({attempt+1}/{_MAX_RETRIES})...")
                time.sleep(wait)
                continue
            raise
        except Exception:
            if attempt < _MAX_RETRIES - 1:
                time.sleep(_RETRY_DELAY)
                continue
            raise
    return {}


def _get_xml(url: str, timeout: int = 30) -> ET.Element:
    for attempt in range(_MAX_RETRIES):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return ET.fromstring(resp.read())
        except Exception:
            if attempt < _MAX_RETRIES - 1:
                time.sleep(_RETRY_DELAY)
                continue
            raise
    return ET.Element('empty')


def _name_similarity(a: str, b: str) -> float:
    a_parts = set(a.lower().replace('-', ' ').split())
    b_parts = set(b.lower().replace('-', ' ').split())
    if not a_parts or not b_parts:
        return 0.0
    overlap = a_parts & b_parts
    return len(overlap) / max(len(a_parts), len(b_parts))


def fetch_arxiv(query: str, max_results: int = 50, sort_by: str = 'relevance') -> list[dict]:
    """从 arXiv 搜索论文。"""
    params = urllib.parse.urlencode({
        'search_query': query,
        'start': 0,
        'max_results': max_results,
        'sortBy': sort_by,
        'sortOrder': 'descending',
    })
    url = f'{ARXIV_API}?{params}'
    root = _get_xml(url)

    ns = {'atom': 'http://www.w3.org/2005/Atom', 'arxiv': 'http://arxiv.org/schemas/atom'}
    papers = []
    for entry in root.findall('atom:entry', ns):
        title = entry.find('atom:title', ns)
        summary = entry.find('atom:summary', ns)
        published = entry.find('atom:published', ns)
        authors = entry.findall('atom:author', ns)
        categories = entry.findall('atom:category', ns)

        arxiv_id = ''
        id_elem = entry.find('atom:id', ns)
        if id_elem is not None and id_elem.text:
            arxiv_id = id_elem.text.strip().split('/')[-1]

        pdf_link = ''
        for link in entry.findall('atom:link', ns):
            if link.get('title') == 'pdf':
                pdf_link = link.get('href', '')

        paper = {
            'title': title.text.strip().replace('\n', ' ') if title is not None and title.text else '',
            'abstract': summary.text.strip().replace('\n', ' ') if summary is not None and summary.text else '',
            'year': int(published.text[:4]) if published is not None and published.text else None,
            'published': published.text.strip() if published is not None and published.text else '',
            'authors': [a.find('atom:name', ns).text.strip() for a in authors if a.find('atom:name', ns) is not None],
            'arxiv_id': arxiv_id,
            'url': f'https://arxiv.org/abs/{arxiv_id}' if arxiv_id else '',
            'pdf_url': pdf_link,
            'categories': [c.get('term', '') for c in categories],
            'source': 'arxiv',
        }
        if paper['title']:
            papers.append(paper)

    return papers


def fetch_s2_by_author(author_name: str, limit: int = 100) -> list[dict]:
    """从 Semantic Scholar 按作者名搜索论文。带智能作者匹配。"""
    search_url = f'{S2_API}/author/search?query={urllib.parse.quote(author_name)}&limit=10&fields=name,paperCount,hIndex,affiliations'
    try:
        data = _get_json(search_url)
    except Exception as e:
        print(f"  [S2] 作者搜索失败: {e}")
        return []

    if not data.get('data'):
        print(f"  [S2] 未找到作者: {author_name}")
        return []

    candidates = data['data']
    best_author = None
    best_score = -1

    for candidate in candidates:
        name = candidate.get('name', '')
        paper_count = candidate.get('paperCount', 0)
        name_sim = _name_similarity(author_name, name)

        if name_sim < 0.3:
            continue

        score = name_sim * 100 + min(paper_count, 500)
        if name_sim >= 0.8:
            score += 200

        if score > best_score:
            best_score = score
            best_author = candidate

    if not best_author:
        best_author = candidates[0]

    author_id = best_author['authorId']
    actual_name = best_author.get('name', author_name)
    paper_count = best_author.get('paperCount', 0)
    print(f"  [S2] 找到作者: {actual_name} (ID: {author_id}, 论文数: {paper_count})")

    all_papers = []
    offset = 0
    batch_size = min(limit, 100)

    while offset < limit:
        papers_url = (
            f'{S2_API}/author/{author_id}/papers'
            f'?fields=title,year,abstract,venue,citationCount,externalIds,fieldsOfStudy,publicationTypes,authors'
            f'&limit={batch_size}&offset={offset}'
        )
        try:
            papers_data = _get_json(papers_url)
        except Exception as e:
            print(f"  [S2] 论文列表获取失败 (offset={offset}): {e}")
            break

        batch = papers_data.get('data', [])
        if not batch:
            break

        for p in batch:
            ext_ids = p.get('externalIds') or {}
            authors_list = [a.get('name', '') for a in (p.get('authors') or [])]
            paper = {
                'title': (p.get('title') or '').strip(),
                'abstract': (p.get('abstract') or '').strip(),
                'year': p.get('year'),
                'venue': (p.get('venue') or '').strip(),
                'authors': authors_list,
                'citation_count': p.get('citationCount', 0),
                'doi': ext_ids.get('DOI', ''),
                'arxiv_id': ext_ids.get('ArXiv', ''),
                'fields_of_study': p.get('fieldsOfStudy') or [],
                'publication_types': p.get('publicationTypes') or [],
                'source': 'semantic_scholar',
            }
            if paper['title']:
                all_papers.append(paper)

        offset += batch_size
        if len(batch) < batch_size:
            break
        time.sleep(0.5)

    print(f"  [S2] 获取到 {len(all_papers)} 篇论文")
    return all_papers


def fetch_s2_paper_by_title(title: str) -> Optional[dict]:
    """通过标题在 Semantic Scholar 搜索单篇论文的完整元数据。"""
    search_url = (
        f'{S2_API}/paper/search'
        f'?query={urllib.parse.quote(title)}'
        f'&fields=title,year,abstract,venue,citationCount,externalIds,fieldsOfStudy,authors,publicationTypes'
        f'&limit=5'
    )
    try:
        data = _get_json(search_url)
    except Exception:
        return None

    if not data.get('data'):
        return None

    title_lower = title.lower().strip()
    best = None
    best_sim = 0.0

    for p in data['data']:
        p_title = (p.get('title') or '').lower().strip()
        sim = _name_similarity(title_lower, p_title)
        if sim > best_sim:
            best_sim = sim
            best = p

    if best is None or best_sim < 0.4:
        return None

    ext_ids = best.get('externalIds') or {}
    authors_list = [a.get('name', '') for a in (best.get('authors') or [])]
    return {
        'title': (best.get('title') or '').strip(),
        'abstract': (best.get('abstract') or '').strip(),
        'year': best.get('year'),
        'venue': (best.get('venue') or '').strip(),
        'authors': authors_list,
        'citation_count': best.get('citationCount', 0),
        'doi': ext_ids.get('DOI', ''),
        'arxiv_id': ext_ids.get('ArXiv', ''),
        'fields_of_study': best.get('fieldsOfStudy') or [],
        'publication_types': best.get('publicationTypes') or [],
        'source': 'semantic_scholar_enriched',
    }


def fetch_s2_by_query(query: str, limit: int = 50) -> list[dict]:
    """从 Semantic Scholar 按关键词搜索论文。"""
    search_url = (
        f'{S2_API}/paper/search'
        f'?query={urllib.parse.quote(query)}'
        f'&fields=title,year,abstract,venue,citationCount,externalIds,fieldsOfStudy,authors'
        f'&limit={limit}'
    )
    try:
        data = _get_json(search_url)
    except Exception as e:
        print(f"  [S2] 关键词搜索失败: {e}")
        return []

    papers = []
    for p in data.get('data', []):
        ext_ids = p.get('externalIds') or {}
        authors_list = [a.get('name', '') for a in (p.get('authors') or [])]
        paper = {
            'title': (p.get('title') or '').strip(),
            'abstract': (p.get('abstract') or '').strip(),
            'year': p.get('year'),
            'venue': (p.get('venue') or '').strip(),
            'authors': authors_list,
            'citation_count': p.get('citationCount', 0),
            'doi': ext_ids.get('DOI', ''),
            'arxiv_id': ext_ids.get('ArXiv', ''),
            'fields_of_study': p.get('fieldsOfStudy') or [],
            'source': 'semantic_scholar',
        }
        if paper['title']:
            papers.append(paper)

    return papers


def enrich_papers(papers: list[dict], verbose: bool = True) -> list[dict]:
    """对缺少元数据的论文自动补全（通过 S2 按标题查询）。"""
    enriched = 0
    skipped = 0
    for i, p in enumerate(papers):
        has_abstract = bool(p.get('abstract'))
        has_year = bool(p.get('year'))
        has_authors = bool(p.get('authors'))

        if has_abstract and has_year and has_authors:
            skipped += 1
            continue

        title = p.get('title', '')
        if not title:
            continue

        if verbose and (i % 10 == 0):
            print(f"  [补全] 进度: {i+1}/{len(papers)} (已补全: {enriched})")

        result = fetch_s2_paper_by_title(title)
        if result:
            if not has_abstract and result.get('abstract'):
                p['abstract'] = result['abstract']
            if not has_year and result.get('year'):
                p['year'] = result['year']
            if not has_authors and result.get('authors'):
                p['authors'] = result['authors']
            if not p.get('venue') and result.get('venue'):
                p['venue'] = result['venue']
            if not p.get('citation_count') and result.get('citation_count'):
                p['citation_count'] = result['citation_count']
            if not p.get('doi') and result.get('doi'):
                p['doi'] = result['doi']
            if not p.get('arxiv_id') and result.get('arxiv_id'):
                p['arxiv_id'] = result['arxiv_id']
            if not p.get('fields_of_study') and result.get('fields_of_study'):
                p['fields_of_study'] = result['fields_of_study']
            enriched += 1

        time.sleep(1.0)

    if verbose:
        print(f"  [补全] 完成: {enriched} 篇已补全, {skipped} 篇已有完整元数据")
    return papers


def merge_papers(existing: list[dict], new_papers: list[dict]) -> list[dict]:
    """合并论文列表，保留已有元数据较丰富的版本。"""
    title_map = {}
    for p in existing:
        key = p.get('title', '').lower().strip()
        if key:
            title_map[key] = p

    added = 0
    updated = 0
    for p in new_papers:
        key = p.get('title', '').lower().strip()
        if not key:
            continue
        if key not in title_map:
            title_map[key] = p
            added += 1
        else:
            existing_p = title_map[key]
            new_meta_count = sum(1 for k in ('abstract', 'year', 'authors', 'venue', 'citation_count', 'doi')
                                 if p.get(k))
            old_meta_count = sum(1 for k in ('abstract', 'year', 'authors', 'venue', 'citation_count', 'doi')
                                 if existing_p.get(k))
            if new_meta_count > old_meta_count:
                title_map[key] = p
                updated += 1

    merged = list(title_map.values())
    merged.sort(key=lambda p: -(p.get('year') or 0))
    print(f"  [合并] 新增 {added} 篇, 更新 {updated} 篇, 总计 {len(merged)} 篇")
    return merged


def fetch_papers(author_name: str = '', keywords: str = '',
                  max_arxiv: int = 50, max_s2: int = 100,
                  use_arxiv: bool = True, use_s2: bool = True) -> list[dict]:
    """统一论文抓取入口。"""
    all_papers = []
    seen_titles = set()

    if use_s2 and author_name:
        print(f"[抓取] Semantic Scholar 作者搜索: {author_name}")
        s2_papers = fetch_s2_by_author(author_name, limit=max_s2)
        for p in s2_papers:
            key = p['title'].lower().strip()
            if key not in seen_titles:
                seen_titles.add(key)
                all_papers.append(p)
        time.sleep(1)

    if use_arxiv and (author_name or keywords):
        query_parts = []
        if author_name:
            query_parts.append(f'au:{author_name}')
        if keywords:
            query_parts.append(keywords)
        arxiv_query = ' AND '.join(query_parts) if query_parts else keywords
        print(f"[抓取] arXiv 搜索: {arxiv_query}")
        try:
            arxiv_papers = fetch_arxiv(arxiv_query, max_results=max_arxiv)
            for p in arxiv_papers:
                key = p['title'].lower().strip()
                if key not in seen_titles:
                    seen_titles.add(key)
                    all_papers.append(p)
        except Exception as e:
            print(f"  [arXiv] 搜索失败: {e}")

    if use_s2 and keywords and not author_name:
        print(f"[抓取] Semantic Scholar 关键词搜索: {keywords}")
        s2_papers = fetch_s2_by_query(keywords, limit=max_s2)
        for p in s2_papers:
            key = p['title'].lower().strip()
            if key not in seen_titles:
                seen_titles.add(key)
                all_papers.append(p)

    all_papers.sort(key=lambda p: -(p.get('year') or 0))
    print(f"[抓取] 共获取 {len(all_papers)} 篇不重复论文")
    return all_papers


def save_papers(papers: list[dict], output_path: str) -> str:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(papers, ensure_ascii=False, indent=2), encoding='utf-8')
    return str(out)


if __name__ == '__main__':
    import sys
    author = sys.argv[1] if len(sys.argv) > 1 else ''
    kw = sys.argv[2] if len(sys.argv) > 2 else ''
    out = sys.argv[3] if len(sys.argv) > 3 else 'papers.json'
    papers = fetch_papers(author_name=author, keywords=kw)
    save_papers(papers, out)
    print(f"保存到: {out}")
