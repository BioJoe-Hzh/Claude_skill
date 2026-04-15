#!/usr/bin/env python3
"""
HTML-entity cleaning and key-finding sentence extraction for PubMed abstracts.

These functions encode subtle fixes developed over many iterations:
- html.unescape + regex for numeric XML entities (&#x3b2; -> β, &#xa0; -> space)
- Sentence scoring by result-verb patterns vs background patterns
- Truncation at sentence boundary (never mid-sentence, never "...")

Used by fetch_literature.py. Can also be imported standalone.
"""

import re
import html


def decode_xml(text: str) -> str:
    """Decode HTML/XML entities and normalize whitespace."""
    if not text:
        return ""
    text = html.unescape(text)
    text = re.sub(r'&#x([0-9a-fA-F]+);', lambda m: chr(int(m.group(1), 16)), text)
    text = re.sub(r'&#(\d+);', lambda m: chr(int(m.group(1))), text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


RESULT_PATTERNS = [
    (r'(?:we|our\s+results?)\s+(?:show|demonstrate|reveal|found|discover|report)', 10),
    (r'(?:these|the|this)\s+(?:results?|findings?|data)\s+(?:show|suggest|indicate|demonstrate|reveal)', 10),
    (r'(?:enhanced|increased|reduced|decreased|improved|promoted|inhibited|suppressed)\s+\w+\s+(?:tolerance|resistance|growth|expression|activity)', 8),
    (r'plays?\s+(?:a\s+)?(?:key|crucial|critical|important|essential|central)\s+role', 7),
    (r'(?:is|are|was|were)\s+(?:required|essential|necessary|sufficient)\s+for', 7),
    (r'(?:positively|negatively)\s+regulat\w+', 6),
    (r'(?:directly|physically)\s+(?:interact|bind|target|activat)', 6),
    (r'(?:confer|led\s+to|resulted?\s+in)\s+\w+\s+(?:tolerance|resistance)', 8),
    (r'(?:transgenic|overexpress\w+)\s+\w+\s+(?:showed?|exhibited?|displayed?)', 7),
    (r'(?:knockout|knock-out|loss.of.function)\s+\w+\s+(?:showed?|resulted?|led)', 7),
]

BACKGROUND_PATTERNS = [
    r'^(?:plants?|trees?|poplar|populus|rice|oryza|diatoms?)\s+(?:are|is|have|has)\s+(?:important|widely|major)',
    r'^(?:in\s+(?:recent|the\s+past))',
    r'^(?:however|although|meanwhile|furthermore|moreover|in\s+addition)',
    r'^(?:the\s+(?:purpose|goal|aim|objective)\s+of\s+(?:this|the))',
    r'(?:remains?\s+(?:unclear|unknown|poorly))',
    r'(?:little\s+is\s+known)',
]


def extract_key_finding(abstract: str, title: str = "", gene_id_pattern: str = r'[A-Z][a-z]+\d*\.\d+G\d+') -> str:
    """Extract the single most informative sentence from an abstract.

    Args:
        abstract: The raw abstract text (may contain HTML entities)
        title: The paper title (used for additional context)
        gene_id_pattern: Regex for species-specific gene IDs (bonus scoring)

    Returns:
        A cleaned key-finding sentence, up to ~400 chars, ending with a period.
        Empty string if no suitable sentence found.
    """
    if not abstract:
        return ""

    abstract = decode_xml(abstract)
    sentences = re.split(r'(?<=[.!?])\s+', abstract)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 40]

    scored = []
    for sent in sentences:
        sent_lower = sent.lower()

        # Skip background sentences
        if any(re.search(bp, sent_lower) for bp in BACKGROUND_PATTERNS):
            continue

        score = 0
        for pattern, pts in RESULT_PATTERNS:
            if re.search(pattern, sent_lower):
                score += pts

        # Species-specific gene ID bonus
        if re.search(gene_id_pattern, sent):
            score += 3
        # Classical gene family name bonus
        if re.search(r'(?:CBF|DREB|ICE|FT|CO|LHY|GI|WRKY|MYB|NAC|CesA|HSP)\d?', sent):
            score += 2

        scored.append((score, sent))

    scored.sort(key=lambda x: -x[0])

    if scored and scored[0][0] > 0:
        best = scored[0][1]
        return _truncate_at_sentence(best, 400)

    # Fallback: last sentence (often the conclusion)
    if sentences:
        return _truncate_at_sentence(sentences[-1], 300)

    return ""


def _truncate_at_sentence(text: str, max_len: int) -> str:
    """Truncate text at the nearest sentence boundary before max_len.
    Never emits '...' — either cuts cleanly at a period/comma, or appends '.'.
    """
    text = text.strip()
    if len(text) <= max_len:
        return text if text.endswith(('.', '!', '?')) else text + '.'

    cutoff = text.rfind('.', 0, max_len)
    if cutoff > max_len // 3:
        return text[:cutoff + 1]

    cutoff = text.rfind(',', 0, max_len)
    if cutoff > max_len // 3:
        return text[:cutoff + 1].rstrip(',') + '.'

    return text[:max_len].rstrip() + '.'


def build_clean_summary(abstract: str, title: str, species_name: str = "",
                        method_hints=None, trait_hints=None) -> str:
    """Build a clean summary: '[Species] method -> trait. Key finding.'

    Args:
        abstract, title: Raw PubMed text
        species_name: Capitalized (e.g., "Populus")
        method_hints: Optional list of (regex, label) for detected methods
        trait_hints: Optional list of (regex, label) for detected traits

    Returns:
        Formatted summary string.
    """
    if not abstract:
        return ""

    abstract = decode_xml(abstract)
    title = decode_xml(title)
    combined = (abstract + " " + title).lower()

    methods = method_hints or DEFAULT_METHOD_HINTS
    traits = trait_hints or DEFAULT_TRAIT_HINTS

    detected_methods = [name for patt, name in methods if re.search(patt, combined)]
    detected_traits = [name for patt, name in traits if re.search(patt, combined)]

    finding = extract_key_finding(abstract, title)

    parts = []
    header = []
    if species_name:
        header.append(f"[{species_name}]")
    if detected_methods:
        header.append(", ".join(detected_methods[:3]))
    if detected_traits:
        header.append("-> " + ", ".join(detected_traits[:2]))
    if header:
        parts.append(" ".join(header) + ".")
    if finding:
        parts.append(finding)

    result = " ".join(parts)
    result = decode_xml(result)
    result = re.sub(r'<[^>]+>', '', result)
    return result


DEFAULT_METHOD_HINTS = [
    (r'overexpress\w*|ectopic\s+express', "overexpression"),
    (r'rnai|knockdown|gene\s+silencing', "RNAi"),
    (r'crispr|cas9|genome\s+edit', "CRISPR"),
    (r'knockout|knock-out|t-dna\s+insert|loss.of.function\s+mutant', "knockout"),
    (r'transgenic\s+(?:plant|line|tree|poplar|rice|arabidopsis)', "transgenic"),
    (r'qtl\b', "QTL"),
    (r'gwas|genome.wide\s+association', "GWAS"),
    (r'rna.seq|transcriptom', "RNA-seq"),
    (r'chip.(?:seq|pcr)', "ChIP"),
    (r'yeast\s+(?:two|2).hybrid|co.immunoprecipitat|bimolecular\s+fluorescence', "protein interaction"),
]

DEFAULT_TRAIT_HINTS = [
    (r'freezing\s+toleran|cold\s+toleran|frost\s+resistan', "freezing tolerance"),
    (r'cold\s+acclimati|cold\s+(?:response|stress)', "cold response"),
    (r'drought\s+toleran|water\s+deficit', "drought tolerance"),
    (r'salt\s+toleran|salinity', "salt tolerance"),
    (r'heat\s+toleran|thermotoler', "heat tolerance"),
    (r'disease\s+resistan|pathogen\s+resistan', "disease resistance"),
    (r'flowering\s+time|floral\s+transition', "flowering time"),
    (r'dormancy|bud\s+(?:set|burst|break)', "dormancy"),
    (r'wood\s+form|xylem\s+(?:develop|different)|secondary\s+(?:cell\s+wall|growth)', "wood formation"),
    (r'lignin\s+(?:content|biosyn|compos)', "lignin"),
    (r'biomass|plant\s+height|growth\s+rate', "growth"),
    (r'photoperiod|day\s*length', "photoperiod"),
    (r'circadian|diurnal', "circadian rhythm"),
    (r'stomatal', "stomatal regulation"),
]


if __name__ == "__main__":
    # Self-test
    sample = (
        "Plants are widely distributed. In recent years, cold tolerance has gained attention. "
        "We show that overexpression of CBF3 in transgenic Populus enhanced freezing tolerance "
        "by 4\u00b0C and upregulated downstream COR genes. These results indicate a key role "
        "in cold acclimation."
    )
    print(build_clean_summary(sample, "", species_name="Populus"))
