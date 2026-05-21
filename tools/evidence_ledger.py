#!/usr/bin/env python3
"""证据账本模块：管理 claim 与 evidence 的关系，确保每个品位判断可追溯。"""

import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Optional


CLAIM_TYPES = {
    'problem_preference',
    'insight_preference',
    'evidence_preference',
    'expression_preference',
    'voice',
    'negative_preference',
}

CONFIDENCE_LEVELS = {'high', 'medium', 'low'}


def create_ledger() -> dict:
    return {
        'claims': {},
        'metadata': {
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'total_claims': 0,
        },
    }


def _claim_id(claim_text: str, claim_type: str) -> str:
    raw = f"{claim_type}:{claim_text}"
    return f"claim_{hashlib.md5(raw.encode('utf-8')).hexdigest()[:8]}"


def add_claim(ledger: dict, claim: dict) -> str:
    claim_text = claim.get('claim', '').strip()
    claim_type = claim.get('claim_type', '')
    if not claim_text:
        raise ValueError("claim text is required")
    if claim_type and claim_type not in CLAIM_TYPES:
        raise ValueError(f"invalid claim_type: {claim_type}, must be one of {CLAIM_TYPES}")

    cid = claim.get('claim_id') or _claim_id(claim_text, claim_type)

    support = claim.get('support', [])
    for s in support:
        if not s.get('source_id'):
            raise ValueError("each support entry must have source_id")
        s['weight'] = s.get('weight', 0.5)
        if not 0 <= s['weight'] <= 1:
            raise ValueError(f"weight must be 0-1, got {s['weight']}")

    counter_evidence = claim.get('counter_evidence', [])
    confidence = claim.get('confidence', 'medium')
    if confidence not in CONFIDENCE_LEVELS:
        confidence = 'medium'

    entry = {
        'claim_id': cid,
        'claim': claim_text,
        'claim_type': claim_type,
        'support': support,
        'counter_evidence': counter_evidence,
        'confidence': confidence,
        'limitations': claim.get('limitations', ''),
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat(),
    }

    if cid in ledger['claims']:
        old = ledger['claims'][cid]
        old_support_ids = {s.get('source_id') for s in old.get('support', [])}
        for s in support:
            if s['source_id'] not in old_support_ids:
                old['support'].append(s)
        old['updated_at'] = datetime.now().isoformat()
        if confidence != old.get('confidence'):
            old['confidence'] = confidence
        old['counter_evidence'] = counter_evidence or old.get('counter_evidence', [])
        old['limitations'] = claim.get('limitations', '') or old.get('limitations', '')
    else:
        ledger['claims'][cid] = entry
        ledger['metadata']['total_claims'] += 1

    ledger['metadata']['updated_at'] = datetime.now().isoformat()
    return cid


def remove_claim(ledger: dict, claim_id: str) -> bool:
    if claim_id in ledger['claims']:
        del ledger['claims'][claim_id]
        ledger['metadata']['total_claims'] -= 1
        ledger['metadata']['updated_at'] = datetime.now().isoformat()
        return True
    return False


def get_claim(ledger: dict, claim_id: str) -> Optional[dict]:
    return ledger['claims'].get(claim_id)


def add_counter_evidence(ledger: dict, claim_id: str, counter: dict) -> bool:
    """向已有 claim 添加反证。counter 必须包含 source_id。"""
    claim = ledger['claims'].get(claim_id)
    if not claim:
        return False

    if not counter.get('source_id'):
        raise ValueError("counter evidence must have source_id")

    entry = {
        'source_id': counter['source_id'],
        'source_type': counter.get('source_type', 'unknown'),
        'anchor': counter.get('anchor', ''),
        'paraphrase': counter.get('paraphrase', ''),
        'weight': counter.get('weight', 0.5),
    }

    if not claim.get('counter_evidence'):
        claim['counter_evidence'] = []

    existing_ids = {ce.get('source_id') for ce in claim['counter_evidence']}
    if entry['source_id'] not in existing_ids:
        claim['counter_evidence'].append(entry)

    if claim.get('confidence') == 'high' and len(claim['counter_evidence']) >= 2:
        claim['confidence'] = 'medium'

    claim['updated_at'] = datetime.now().isoformat()
    ledger['metadata']['updated_at'] = datetime.now().isoformat()
    return True


def update_claim_confidence(ledger: dict, claim_id: str, confidence: str,
                             reason: str = '') -> bool:
    """更新 claim 的置信度。"""
    claim = ledger['claims'].get(claim_id)
    if not claim:
        return False

    if confidence not in CONFIDENCE_LEVELS:
        raise ValueError(f"confidence must be one of {CONFIDENCE_LEVELS}")

    old_confidence = claim.get('confidence', 'medium')
    claim['confidence'] = confidence
    claim['updated_at'] = datetime.now().isoformat()
    if reason:
        claim['limitations'] = f"{claim.get('limitations', '')} [confidence {old_confidence}->{confidence}: {reason}]".strip()
    ledger['metadata']['updated_at'] = datetime.now().isoformat()
    return True


def find_claims_by_type(ledger: dict, claim_type: str) -> list[dict]:
    return [c for c in ledger['claims'].values() if c.get('claim_type') == claim_type]


def find_claims_by_source(ledger: dict, source_id: str) -> list[dict]:
    results = []
    for c in ledger['claims'].values():
        if any(s.get('source_id') == source_id for s in c.get('support', [])):
            results.append(c)
    return results


def find_ungrounded_claims(ledger: dict) -> list[dict]:
    return [c for c in ledger['claims'].values() if not c.get('support')]


def find_low_confidence_claims(ledger: dict) -> list[dict]:
    return [c for c in ledger['claims'].values() if c.get('confidence') == 'low']


def validate_ledger(ledger: dict) -> dict:
    checks = {
        'total_claims': len(ledger.get('claims', {})),
        'ungrounded_claims': 0,
        'low_confidence_claims': 0,
        'claims_without_type': 0,
        'claims_with_counter_evidence': 0,
        'type_distribution': {},
        'issues': [],
    }

    for cid, claim in ledger.get('claims', {}).items():
        if not claim.get('support'):
            checks['ungrounded_claims'] += 1
            checks['issues'].append(f"Claim {cid} has no supporting evidence")

        if claim.get('confidence') == 'low':
            checks['low_confidence_claims'] += 1

        ct = claim.get('claim_type', '')
        if not ct:
            checks['claims_without_type'] += 1
        else:
            checks['type_distribution'][ct] = checks['type_distribution'].get(ct, 0) + 1

        if claim.get('counter_evidence'):
            checks['claims_with_counter_evidence'] += 1

    status = 'pass'
    if checks['ungrounded_claims'] > 0:
        status = 'warn'
    if checks['ungrounded_claims'] > checks['total_claims'] * 0.3:
        status = 'fail'

    checks['status'] = status
    return checks


def save_ledger(ledger: dict, path: str) -> str:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding='utf-8')
    return str(p)


def load_ledger(path: str) -> dict:
    p = Path(path)
    if p.exists():
        return json.loads(p.read_text(encoding='utf-8'))
    return create_ledger()


def export_claims_markdown(ledger: dict) -> str:
    lines = ["# Evidence Ledger\n"]
    for cid, claim in ledger.get('claims', {}).items():
        lines.append(f"## {cid}")
        lines.append(f"**Claim**: {claim['claim']}")
        lines.append(f"**Type**: {claim.get('claim_type', 'unknown')}")
        lines.append(f"**Confidence**: {claim.get('confidence', 'unknown')}")
        if claim.get('support'):
            lines.append("\n**Supporting Evidence**:")
            for s in claim['support']:
                lines.append(f"  - [{s.get('source_type', '?')}] {s.get('source_id', '?')} (weight: {s.get('weight', '?')})")
                if s.get('paraphrase'):
                    lines.append(f"    > {s['paraphrase']}")
        if claim.get('counter_evidence'):
            lines.append("\n**Counter Evidence**:")
            for ce in claim['counter_evidence']:
                lines.append(f"  - [{ce.get('source_type', '?')}] {ce.get('source_id', '?')}")
        if claim.get('limitations'):
            lines.append(f"\n**Limitations**: {claim['limitations']}")
        lines.append("")
    return '\n'.join(lines)
