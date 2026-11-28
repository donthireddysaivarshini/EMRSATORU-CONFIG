"""vsms_scoring.py - Centralized scoring configuration and calculation for VSMS.

Authoritative reference: VINELAND SOCIAL MATURITY SCALE (Indian adaptation / Malin 1965).
Preserves item numbering 1-89 across 13 age ranges with configured multipliers.
"""

from typing import Dict, Any, List, Optional, Union
import math

# ==============================================================================
# Central Authoritative Age-Range Configuration (Single Source of Truth)
# ==============================================================================

VSMS_AGE_RANGES = [
    {
        'id': 'y0_1',
        'label': '0–1 year',
        'start_item': 1,
        'end_item': 17,
        'multiplier': 0.7,
        'expected_item_count': 17,
    },
    {
        'id': 'y1_2',
        'label': '1–2 years',
        'start_item': 18,
        'end_item': 34,
        'multiplier': 0.7,
        'expected_item_count': 17,
    },
    {
        'id': 'y2_3',
        'label': '2–3 years',
        'start_item': 35,
        'end_item': 44,
        'multiplier': 1.2,
        'expected_item_count': 10,
    },
    {
        'id': 'y3_4',
        'label': '3–4 years',
        'start_item': 45,
        'end_item': 50,
        'multiplier': 2.0,
        'expected_item_count': 6,
    },
    {
        'id': 'y4_5',
        'label': '4–5 years',
        'start_item': 51,
        'end_item': 56,
        'multiplier': 2.0,
        'expected_item_count': 6,
    },
    {
        'id': 'y5_6',
        'label': '5–6 years',
        'start_item': 57,
        'end_item': 61,
        'multiplier': 2.4,
        'expected_item_count': 5,
    },
    {
        'id': 'y6_7',
        'label': '6–7 years',
        'start_item': 62,
        'end_item': 65,
        'multiplier': 3.0,
        'expected_item_count': 4,
    },
    {
        'id': 'y7_8',
        'label': '7–8 years',
        'start_item': 66,
        'end_item': 70,
        'multiplier': 2.4,
        'expected_item_count': 5,
    },
    {
        'id': 'y8_9',
        'label': '8–9 years',
        'start_item': 71,
        'end_item': 74,
        'multiplier': 3.0,
        'expected_item_count': 4,
    },
    {
        'id': 'y9_10',
        'label': '9–10 years',
        'start_item': 75,
        'end_item': 77,
        'multiplier': 4.0,
        'expected_item_count': 3,
    },
    {
        'id': 'y10_11',
        'label': '10–11 years',
        'start_item': 78,
        'end_item': 81,
        'multiplier': 3.0,
        'expected_item_count': 4,
    },
    {
        'id': 'y11_12',
        'label': '11–12 years',
        'start_item': 82,
        'end_item': 84,
        'multiplier': 4.0,
        'expected_item_count': 3,
    },
    {
        'id': 'y12_15',
        'label': '12–15 years',
        'start_item': 85,
        'end_item': 89,
        'multiplier': 2.5,
        'expected_item_count': 5,
    },
]

# Quick lookup mapping item_number -> age_range
ITEM_TO_RANGE_MAP: Dict[int, Dict[str, Any]] = {}
for r in VSMS_AGE_RANGES:
    for num in range(r['start_item'], r['end_item'] + 1):
        if num in ITEM_TO_RANGE_MAP:
            raise ValueError(f"Duplicate mapping detected for VSMS item {num}")
        ITEM_TO_RANGE_MAP[num] = r

# Verify 1-89 coverage
assert len(ITEM_TO_RANGE_MAP) == 89, f"Expected 89 items mapped, got {len(ITEM_TO_RANGE_MAP)}"
assert set(ITEM_TO_RANGE_MAP.keys()) == set(range(1, 90)), "Items 1-89 not fully covered"


# ==============================================================================
# Reusable Deterministic Scoring Function
# ==============================================================================

def normalize_response(val: Any) -> Optional[str]:
    """Normalize input value to 'yes', 'no', 'not_assessed', or None."""
    if val is None:
        return None
    s = str(val).strip().lower()
    if s in ('yes', 'y', '1', 'true', 'pass', 'p'):
        return 'yes'
    if s in ('no', 'n', '0', 'false', 'fail', 'f'):
        return 'no'
    if s in ('not_assessed', 'na', 'not assessed', 'unassessed'):
        return 'not_assessed'
    if s == '':
        return None
    return 'invalid'


def calculate_vsms_scores(responses: Union[Dict[Any, Any], List[Any]]) -> Dict[str, Any]:
    """
    Calculate VSMS scores deterministically from item responses.

    Args:
        responses: Either a dict mapping item numbers/keys (1, 'item_1') to values,
                   or a list of response values indexed from 0 (item 1 = responses[0]).

    Returns:
        Structured calculation result:
        - range_scores: list of dicts with details per age range
        - total_social_age: sum of all range scores (decimal float)
        - total_yes_count: total qualifying yes responses
        - total_no_count: total qualifying no responses
        - total_not_assessed_count: total not assessed items
        - total_unanswered_count: total unanswered items
        - is_complete: bool (true only if no not_assessed and no unanswered among evaluated items)
        - status: 'complete' | 'incomplete'
    """
    # Normalize responses into {item_num (1..89): normalized_val}
    norm_map: Dict[int, Optional[str]] = {}
    if isinstance(responses, list):
        for idx, val in enumerate(responses, start=1):
            if idx <= 89:
                norm_map[idx] = normalize_response(val)
    elif isinstance(responses, dict):
        for k, val in responses.items():
            item_num: Optional[int] = None
            if isinstance(k, int):
                item_num = k
            elif isinstance(k, str):
                if k.isdigit():
                    item_num = int(k)
                elif k.startswith('item_'):
                    part = k[len('item_'):]
                    if part.isdigit():
                        item_num = int(part)
            if item_num is not None and 1 <= item_num <= 89:
                norm_map[item_num] = normalize_response(val)

    range_results = []
    total_social_age = 0.0
    total_yes = 0
    total_no = 0
    total_na = 0
    total_unanswered = 0

    for r in VSMS_AGE_RANGES:
        yes_count = 0
        no_count = 0
        na_count = 0
        unanswered_count = 0

        for item_num in range(r['start_item'], r['end_item'] + 1):
            val = norm_map.get(item_num)
            if val == 'yes':
                yes_count += 1
            elif val == 'no':
                no_count += 1
            elif val == 'not_assessed':
                na_count += 1
            else:
                unanswered_count += 1

        multiplier = r['multiplier']
        # Preserve exact decimal multiplication
        raw_score = yes_count * multiplier
        # Round to 4 decimal places to prevent IEEE binary floating point quirks
        range_score = round(raw_score, 4)

        total_social_age += range_score
        total_yes += yes_count
        total_no += no_count
        total_na += na_count
        total_unanswered += unanswered_count

        calc_str = f"{yes_count} \u00d7 {multiplier}" if multiplier != 2.0 else f"{yes_count} \u00d7 2.0"

        range_results.append({
            'id': r['id'],
            'label': r['label'],
            'start_item': r['start_item'],
            'end_item': r['end_item'],
            'item_count': r['expected_item_count'],
            'qualifying_yes_count': yes_count,
            'no_count': no_count,
            'not_assessed_count': na_count,
            'unanswered_count': unanswered_count,
            'multiplier': multiplier,
            'calculation': calc_str,
            'score': range_score,
        })

    # Clean total sum
    total_social_age = round(total_social_age, 4)

    is_complete = (total_na == 0 and total_unanswered == 0)
    status = 'complete' if is_complete else 'incomplete'

    return {
        'ranges': range_results,
        'total_social_age': total_social_age,
        'total_yes_items': total_yes,
        'total_no_items': total_no,
        'total_not_assessed_items': total_na,
        'total_unanswered_items': total_unanswered,
        'is_complete': is_complete,
        'status': status,
    }


def calculate_sq(social_age_months: float, chronological_age_months: float) -> Optional[float]:
    """Calculate raw Social Quotient: (SA / CA) * 100."""
    if chronological_age_months is None or chronological_age_months <= 0:
        return None
    return (social_age_months / chronological_age_months) * 100.0


def interpret_sq(sq_rounded: Optional[int], is_complete: bool = True) -> str:
    """Clinical SQ interpretation bands matching application conventions."""
    if sq_rounded is None:
        return 'Not interpretable (age = 0)'
    if not is_complete:
        return 'Incomplete'
    if sq_rounded >= 130:
        return 'Very Superior (Markedly Advanced)'
    if sq_rounded >= 120:
        return 'Superior'
    if sq_rounded >= 110:
        return 'High Average'
    if sq_rounded >= 90:
        return 'Average'
    if sq_rounded >= 80:
        return 'Low Average'
    if sq_rounded >= 70:
        return 'Borderline'
    return 'Social Developmental Delay'
