#!/usr/bin/env python3
"""论文解析模块：从多种输入格式中提取结构化论文信息。"""

import json
import re
import sys
from pathlib import Path
from typing import Optional


def parse_bibtex(bibtex_str: str) -> list[dict]:
    """解析 BibTeX 格式，提取论文列表。"""
    papers = []
    entries = re.split(r'(?=@\w+\{)', bibtex_str)
    for entry in entries:
        entry = entry.strip()
        if not entry:
            continue
        paper = {}
        m_type = re.match(r'@(\w+)\{', entry)
        if m_type:
            paper['entry_type'] = m_type.group(1).lower()
        m_key = re.match(r'@\w+\{(\w+)', entry)
        if m_key:
            paper['cite_key'] = m_key.group(1)
        fields = re.findall(r'(\w+)\s*=\s*\{([^}]*)\}', entry)
        for key, value in fields:
            paper[key.lower()] = value.strip()
        if 'title' in paper:
            papers.append(paper)
    return papers


def parse_doi_list(doi_text: str) -> list[dict]:
    """解析 DOI 列表文本，每行一个 DOI。"""
    papers = []
    for line in doi_text.strip().split('\n'):
        doi = line.strip().lstrip('https://doi.org/').lstrip('http://dx.doi.org/')
        if doi and re.match(r'10\.\d{4,}', doi):
            papers.append({'doi': doi, 'source': 'doi_list'})
    return papers


def parse_paper_titles(title_text: str) -> list[dict]:
    """解析论文标题列表，每行一个标题。可选：年份用括号标注。"""
    papers = []
    for line in title_text.strip().split('\n'):
        line = line.strip()
        if not line:
            continue
        year_match = re.search(r'\((\d{4})\)', line)
        year = int(year_match.group(1)) if year_match else None
        title = re.sub(r'\s*\(\d{4}\)\s*', '', line).strip()
        title = re.sub(r'^\d+[\.\)]\s*', '', title).strip()
        if title:
            papers.append({'title': title, 'year': year, 'source': 'title_list'})
    return papers


def parse_bib_file(file_path: str) -> list[dict]:
    """从 .bib 文件解析论文。"""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")
    return parse_bibtex(path.read_text(encoding='utf-8'))


def parse_json_papers(file_path: str) -> list[dict]:
    """从 JSON 文件解析论文列表。"""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")
    data = json.loads(path.read_text(encoding='utf-8'))
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and 'papers' in data:
        return data['papers']
    return [data]


def auto_parse(input_path: str) -> list[dict]:
    """自动识别输入格式并解析。"""
    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {input_path}")
    suffix = path.suffix.lower()
    if suffix == '.bib':
        return parse_bib_file(input_path)
    if suffix == '.json':
        return parse_json_papers(input_path)
    if suffix in ('.txt', '.md'):
        content = path.read_text(encoding='utf-8')
        if '@' in content and '=' in content:
            return parse_bibtex(content)
        if re.search(r'10\.\d{4,}/', content):
            return parse_doi_list(content)
        return parse_paper_titles(content)
    return parse_paper_titles(path.read_text(encoding='utf-8'))


def normalize_paper(paper: dict) -> dict:
    """标准化论文字段。"""
    normalized = {
        'title': paper.get('title', '').strip('{}').strip(),
        'year': _extract_year(paper),
        'venue': paper.get('journal', paper.get('booktitle', paper.get('venue', ''))).strip('{}').strip(),
        'authors': _extract_authors(paper),
        'doi': paper.get('doi', ''),
        'abstract': paper.get('abstract', '').strip('{}').strip(),
        'keywords': _extract_keywords(paper),
        'url': paper.get('url', paper.get('link', '')),
    }
    return normalized


def _extract_year(paper: dict) -> Optional[int]:
    for field in ('year', 'date'):
        val = paper.get(field, '')
        m = re.search(r'(\d{4})', str(val))
        if m:
            return int(m.group(1))
    return None


def _extract_authors(paper: dict) -> list[str]:
    author_str = paper.get('author', paper.get('authors', ''))
    if not author_str:
        return []
    authors = re.split(r'\s+and\s+', author_str)
    return [a.strip().strip('{}') for a in authors if a.strip()]


def _extract_keywords(paper: dict) -> list[str]:
    kw = paper.get('keywords', paper.get('keyword', ''))
    if not kw:
        return []
    return [k.strip() for k in re.split(r'[,;]', kw) if k.strip()]


def process_papers(input_path: str, output_path: Optional[str] = None) -> list[dict]:
    """解析并标准化论文列表，输出 JSON。"""
    raw_papers = auto_parse(input_path)
    normalized = [normalize_paper(p) for p in raw_papers]
    if output_path:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(normalized, ensure_ascii=False, indent=2), encoding='utf-8')
    return normalized


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python paper_parser.py <input_file> [output_file]")
        sys.exit(1)
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    papers = process_papers(input_file, output_file)
    print(f"解析完成，共 {len(papers)} 篇论文")
    if not output_file:
        print(json.dumps(papers, ensure_ascii=False, indent=2))
