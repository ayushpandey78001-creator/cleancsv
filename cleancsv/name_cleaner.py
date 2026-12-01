"""Fuzzy name clustering and spelling variation canonicalization."""

from __future__ import annotations

from collections import Counter
from difflib import SequenceMatcher
import re
from typing import Dict, List, Tuple

from .models import ChangeRecord, CleaningConfig

try:
    from rapidfuzz import fuzz as rf_fuzz
except ImportError:  # pragma: no cover
    rf_fuzz = None


def _normalize_whitespace_and_case(name: str, normalize_case: bool = True) -> str:
    cleaned = re.sub(r"\s+", " ", str(name).strip())
    if normalize_case and cleaned:
        # Smart title case preserving initials like "A. K. Verma"
        cleaned = " ".join(
            part.capitalize() if not part.isupper() or len(part) > 2 else part.title()
            for part in cleaned.split(" ")
        )
    return cleaned


def compute_name_similarity(a: str, b: str) -> float:
    """Compute 0-100 similarity score using RapidFuzz (or pure-Python fallback)."""
    a_low = a.lower().strip()
    b_low = b.lower().strip()
    if a_low == b_low:
        return 100.0

    if rf_fuzz is not None:
        r1 = rf_fuzz.ratio(a_low, b_low)
        r2 = rf_fuzz.token_sort_ratio(a_low, b_low)
        return float(max(r1, r2))

    # Pure-Python fallback: max of SequenceMatcher ratio and token-sorted ratio
    r1 = SequenceMatcher(None, a_low, b_low).ratio() * 100.0
    a_sorted = " ".join(sorted(a_low.split()))
    b_sorted = " ".join(sorted(b_low.split()))
    r2 = SequenceMatcher(None, a_sorted, b_sorted).ratio() * 100.0
    return float(max(r1, r2))


def _are_compatible_names(a: str, b: str, threshold: int) -> Tuple[bool, float]:
    """Prevent false-positive merges on very short names or different surnames."""
    a_tokens = a.lower().split()
    b_tokens = b.lower().split()
    if not a_tokens or not b_tokens:
        return False, 0.0

    score = compute_name_similarity(a, b)
    if score < threshold:
        return False, score

    # Guardrail: if both have 2+ tokens and neither first nor last token is similar, avoid merging
    if len(a_tokens) >= 2 and len(b_tokens) >= 2:
        first_sim = compute_name_similarity(a_tokens[0], b_tokens[0])
        last_sim = compute_name_similarity(a_tokens[-1], b_tokens[-1])
        # Also allow swapped first/last name ("Sharma Rahul" vs "Rahul Sharma")
        swap_sim = min(
            compute_name_similarity(a_tokens[0], b_tokens[-1]),
            compute_name_similarity(a_tokens[-1], b_tokens[0]),
        )
        if max(min(first_sim, last_sim), swap_sim) < 65.0:
            return False, score

    return True, score


def cluster_names(
    values: List[str],
    threshold: int = 86,
    normalize_case: bool = True,
    overrides: Dict[str, str] | None = None,
) -> Tuple[Dict[str, str], Dict[str, List[str]], Dict[str, float]]:
    """Cluster spelling variations and pick a canonical name per cluster.

    Returns:
        mapping: {normalized_variant: canonical_name}
        clusters: {canonical_name: [list of distinct normalized variants]}
        scores: {normalized_variant: similarity_score_to_canonical}
    """
    overrides = overrides or {}
    norm_values = [
        _normalize_whitespace_and_case(v, normalize_case=normalize_case)
        for v in values
        if str(v).strip() != ""
    ]
    if not norm_values:
        return {}, {}, {}

    freq = Counter(norm_values)
    # Sort unique names by frequency desc, then length desc (prefer fuller spelling on ties)
    unique_names = sorted(freq.keys(), key=lambda x: (-freq[x], -len(x), x))

    cluster_groups: List[List[str]] = []
    for name in unique_names:
        placed = False
        for group in cluster_groups:
            rep = group[0]
            ok, _ = _are_compatible_names(name, rep, threshold)
            if ok:
                group.append(name)
                placed = True
                break
        if not placed:
            cluster_groups.append([name])

    mapping: Dict[str, str] = {}
    clusters: Dict[str, List[str]] = {}
    scores: Dict[str, float] = {}

    for group in cluster_groups:
        # Canonical is the most frequent (or longest on tie) spelling
        canonical = group[0]
        # Check if user overrode canonical for any member of this cluster
        for member in group:
            if member in overrides and overrides[member].strip():
                canonical = overrides[member].strip()
                break
        clusters[canonical] = group
        for member in group:
            mapping[member] = canonical
            scores[member] = round(compute_name_similarity(member, canonical) / 100.0, 3)

    return mapping, clusters, scores


def clean_name_column(
    raw_values: List[str],
    row_indices: List[int],
    column: str,
    config: CleaningConfig,
) -> Tuple[List[str], List[ChangeRecord], Dict[str, List[str]]]:
    """Normalize casing/spacing and canonicalize fuzzy spelling variations in a name column."""
    mapping, clusters, scores = cluster_names(
        raw_values,
        threshold=config.name_similarity_threshold,
        normalize_case=config.normalize_name_case,
        overrides=config.name_overrides,
    )

    cleaned_values: List[str] = []
    changes: List[ChangeRecord] = []

    for raw, r_idx in zip(raw_values, row_indices):
        s = str(raw).strip()
        if s == "" or s.lower() in config.null_markers:
            cleaned_values.append("")
            continue

        norm = _normalize_whitespace_and_case(s, normalize_case=config.normalize_name_case)
        canonical = mapping.get(norm, norm)
        cleaned_values.append(canonical)

        if canonical != raw:
            if canonical != norm:
                rule = "fuzzy_name_canonicalized"
                conf = scores.get(norm, 0.9)
                note = f"Matched spelling variation '{raw}' to canonical name '{canonical}' ({int(conf * 100)}% similarity)."
            else:
                rule = "name_case_whitespace_normalized"
                conf = 1.0
                note = "Normalized capitalization and extra whitespace."

            changes.append(
                ChangeRecord(
                    row_index=r_idx,
                    column=column,
                    original_value=raw,
                    cleaned_value=canonical,
                    category="name",
                    rule=rule,
                    status="cleaned",
                    confidence=conf,
                    note=note,
                )
            )

    # Keep only multi-variant clusters for review UI, or all clusters with >= 2 variants
    multi_clusters = {k: v for k, v in clusters.items() if len(v) > 1}
    return cleaned_values, changes, multi_clusters
