"""Runtime tools for the Supervisor Taste scholar-skill workflow."""

from .evidence_ledger import add_claim, create_ledger
from .idea_evaluator import evaluate_idea_with_protocol, format_evaluation_report
from .material_importer import import_materials_for_scholar, save_import
from .publication_resolver import merge_works, resolve_from_bibtex, resolve_from_titles, tag_author_position
from .quality_check import check_skill
from .research_merger import merge_research_notes
from .scholar_skill_writer import create_scholar_skill, list_scholar_skills, update_scholar_skill
from .source_collector import collect_public_sources
from .taste_engine import TasteEngine
from .work_selector import format_works_for_analysis, select_representative_works

__all__ = [
    'TasteEngine',
    'add_claim',
    'create_ledger',
    'evaluate_idea_with_protocol',
    'format_evaluation_report',
    'import_materials_for_scholar',
    'save_import',
    'merge_works',
    'resolve_from_bibtex',
    'resolve_from_titles',
    'tag_author_position',
    'check_skill',
    'merge_research_notes',
    'create_scholar_skill',
    'list_scholar_skills',
    'update_scholar_skill',
    'collect_public_sources',
    'format_works_for_analysis',
    'select_representative_works',
]
