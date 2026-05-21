#!/usr/bin/env python3
"""
素材导入器：支持从多种文件格式中提取学者的学术素材。

内置文件解析器支持：

支持格式:
  .pdf          学术论文 / 讲义 / 审稿意见
  .eml / .mbox  邮件记录
  .srt / .vtt   字幕 / 音频转写
  .bib          BibTeX 文献
  .md / .txt    笔记、组会记录、博客
  .json         飞书/微信导出、自定义 JSON
  .csv          结构化数据
  .docx         Word 文档 (optional, requires python-docx)
  目录           批量递归扫描
"""

from __future__ import annotations

import csv
import email
import email.policy
import hashlib
import json
import mailbox
import re
import sqlite3
import sys
from datetime import datetime
from email.header import decode_header
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional


SUPPORTED_EXTS = {
    '.pdf', '.eml', '.mbox', '.srt', '.vtt', '.bib',
    '.md', '.txt', '.log', '.yaml', '.yml',
    '.json', '.csv', '.docx',
}

TEXT_EXTS = {'.md', '.txt', '.log', '.yaml', '.yml'}


class _HTMLTextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self._result: list[str] = []
        self._skip = False

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self._skip = True

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self._skip = False
        if tag in ('p', 'br', 'div', 'tr', 'li'):
            self._result.append('\n')

    def handle_data(self, data):
        if not self._skip:
            self._result.append(data)

    def get_text(self) -> str:
        return re.sub(r'\n{3,}', '\n\n', ''.join(self._result)).strip()


def _extract_html_text(html: str) -> str:
    extractor = _HTMLTextExtractor()
    extractor.feed(html)
    return extractor.get_text()


def _decode_mime_str(s: str) -> str:
    if not s:
        return ''
    parts = decode_header(s)
    result = []
    for part, charset in parts:
        if isinstance(part, bytes):
            charset = charset or 'utf-8'
            try:
                result.append(part.decode(charset, errors='replace'))
            except Exception:
                result.append(part.decode('utf-8', errors='replace'))
        else:
            result.append(str(part))
    return ''.join(result)


# ─── PDF ──────────────────────────────────────────────────────────────────────

def _read_pdf(path: Path) -> str:
    try:
        import pdfplumber
        texts = []
        with pdfplumber.open(str(path)) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    texts.append(text)
        return '\n\n'.join(texts)
    except ImportError:
        pass

    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(str(path))
        texts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                texts.append(text)
        return '\n\n'.join(texts)
    except ImportError:
        pass

    return f'[PDF 文件需要 pdfplumber 或 PyPDF2: pip install pdfplumber]'


# ─── EML / MBOX ──────────────────────────────────────────────────────────────

def _extract_email_body(msg) -> str:
    body = ''
    if msg.is_multipart():
        for part in msg.walk():
            ct = part.get_content_type()
            disp = str(part.get('Content-Disposition', ''))
            if 'attachment' in disp:
                continue
            if ct == 'text/plain':
                payload = part.get_payload(decode=True)
                charset = part.get_content_charset() or 'utf-8'
                try:
                    body = payload.decode(charset, errors='replace')
                    break
                except Exception:
                    body = payload.decode('utf-8', errors='replace')
                    break
            elif ct == 'text/html' and not body:
                payload = part.get_payload(decode=True)
                charset = part.get_content_charset() or 'utf-8'
                try:
                    html = payload.decode(charset, errors='replace')
                except Exception:
                    html = payload.decode('utf-8', errors='replace')
                body = _extract_html_text(html)
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or 'utf-8'
            try:
                body = payload.decode(charset, errors='replace')
            except Exception:
                body = payload.decode('utf-8', errors='replace')

    body = re.sub(r'\n>.*', '', body)
    body = re.sub(r'\n-{3,}.*?原始邮件.*?\n', '\n', body, flags=re.DOTALL)
    body = re.sub(r'\n_{3,}\n.*', '', body, flags=re.DOTALL)
    return body.strip()


def _read_eml(path: Path) -> list[dict]:
    with open(path, 'rb') as f:
        msg = email.message_from_binary_file(f, policy=email.policy.default)
    from_field = _decode_mime_str(str(msg.get('From', '')))
    subject = _decode_mime_str(str(msg.get('Subject', '')))
    date = str(msg.get('Date', ''))
    body = _extract_email_body(msg)
    if not body:
        return []
    return [{
        'content': f'[邮件] {subject}\n发件人: {from_field}\n日期: {date}\n\n{body}',
        'source': str(path.name),
        'type_hint': 'email',
        'metadata': {'from': from_field, 'subject': subject, 'date': date},
    }]


def _read_mbox(path: Path) -> list[dict]:
    results = []
    mbox = mailbox.mbox(str(path))
    for msg in mbox:
        from_field = _decode_mime_str(str(msg.get('From', '')))
        subject = _decode_mime_str(str(msg.get('Subject', '')))
        date = str(msg.get('Date', ''))
        body = _extract_email_body(msg)
        if not body:
            continue
        results.append({
            'content': f'[邮件] {subject}\n发件人: {from_field}\n日期: {date}\n\n{body}',
            'source': str(path.name),
            'type_hint': 'email',
            'metadata': {'from': from_field, 'subject': subject, 'date': date},
        })
    return results


# ─── 字幕 SRT / VTT ──────────────────────────────────────────────────────────

_TIMESTAMP_RE = re.compile(
    r'^\s*(\d{2}:\d{2}:\d{2}[\.,]\d{3}|\d{2}:\d{2}[\.,]\d{3})\s+-->\s+'
)


def _read_subtitle(path: Path) -> list[dict]:
    content = path.read_text(encoding='utf-8', errors='ignore')

    content = re.sub(r'^WEBVTT.*?(?:\n\n|\r\n\r\n)', '', content, flags=re.DOTALL)
    content = re.sub(r'^NOTE.*?(?:\n\n|\r\n\r\n)', '', content, flags=re.DOTALL | re.MULTILINE)

    cleaned_lines: list[str] = []
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.isdigit() or _TIMESTAMP_RE.match(line):
            continue
        line = re.sub(r'<[^>]+>', '', line)
        line = re.sub(r'\b(?:align|position|size|line):[^\s]+', '', line).strip()
        line = re.sub(r'\s+', ' ', line)
        if line:
            cleaned_lines.append(line)

    deduped: list[str] = []
    for line in cleaned_lines:
        if not deduped or deduped[-1] != line:
            deduped.append(line)

    paragraphs: list[str] = []
    current: list[str] = []
    for line in deduped:
        current.append(line)
        joined = ' '.join(current)
        if len(joined) >= 240 or re.search(r'[.!?。！？]$', line):
            paragraphs.append(joined)
            current = []
    if current:
        paragraphs.append(' '.join(current))

    transcript = '\n\n'.join(paragraphs).strip()
    if not transcript:
        return []
    return [{
        'content': transcript,
        'source': str(path.name),
        'type_hint': 'speech',
    }]


def _read_srt(path: Path) -> list[dict]:
    return _read_subtitle(path)


def _read_vtt(path: Path) -> list[dict]:
    return _read_subtitle(path)


# ─── BibTeX ──────────────────────────────────────────────────────────────────

def _read_bibtex(path: Path) -> list[dict]:
    content = path.read_text(encoding='utf-8', errors='ignore')
    entries = re.split(r'\n@', content)
    results = []
    for entry in entries:
        if not entry.strip():
            continue
        if not entry.startswith('@'):
            entry = '@' + entry
        title_m = re.search(r'title\s*=\s*[{"](.+?)[}"]', entry, re.IGNORECASE)
        author_m = re.search(r'author\s*=\s*[{"](.+?)[}"]', entry, re.IGNORECASE)
        year_m = re.search(r'year\s*=\s*[{"]?(\d{4})[}"]?', entry, re.IGNORECASE)
        abstract_m = re.search(r'abstract\s*=\s*[{"](.+?)[}"]\s*[,}]', entry, re.IGNORECASE | re.DOTALL)
        venue_m = re.search(r'(?:journal|booktitle|venue)\s*=\s*[{"](.+?)[}"]', entry, re.IGNORECASE)

        title = title_m.group(1) if title_m else ''
        author = author_m.group(1) if author_m else ''
        year = year_m.group(1) if year_m else ''
        abstract = abstract_m.group(1).strip() if abstract_m else ''
        venue = venue_m.group(1) if venue_m else ''

        if not title:
            continue

        text = f'Title: {title}\nAuthor: {author}\nYear: {year}\nVenue: {venue}'
        if abstract:
            text += f'\n\nAbstract: {abstract}'

        results.append({
            'content': text,
            'source': str(path.name),
            'type_hint': 'paper',
            'metadata': {'title': title, 'author': author, 'year': year, 'venue': venue},
        })
    return results


# ─── Chat Records ────────────────────────────────────────────────────────────

_CHAT_LINE_RE = re.compile(
    r'^(?P<time>\d{4}[-/]\d{1,2}[-/]\d{1,2}[\s\d:]*)\s+(?P<sender>.+?)[:：]\s*(?P<content>.+)$'
)


def _read_chat_txt(path: Path) -> list[dict]:
    text = path.read_text(encoding='utf-8', errors='ignore')
    messages = []
    current_msg = None

    for line in text.splitlines():
        m = _CHAT_LINE_RE.match(line.strip())
        if m:
            if current_msg:
                messages.append(current_msg)
            current_msg = {
                'time': m.group('time').strip(),
                'sender': m.group('sender').strip(),
                'content': m.group('content').strip(),
            }
        elif current_msg and line.strip():
            current_msg['content'] += '\n' + line.strip()

    if current_msg:
        messages.append(current_msg)

    if not messages:
        return [{
            'content': text,
            'source': str(path.name),
            'type_hint': 'chat',
        }]

    content_parts = []
    for msg in messages:
        ts = msg.get('time', '')
        content_parts.append(f"[{ts}] {msg['sender']}: {msg['content']}")

    return [{
        'content': '\n'.join(content_parts),
        'source': str(path.name),
        'type_hint': 'chat',
        'metadata': {'message_count': len(messages)},
    }]


# ─── JSON ────────────────────────────────────────────────────────────────────

def _read_json_chat(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError:
        return [{'content': path.read_text(encoding='utf-8'), 'source': str(path.name)}]

    messages = []

    if isinstance(data, list):
        raw_msgs = data
    elif isinstance(data, dict):
        raw_msgs = (
            data.get('messages')
            or data.get('records')
            or data.get('data')
            or data.get('items')
            or [data]
        )
    else:
        return [{'content': json.dumps(data, ensure_ascii=False), 'source': str(path.name)}]

    if isinstance(raw_msgs, list) and raw_msgs and isinstance(raw_msgs[0], dict):
        for msg in raw_msgs:
            sender = (
                msg.get('sender_name')
                or msg.get('sender')
                or msg.get('from')
                or msg.get('user_name')
                or msg.get('author')
                or ''
            )
            content = (
                msg.get('content')
                or msg.get('text')
                or msg.get('message')
                or msg.get('body')
                or msg.get('abstract')
                or ''
            )
            timestamp = (
                msg.get('timestamp')
                or msg.get('create_time')
                or msg.get('time')
                or msg.get('date')
                or ''
            )

            if isinstance(content, dict):
                content = content.get('text') or content.get('content') or str(content)
            if isinstance(content, list):
                content = ' '.join(
                    c.get('text', '') if isinstance(c, dict) else str(c)
                    for c in content
                )

            if not content or str(content).strip() in ['[图片]', '[文件]', '[撤回了一条消息]', '[语音]']:
                continue

            messages.append({
                'sender': str(sender),
                'content': str(content).strip(),
                'timestamp': str(timestamp),
            })

    if messages:
        content_parts = []
        for msg in messages:
            ts = msg.get('timestamp', '')
            content_parts.append(f"[{ts}] {msg['sender']}: {msg['content']}")
        return [{
            'content': '\n'.join(content_parts),
            'source': str(path.name),
            'type_hint': 'chat',
            'metadata': {'message_count': len(messages)},
        }]

    return [{
        'content': json.dumps(data, ensure_ascii=False, indent=2),
        'source': str(path.name),
    }]


# ─── CSV ─────────────────────────────────────────────────────────────────────

def _read_csv(path: Path) -> list[dict]:
    rows = []
    with path.open('r', encoding='utf-8', errors='ignore', newline='') as f:
        reader = csv.reader(f)
        for row in reader:
            rows.append(' | '.join(cell.strip() for cell in row))
    content = '\n'.join(rows)
    if not content.strip():
        return []
    return [{'content': content, 'source': str(path.name)}]


# ─── DOCX ────────────────────────────────────────────────────────────────────

def _read_docx(path: Path) -> list[dict]:
    try:
        from docx import Document
        doc = Document(str(path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        content = '\n\n'.join(paragraphs)
        if not content.strip():
            return []
        return [{'content': content, 'source': str(path.name)}]
    except ImportError:
        return [{
            'content': f'[DOCX 文件需要 python-docx: pip install python-docx]',
            'source': str(path.name),
        }]


# ─── Plain Text / Markdown ──────────────────────────────────────────────────

def _read_text(path: Path) -> list[dict]:
    content = path.read_text(encoding='utf-8', errors='ignore').strip()
    if not content:
        return []

    type_hint = ''
    fn_lower = path.name.lower()
    if any(k in fn_lower for k in ('meeting', '组会', 'seminar', 'notes')):
        type_hint = 'meeting'
    elif any(k in fn_lower for k in ('review', '审稿', 'comment', 'feedback', '批注')):
        type_hint = 'annotation'
    elif any(k in fn_lower for k in ('speech', 'talk', 'interview', 'keynote')):
        type_hint = 'speech'
    elif any(k in fn_lower for k in ('lecture', 'slides', 'ppt', '讲义')):
        type_hint = 'lecture'

    return [{
        'content': content,
        'source': str(path.name),
        'type_hint': type_hint,
    }]


# ─── WeChat SQLite ───────────────────────────────────────────────────────────

def _read_wechat_db(path: Path, target_name: str = '') -> list[dict]:
    results = []
    try:
        conn = sqlite3.connect(str(path))
        cursor = conn.cursor()

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]

        msg_table = None
        for t in tables:
            if 'message' in t.lower() or 'msg' in t.lower() or 'chat' in t.lower():
                msg_table = t
                break

        if not msg_table:
            return [{'content': f'[WeChat DB] 未找到消息表，可用表: {", ".join(tables)}', 'source': str(path.name)}]

        cursor.execute(f"PRAGMA table_info({msg_table})")
        columns = [col[1] for col in cursor.fetchall()]

        sender_col = None
        content_col = None
        time_col = None

        for col in columns:
            cl = col.lower()
            if 'sender' in cl or 'talker' in cl or 'username' in cl:
                sender_col = col
            if 'content' in cl or 'message' in cl or 'text' in cl:
                content_col = col
            if 'time' in cl or 'date' in cl or 'create' in cl:
                time_col = col

        if not content_col:
            return [{'content': f'[WeChat DB] 未找到内容列，可用列: {", ".join(columns)}', 'source': str(path.name)}]

        select_cols = [content_col]
        if sender_col:
            select_cols.insert(0, sender_col)
        if time_col:
            select_cols.append(time_col)

        cursor.execute(f"SELECT {', '.join(select_cols)} FROM {msg_table} ORDER BY {time_col or 'rowid'}")
        rows = cursor.fetchall()

        content_parts = []
        for row in rows:
            if sender_col and time_col:
                sender, content, ts = row[0], row[1], row[2]
            elif sender_col:
                sender, content = row[0], row[1]
                ts = ''
            else:
                content = row[0]
                sender = ''
                ts = ''

            if not content or str(content).strip() in ['[图片]', '[文件]', '[撤回了一条消息]']:
                continue

            if target_name and target_name not in str(sender):
                continue

            content_parts.append(f"[{ts}] {sender}: {content}")

        conn.close()

        if content_parts:
            results.append({
                'content': '\n'.join(content_parts),
                'source': str(path.name),
                'type_hint': 'chat',
                'metadata': {'message_count': len(content_parts), 'format': 'wechat_sqlite'},
            })
    except Exception as e:
        results.append({'content': f'[WeChat DB 读取失败] {e}', 'source': str(path.name)})

    return results


# ─── Dispatcher ──────────────────────────────────────────────────────────────

def _read_file(path: Path) -> list[dict]:
    ext = path.suffix.lower()

    if ext == '.pdf':
        return [_wrap_single(path, _read_pdf(path), 'paper')]
    elif ext == '.eml':
        return _read_eml(path)
    elif ext == '.mbox':
        return _read_mbox(path)
    elif ext == '.srt':
        return _read_srt(path)
    elif ext == '.vtt':
        return _read_vtt(path)
    elif ext == '.bib':
        return _read_bibtex(path)
    elif ext == '.csv':
        return _read_csv(path)
    elif ext == '.docx':
        return _read_docx(path)
    elif ext == '.json':
        return _read_json_chat(path)
    elif ext == '.db' or ext == '.sqlite':
        return _read_wechat_db(path)
    elif ext in TEXT_EXTS:
        return _read_chat_txt(path) if _is_chat_file(path) else _read_text(path)
    else:
        return []


def _is_chat_file(path: Path) -> bool:
    fn_lower = path.name.lower()
    if any(k in fn_lower for k in ('chat', 'wechat', '聊天', '微信', 'qq', 'message')):
        return True
    try:
        sample = path.read_text(encoding='utf-8', errors='ignore')[:5000]
        chat_lines = sum(1 for line in sample.splitlines()[:50] if _CHAT_LINE_RE.match(line.strip()))
        return chat_lines > 5
    except Exception:
        return False


def _wrap_single(path: Path, content: str, type_hint: str = '') -> dict:
    return {
        'content': content,
        'source': str(path.name),
        'type_hint': type_hint,
    }


# ─── Public API ──────────────────────────────────────────────────────────────

def import_material(path: str, target_name: str = '') -> list[dict]:
    p = Path(path)
    if not p.exists():
        return [{'error': f'路径不存在: {path}'}]

    if p.is_file():
        return _read_file(p)

    if p.is_dir():
        results = []
        for f in sorted(p.rglob('*')):
            if f.is_file() and f.suffix.lower() in SUPPORTED_EXTS:
                try:
                    file_results = _read_file(f)
                    results.extend(file_results)
                except Exception as e:
                    results.append({'error': f'读取 {f.name} 失败: {e}', 'source': str(f.name)})
        return results

    return []


def import_materials_batch(paths: list[str], target_name: str = '') -> dict:
    all_materials = []
    errors = []

    for p in paths:
        results = import_material(p, target_name)
        for r in results:
            if 'error' in r:
                errors.append(r)
            else:
                all_materials.append(r)

    seen_hashes = set()
    unique = []
    for mat in all_materials:
        h = hashlib.md5(mat.get('content', '').strip().encode('utf-8')).hexdigest()
        if h not in seen_hashes:
            seen_hashes.add(h)
            unique.append(mat)

    return {
        'materials': unique,
        'errors': errors,
        'stats': {
            'total_files': len(paths),
            'total_materials': len(unique),
            'total_chars': sum(len(m.get('content', '')) for m in unique),
            'duplicates_removed': len(all_materials) - len(unique),
            'errors': len(errors),
        },
        'imported_at': datetime.now().isoformat(),
    }


def normalize_material_for_scholar(material: dict, privacy: str = 'auto',
                                    source_rank: int = 0) -> dict:
    """将导入材料归一化为 scholar skill 的 sources.jsonl 格式。"""
    content = material.get('content', '')
    source = material.get('source', '')
    type_hint = material.get('type_hint', '')

    if privacy == 'auto':
        privacy_val = _infer_privacy(type_hint, source)
    else:
        privacy_val = privacy

    if source_rank == 0:
        source_rank_val = _infer_source_rank(type_hint)
    else:
        source_rank_val = source_rank

    source_id = f"src_{hashlib.md5(f'{source}:{content[:100]}'.encode('utf-8')).hexdigest()[:8]}"

    source_type = _map_type_hint_to_source_type(type_hint)

    usable_for_claims = source_rank_val <= 5 and privacy_val != 'private'

    return {
        'source_id': source_id,
        'type': source_type,
        'track': _infer_track(type_hint),
        'title': source,
        'url': '',
        'local_path': material.get('file_path', ''),
        'date': material.get('date', ''),
        'source_rank': source_rank_val,
        'privacy': privacy_val,
        'collected_at': datetime.now().isoformat(),
        'notes': f"Imported material: {type_hint}",
        'usable_for_claims': usable_for_claims,
        'content_preview': content[:200] if content else '',
        'content_length': len(content),
    }


def _infer_privacy(type_hint: str, source: str) -> str:
    private_types = {'chat', 'meeting', 'email', 'annotation'}
    if type_hint in private_types:
        return 'local'
    source_lower = source.lower()
    if any(k in source_lower for k in ('wechat', '微信', 'chat', 'meeting', '组会', 'email', '邮件')):
        return 'local'
    return 'public'


def _infer_source_rank(type_hint: str) -> int:
    rank_map = {
        'speech': 2,
        'paper': 3,
        'review': 2,
        'annotation': 1,
        'email': 1,
        'meeting': 1,
        'chat': 1,
        'blog': 4,
        'lecture': 2,
        'book': 2,
        'other': 6,
    }
    return rank_map.get(type_hint, 6)


def _map_type_hint_to_source_type(type_hint: str) -> str:
    mapping = {
        'speech': 'interview',
        'paper': 'paper_metadata',
        'review': 'review',
        'annotation': 'other',
        'email': 'other',
        'meeting': 'other',
        'chat': 'other',
        'blog': 'blog',
        'lecture': 'lecture',
        'book': 'book',
        'other': 'other',
    }
    return mapping.get(type_hint, 'other')


def _infer_track(type_hint: str) -> str:
    track_map = {
        'speech': 'first_person',
        'paper': 'works',
        'review': 'external_views',
        'annotation': 'decision_records',
        'email': 'decision_records',
        'meeting': 'decision_records',
        'chat': 'first_person',
        'blog': 'first_person',
        'lecture': 'first_person',
        'book': 'works',
        'other': 'unknown',
    }
    return track_map.get(type_hint, 'unknown')


def import_materials_for_scholar(paths: list[str], target_name: str = '',
                                  privacy: str = 'auto') -> dict:
    """导入材料并归一化为 scholar skill 格式。"""
    batch_result = import_materials_batch(paths, target_name)

    normalized_sources = []
    for mat in batch_result['materials']:
        norm = normalize_material_for_scholar(mat, privacy=privacy)
        normalized_sources.append(norm)

    return {
        'sources': normalized_sources,
        'materials': batch_result['materials'],
        'stats': batch_result['stats'],
        'imported_at': batch_result['imported_at'],
    }


def save_import(result: dict, output_path: str) -> str:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return str(out)


def extract_speech_texts(materials: list[dict]) -> list[str]:
    """从导入材料中提取学者的发言/观点文本，用于深度分析。"""
    speech_texts = []
    for mat in materials:
        content = mat.get('content', '')
        type_hint = mat.get('type_hint', '')

        if type_hint in ('speech', 'meeting', 'chat', 'annotation', 'email'):
            speech_texts.append(content)
            continue

        content_lower = content[:2000].lower()
        if any(k in content_lower for k in (
            'abstract', 'we propose', 'our method', 'our approach',
            'we present', 'we introduce', 'our framework',
            'we argue', 'we believe', 'we show',
            '我认为', '我的观点', '我觉得', '我主张',
            '组会', 'seminar', 'meeting notes',
            'review', '审稿', 'reviewer', 'metareviewer',
            '拒稿', '接受', 'minor revision', 'major revision',
            '建议', '批注', '反馈', 'comment',
            '讨论', '讨论了', '核心观点',
        )):
            speech_texts.append(content)

    return speech_texts


def main():
    import argparse
    parser = argparse.ArgumentParser(description='素材导入器')
    parser.add_argument('paths', nargs='+', help='文件或目录路径')
    parser.add_argument('--output', '-o', help='输出 JSON 路径')
    parser.add_argument('--target', '-t', default='', help='目标人物姓名（用于聊天记录过滤）')
    parser.add_argument('--stats-only', action='store_true', help='仅显示统计信息')
    args = parser.parse_args()

    result = import_materials_batch(args.paths, args.target)

    if args.output:
        save_import(result, args.output)
        print(f'已保存: {args.output}')

    print(json.dumps(result['stats'], ensure_ascii=False, indent=2))

    if not args.stats_only:
        for mat in result['materials'][:5]:
            preview = mat.get('content', '')[:200]
            print(f"\n--- {mat.get('source', '?')} ({mat.get('type_hint', '?')}) ---")
            print(preview)
            if len(mat.get('content', '')) > 200:
                print('...')


if __name__ == '__main__':
    main()
