#!/usr/bin/env python3
"""Scholar Taste engine.

This module intentionally exposes only the scholar-skill workflow. The older
profile-analysis commands were removed so the package has one clear runtime
surface: create a scholar skill, import evidence, build/update the skill, and
critique ideas with the scholar's taste.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .evidence_ledger import add_claim, create_ledger
from .idea_evaluator import evaluate_idea_with_protocol, format_evaluation_report
from .material_importer import import_materials_for_scholar, save_import
from .publication_resolver import (
    merge_works,
    resolve_from_bibtex,
    resolve_from_titles,
    tag_author_position,
)
from .quality_check import check_skill
from .research_merger import merge_research_notes
from .scholar_skill_writer import (
    create_scholar_skill,
    list_scholar_skills,
    update_scholar_skill,
)
from .source_collector import collect_public_sources
from .work_selector import format_works_for_analysis, select_representative_works


class TasteEngine:
    """Main engine for creating and maintaining scholar taste skills."""

    def __init__(self, output_base: str = './scholar-taste-output'):
        self.output_base = Path(output_base)

    @property
    def scholars_dir(self) -> Path:
        return self.output_base / 'scholars'

    def scholar_dir(self, slug: str) -> Path:
        return self.scholars_dir / slug

    def create_scholar(
        self,
        name: str,
        institution: str = '',
        field: str = '',
        language: str = 'zh-CN',
        research_mode: str = 'local_first',
        distill_depth: str = 'standard',
        material_paths: Iterable[str] | None = None,
        target_name: str = '',
        privacy: str = 'auto',
    ) -> dict:
        """Create a scholar skill project and optionally import initial materials."""
        slug = _slugify(name)
        self.scholars_dir.mkdir(parents=True, exist_ok=True)
        skill_dir = self.scholar_dir(slug)

        if skill_dir.exists():
            return {
                'status': 'exists',
                'slug': slug,
                'skill_dir': str(skill_dir),
                'message': f'学者 {name} 的 skill 已存在；请使用 update-scholar 或 import-material 更新。',
            }

        imported_sources = []
        initial_import = None
        paths = [str(p) for p in (material_paths or []) if str(p).strip()]
        if paths:
            initial_import = import_materials_for_scholar(paths, target_name or name, privacy=privacy)
            imported_sources = initial_import.get('sources', [])

        meta = {
            'name': name,
            'display_name': name,
            'slug': slug,
            'field': field,
            'institution': institution,
            'language': language,
            'research_mode': research_mode,
            'distill_depth': distill_depth,
            'initial_material_imported_at': initial_import.get('imported_at') if initial_import else '',
        }

        artifacts = {
            'taste': f'# Academic Taste: {name}\n\n（待分析）\n',
            'voice': f'# Voice: {name}\n\n（待分析）\n',
            'critique_protocol': f'# Critique Protocol: {name}\n\n（待分析）\n',
            'sources': imported_sources,
            'evidence_ledger': create_ledger(),
        }

        skill_dir_str = create_scholar_skill(str(self.scholars_dir), slug, meta, artifacts)
        if initial_import:
            self._persist_import(self.scholar_dir(slug), initial_import, prefix='initial')

        return {
            'status': 'created',
            'slug': slug,
            'skill_dir': skill_dir_str,
            'meta': meta,
            'initial_materials': _import_summary(initial_import),
            'next_steps': [
                f'research {slug}',
                f'select-works {slug}',
                f'build-skill {slug} --taste-file ... --voice-file ... --protocol-file ...',
            ],
        }

    def import_material(
        self,
        slug: str,
        material_paths: Iterable[str],
        target_name: str = '',
        privacy: str = 'auto',
    ) -> dict:
        """Import local/private materials into an existing scholar skill."""
        skill_dir = self.scholar_dir(slug)
        if not skill_dir.exists():
            return {'status': 'error', 'message': f'学者 {slug} 不存在，请先运行 create-scholar'}

        meta = _read_json(skill_dir / 'meta.json', {})
        target = target_name or meta.get('display_name') or meta.get('name') or slug
        result = import_materials_for_scholar(list(material_paths), target, privacy=privacy)
        self._persist_import(skill_dir, result, prefix='import')

        existing = _read_sources_jsonl(skill_dir / 'sources.jsonl')
        existing_ids = {s.get('source_id') for s in existing}
        new_sources = [s for s in result.get('sources', []) if s.get('source_id') not in existing_ids]
        update_result = update_scholar_skill(str(skill_dir), {'sources': new_sources}) if new_sources else {
            'status': 'no_change',
            'changed_files': [],
        }

        return {
            'status': 'imported',
            'slug': slug,
            'materials': _import_summary(result),
            'new_source_records': len(new_sources),
            'update': update_result,
        }

    def research(self, slug: str, mode: str = '') -> dict:
        """Collect and merge public source notes for a scholar."""
        skill_dir = self.scholar_dir(slug)
        if not skill_dir.exists():
            return {'status': 'error', 'message': f'学者 {slug} 不存在，请先运行 create-scholar'}

        meta = _read_json(skill_dir / 'meta.json', {})
        name = meta.get('display_name', meta.get('name', slug))
        research_mode = mode or meta.get('research_mode', 'local_first')

        collected = collect_public_sources(
            query={'name': name, 'institution': meta.get('institution', ''), 'field': meta.get('field', '')},
            mode=research_mode,
            output_dir=str(skill_dir / 'research' / 'raw'),
        )
        merged = merge_research_notes(
            raw_dir=str(skill_dir / 'research' / 'raw'),
            output_dir=str(skill_dir / 'research' / 'merged'),
            scholar_name=name,
        )

        existing_sources = _read_sources_jsonl(skill_dir / 'sources.jsonl')
        existing_ids = {s.get('source_id') for s in existing_sources}
        new_sources = [s for s in collected.get('sources', []) if s.get('source_id') not in existing_ids]
        _write_sources_jsonl(existing_sources + new_sources, skill_dir / 'sources.jsonl')

        return {
            'status': 'researched',
            'slug': slug,
            'total_sources': collected.get('total_sources', 0),
            'after_dedup': merged.get('total_after_dedup', 0),
            'after_audit': merged.get('total_after_audit', 0),
            'by_track': merged.get('by_track', {}),
            'new_source_records': len(new_sources),
        }

    def select_works(
        self,
        slug: str,
        bib_file: str = '',
        title_file: str = '',
        target_author: str = '',
        depth: str = '',
    ) -> dict:
        """Select representative works from imported BibTeX/title lists."""
        skill_dir = self.scholar_dir(slug)
        if not skill_dir.exists():
            return {'status': 'error', 'message': f'学者 {slug} 不存在'}

        meta = _read_json(skill_dir / 'meta.json', {})
        target_author = target_author or meta.get('display_name') or meta.get('name', '')
        depth = depth or meta.get('distill_depth', 'standard')

        works_path = skill_dir / 'materials' / 'works.json'
        works = _read_json(works_path, []) if works_path.exists() else []

        if bib_file and Path(bib_file).exists():
            works = merge_works(works, resolve_from_bibtex(bib_file, target_author))
        if title_file and Path(title_file).exists():
            works = merge_works(works, resolve_from_titles(title_file, target_author, enrich=True))

        works = tag_author_position(works, target_author)
        works_path.parent.mkdir(parents=True, exist_ok=True)
        works_path.write_text(json.dumps(works, ensure_ascii=False, indent=2), encoding='utf-8')

        selection = select_representative_works(works, target_author=target_author, depth=depth)
        selection_path = skill_dir / 'research' / 'selected_works.json'
        selection_path.parent.mkdir(parents=True, exist_ok=True)
        selection_path.write_text(json.dumps(selection, ensure_ascii=False, indent=2), encoding='utf-8')
        (skill_dir / 'research' / 'selected_works.md').write_text(format_works_for_analysis(selection), encoding='utf-8')

        return {
            'status': 'selected',
            'slug': slug,
            'total_available': selection.get('total_available', 0),
            'selected_count': len(selection.get('selected_works', [])),
            'coverage': selection.get('coverage', {}),
            'thin_buckets': selection.get('thin_buckets', []),
        }

    def build_skill(
        self,
        slug: str,
        taste: str = '',
        voice: str = '',
        critique_protocol: str = '',
        claims: list[dict] | None = None,
    ) -> dict:
        """Build or rebuild the generated scholar skill files."""
        skill_dir = self.scholar_dir(slug)
        if not skill_dir.exists():
            return {'status': 'error', 'message': f'学者 {slug} 不存在'}

        taste = taste or _read_text(skill_dir / 'taste.md')
        voice = voice or _read_text(skill_dir / 'voice.md')
        critique_protocol = critique_protocol or _read_text(skill_dir / 'critique_protocol.md')
        ledger = _read_json(skill_dir / 'evidence_ledger.json', create_ledger())

        for claim in claims or []:
            try:
                ledger = add_claim(ledger, claim)
            except ValueError:
                continue

        result = update_scholar_skill(str(skill_dir), {
            'taste': taste,
            'voice': voice,
            'critique_protocol': critique_protocol,
            'sources': _read_sources_jsonl(skill_dir / 'sources.jsonl'),
            'evidence_ledger': ledger,
        })

        return {
            'status': 'built',
            'slug': slug,
            'version': result.get('new_version', 'v1'),
            'changed_files': result.get('changed_files', []),
            'update': result,
        }

    def quality_check(self, slug: str) -> dict:
        skill_dir = self.scholar_dir(slug)
        if not skill_dir.exists():
            return {'status': 'error', 'message': f'学者 {slug} 不存在'}
        return check_skill(str(skill_dir))

    def update_scholar(
        self,
        slug: str,
        new_materials: Iterable[str] | None = None,
        new_bib: str = '',
        new_titles: str = '',
        taste: str = '',
        voice: str = '',
        critique_protocol: str = '',
        claims: list[dict] | None = None,
        target_name: str = '',
        privacy: str = 'auto',
    ) -> dict:
        """Update scholar materials, works, or generated taste files."""
        skill_dir = self.scholar_dir(slug)
        if not skill_dir.exists():
            return {'status': 'error', 'message': f'学者 {slug} 不存在'}

        changes: dict = {}
        material_result = None

        if new_materials:
            material_result = self.import_material(slug, new_materials, target_name=target_name, privacy=privacy)

        if new_bib or new_titles:
            self.select_works(slug, bib_file=new_bib, title_file=new_titles, target_author=target_name)

        if taste:
            changes['taste'] = taste
        if voice:
            changes['voice'] = voice
        if critique_protocol:
            changes['critique_protocol'] = critique_protocol
        if claims:
            ledger = _read_json(skill_dir / 'evidence_ledger.json', create_ledger())
            for claim in claims:
                try:
                    ledger = add_claim(ledger, claim)
                except ValueError:
                    continue
            changes['evidence_ledger'] = ledger

        update_result = update_scholar_skill(str(skill_dir), changes) if changes else {
            'status': 'no_change',
            'changed_files': [],
        }

        return {
            'status': 'updated' if changes or material_result else 'no_change',
            'slug': slug,
            'material_import': material_result,
            'skill_update': update_result,
        }

    def correct(self, slug: str, target: str, wrong: str, correct: str) -> dict:
        """Apply a user correction and produce the normal change report."""
        skill_dir = self.scholar_dir(slug)
        if not skill_dir.exists():
            return {'status': 'error', 'message': f'学者 {slug} 不存在'}

        target_map = {
            'academic_taste': 'taste',
            'taste': 'taste',
            'voice': 'voice',
            'critique_protocol': 'critique_protocol',
            'protocol': 'critique_protocol',
        }
        artifact = target_map.get(target)
        if artifact not in {'taste', 'voice', 'critique_protocol'}:
            return {'status': 'error', 'message': f'不支持的纠偏目标: {target}'}

        path = skill_dir / f'{artifact}.md'
        content = _read_text(path)
        if wrong and wrong in content:
            content = content.replace(wrong, correct)
        else:
            content = content + f'\n\n## User Correction - {datetime.now().strftime("%Y-%m-%d")}\n\n- 原判断：{wrong}\n- 用户纠正：{correct}\n'

        result = update_scholar_skill(
            str(skill_dir),
            {artifact: content},
            correction={'target': artifact, 'wrong': wrong, 'correct': correct},
        )
        return result

    def critique(self, slug: str, input_type: str, content: str) -> dict:
        """Critique an idea/proposal through the generated scholar taste protocol."""
        skill_dir = self.scholar_dir(slug)
        if not skill_dir.exists():
            return {'status': 'error', 'message': f'学者 {slug} 不存在'}

        skill_md = _read_text(skill_dir / 'SKILL.md')
        taste = _read_text(skill_dir / 'taste.md') or skill_md
        voice = _read_text(skill_dir / 'voice.md')
        protocol = _read_text(skill_dir / 'critique_protocol.md') or skill_md
        if not taste:
            return {'status': 'error', 'message': f'学者 {slug} 的品位分析尚未完成，请先运行 build-skill'}

        result = evaluate_idea_with_protocol(
            taste_md=taste,
            voice_md=voice,
            critique_protocol_md=protocol,
            idea_title=content[:100],
            idea_description=content,
            input_type=input_type,
        )
        result['scholar_slug'] = slug
        result['input_type'] = input_type
        return result

    def list_scholars(self) -> list[dict]:
        if not self.scholars_dir.exists():
            return []
        return list_scholar_skills(str(self.scholars_dir))

    def _persist_import(self, skill_dir: Path, result: dict, prefix: str) -> None:
        materials_dir = skill_dir / 'materials'
        imported_dir = materials_dir / 'imported'
        imported_dir.mkdir(parents=True, exist_ok=True)

        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        save_import(result, str(materials_dir / f'{prefix}_{stamp}.json'))

        for idx, material in enumerate(result.get('materials', []), start=1):
            source = material.get('source') or f'material_{idx}'
            safe_name = _safe_filename(source)
            if not safe_name.endswith('.txt'):
                safe_name = f'{safe_name}.txt'
            text_path = imported_dir / safe_name
            if text_path.exists():
                text_path = imported_dir / f'{Path(safe_name).stem}_{idx}.txt'
            text_path.write_text(material.get('content', ''), encoding='utf-8')


def _slugify(name: str) -> str:
    slug = re.sub(r'[^\w]+', '-', name.lower(), flags=re.UNICODE).strip('-')
    return slug or 'scholar'


def _safe_filename(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\r\n\t]+', '_', name).strip(' ._')
    return cleaned[:120] or 'material'


def _read_text(path: Path) -> str:
    return path.read_text(encoding='utf-8') if path.exists() else ''


def _read_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except json.JSONDecodeError:
        return default


def _read_sources_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    sources = []
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        try:
            sources.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return sources


def _write_sources_jsonl(sources: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(s, ensure_ascii=False) for s in sources]
    path.write_text('\n'.join(lines) + ('\n' if lines else ''), encoding='utf-8')


def _import_summary(result: dict | None) -> dict:
    if not result:
        return {
            'total_files': 0,
            'total_materials': 0,
            'total_chars': 0,
            'duplicates_removed': 0,
            'errors': 0,
        }
    return dict(result.get('stats', {}))


def _read_optional_file(path: str) -> str:
    return Path(path).read_text(encoding='utf-8') if path and Path(path).exists() else ''


def main() -> None:
    parser = argparse.ArgumentParser(description='Scholar Taste skill engine')
    parser.add_argument('--output', default='./scholar-taste-output', help='输出目录')
    sub = parser.add_subparsers(dest='command')

    p_create = sub.add_parser('create-scholar', help='创建学者 skill 项目')
    p_create.add_argument('name', help='学者姓名')
    p_create.add_argument('--institution', default='', help='所属机构')
    p_create.add_argument('--field', default='', help='研究领域')
    p_create.add_argument('--language', default='zh-CN', help='输出语言')
    p_create.add_argument('--research-mode', default='local_first', help='research 模式')
    p_create.add_argument('--depth', default='standard', help='蒸馏深度: quick/standard/deep')
    p_create.add_argument('--material', nargs='*', default=[], help='初始导入的文件或目录')
    p_create.add_argument('--target', default='', help='材料中要过滤/识别的目标人物姓名')
    p_create.add_argument('--privacy', default='auto', help='素材隐私标记: auto/public/local/private')

    p_import = sub.add_parser('import-material', help='向已有学者 skill 导入材料')
    p_import.add_argument('slug', help='学者代号')
    p_import.add_argument('paths', nargs='+', help='文件或目录路径')
    p_import.add_argument('--target', default='', help='材料中要过滤/识别的目标人物姓名')
    p_import.add_argument('--privacy', default='auto', help='素材隐私标记: auto/public/local/private')

    p_research = sub.add_parser('research', help='收集公开资料')
    p_research.add_argument('slug', help='学者代号')
    p_research.add_argument('--mode', default='', help='覆盖默认 research 模式')

    p_select = sub.add_parser('select-works', help='选择代表作')
    p_select.add_argument('slug', help='学者代号')
    p_select.add_argument('--bib', default='', help='BibTeX 文件路径')
    p_select.add_argument('--titles', default='', help='标题列表文件路径')
    p_select.add_argument('--author', default='', help='目标作者姓名')
    p_select.add_argument('--depth', default='', help='覆盖默认蒸馏深度')

    p_build = sub.add_parser('build-skill', help='构建学者 skill 产物')
    p_build.add_argument('slug', help='学者代号')
    p_build.add_argument('--taste-file', default='', help='taste.md 文件路径')
    p_build.add_argument('--voice-file', default='', help='voice.md 文件路径')
    p_build.add_argument('--protocol-file', default='', help='critique_protocol.md 文件路径')

    p_qc = sub.add_parser('quality-check', help='质量检查')
    p_qc.add_argument('slug', help='学者代号')

    p_update = sub.add_parser('update-scholar', help='更新学者 skill')
    p_update.add_argument('slug', help='学者代号')
    p_update.add_argument('--material', nargs='*', default=[], help='新增材料文件或目录')
    p_update.add_argument('--target', default='', help='材料中要过滤/识别的目标人物姓名')
    p_update.add_argument('--privacy', default='auto', help='素材隐私标记')
    p_update.add_argument('--bib', default='', help='新增 BibTeX 文件')
    p_update.add_argument('--titles', default='', help='新增标题列表文件')
    p_update.add_argument('--taste-file', default='', help='更新 taste.md')
    p_update.add_argument('--voice-file', default='', help='更新 voice.md')
    p_update.add_argument('--protocol-file', default='', help='更新 critique_protocol.md')

    p_correct = sub.add_parser('correct', help='用户纠偏')
    p_correct.add_argument('slug', help='学者代号')
    p_correct.add_argument('--target', required=True, help='纠偏目标: taste/voice/critique_protocol')
    p_correct.add_argument('--wrong', required=True, help='原来不对的内容')
    p_correct.add_argument('--correct', required=True, help='正确内容')

    p_critique = sub.add_parser('critique', help='以学者品位点评研究工作')
    p_critique.add_argument('slug', help='学者代号')
    p_critique.add_argument('--type', default='idea', help='输入类型')
    p_critique.add_argument('--content', default='', help='内容文本')
    p_critique.add_argument('--file', default='', help='内容文件路径')

    sub.add_parser('list-scholars', help='列出所有学者 skill')

    args = parser.parse_args()
    engine = TasteEngine(args.output)

    if args.command == 'create-scholar':
        result = engine.create_scholar(
            name=args.name,
            institution=args.institution,
            field=args.field,
            language=args.language,
            research_mode=args.research_mode,
            distill_depth=args.depth,
            material_paths=args.material,
            target_name=args.target,
            privacy=args.privacy,
        )
    elif args.command == 'import-material':
        result = engine.import_material(args.slug, args.paths, target_name=args.target, privacy=args.privacy)
    elif args.command == 'research':
        result = engine.research(args.slug, mode=args.mode)
    elif args.command == 'select-works':
        result = engine.select_works(args.slug, bib_file=args.bib, title_file=args.titles, target_author=args.author, depth=args.depth)
    elif args.command == 'build-skill':
        result = engine.build_skill(
            args.slug,
            taste=_read_optional_file(args.taste_file),
            voice=_read_optional_file(args.voice_file),
            critique_protocol=_read_optional_file(args.protocol_file),
        )
    elif args.command == 'quality-check':
        result = engine.quality_check(args.slug)
    elif args.command == 'update-scholar':
        result = engine.update_scholar(
            args.slug,
            new_materials=args.material,
            new_bib=args.bib,
            new_titles=args.titles,
            taste=_read_optional_file(args.taste_file),
            voice=_read_optional_file(args.voice_file),
            critique_protocol=_read_optional_file(args.protocol_file),
            target_name=args.target,
            privacy=args.privacy,
        )
    elif args.command == 'correct':
        result = engine.correct(args.slug, target=args.target, wrong=args.wrong, correct=args.correct)
    elif args.command == 'critique':
        content = args.content or _read_optional_file(args.file)
        if not content:
            parser.error('critique 需要 --content 或 --file')
        result = engine.critique(args.slug, input_type=args.type, content=content)
        if 'error' not in result:
            print(format_evaluation_report(result))
    elif args.command == 'list-scholars':
        result = engine.list_scholars()
        for scholar in result:
            print(f"{scholar['slug']:24s} {scholar.get('name', ''):24s} {scholar.get('version', '')}")
        return
    else:
        parser.print_help()
        return

    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == '__main__':
    main()
