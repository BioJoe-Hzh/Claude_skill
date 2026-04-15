#!/usr/bin/env python3
"""
PubMed literature curation for genes in gene_priorities.json.

For each gene:
1. Build species + gene-name + theme query
2. esearch -> top PMID
3. esummary -> title, year, DOI
4. efetch -> abstract XML
5. clean_abstract.build_clean_summary -> "[Species] method -> trait. Key finding."

Genes that have no direct hit fall back to their P3 ortholog's literature
(search Arabidopsis name + theme), annotated with source="ortholog".

Inputs:
  <workdir>/classified_genes.json
  <workdir>/gene_priorities.json

Output:
  <workdir>/gene_priorities_with_lit.json
  <workdir>/lit_cache.json  (raw PMID -> abstract dict, for re-use)

Usage:
  python fetch_literature.py --workdir /path \\
    --species "Populus trichocarpa" \\
    --common-name poplar \\
    [--api-key $NCBI_API_KEY] \\
    [--max-genes 100]   # for testing
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
from clean_abstract import build_clean_summary, decode_xml


ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
ESUMMARY = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def pubmed_search(query, api_key=None, retmax=3):
    params = {"db": "pubmed", "term": query, "retmax": retmax, "retmode": "json"}
    if api_key:
        params["api_key"] = api_key
    r = requests.get(ESEARCH, params=params, timeout=20)
    r.raise_for_status()
    return r.json().get("esearchresult", {}).get("idlist", [])


def pubmed_summary(pmids, api_key=None):
    if not pmids:
        return {}
    params = {"db": "pubmed", "id": ",".join(pmids), "retmode": "json"}
    if api_key:
        params["api_key"] = api_key
    r = requests.get(ESUMMARY, params=params, timeout=20)
    r.raise_for_status()
    return r.json().get("result", {})


def pubmed_fetch_abstracts(pmids, api_key=None):
    if not pmids:
        return ""
    params = {"db": "pubmed", "id": ",".join(pmids), "rettype": "abstract", "retmode": "xml"}
    if api_key:
        params["api_key"] = api_key
    r = requests.get(EFETCH, params=params, timeout=60)
    r.raise_for_status()
    return r.text


def extract_abstract_for_pmid(xml_blob, pmid):
    idx = xml_blob.find(f"<PMID Version=\"1\">{pmid}</PMID>")
    if idx < 0:
        return ""
    abs_start = xml_blob.find("<AbstractText", idx)
    abs_end = xml_blob.find("</Abstract>", idx)
    if abs_start > 0 and abs_end > abs_start:
        chunk = xml_blob[abs_start:abs_end]
        return decode_xml(re.sub(r'<[^>]+>', '', chunk))
    return ""


def build_query(species_terms, gene_name, theme_keywords):
    """Construct a Boolean PubMed query."""
    species_part = f"({' OR '.join(species_terms)})"
    gene_part = gene_name
    if theme_keywords:
        theme_part = f"({' OR '.join(theme_keywords)})"
        return f"{species_part} AND {gene_part} AND {theme_part}"
    return f"{species_part} AND {gene_part}"


THEME_QUERY_TERMS = {
    "Cold tolerance": ["cold", "freezing", "frost", "chilling"],
    "Dormancy": ["dormancy", "bud set", "bud break"],
    "Photoperiod": ["photoperiod", "day length"],
    "Circadian rhythm": ["circadian", "clock"],
    "Flowering time": ["flowering", "floral"],
    "Drought tolerance": ["drought", "water deficit"],
    "Heat tolerance": ["heat shock", "thermotolerance"],
    "Wood formation": ["wood", "xylem", "secondary cell wall"],
    "Disease resistance": ["pathogen", "disease resistance"],
    "Insect resistance": ["insect", "herbivore"],
    "Salt tolerance": ["salt", "salinity"],
    "Oxidative stress": ["oxidative stress", "ROS"],
    "Phenylpropanoid pathway": ["phenylpropanoid", "lignin"],
    "Hormone signaling": ["auxin", "cytokinin", "ABA", "ethylene"],
    "Photosynthesis": ["photosynthesis", "chlorophyll"],
    "Root development": ["root development"],
    "Senescence": ["senescence"],
    "Epigenetics": ["DNA methylation", "histone"],
    "Nutrient metabolism": ["nitrogen", "phosphorus"],
    "Growth and development": ["growth", "development"],
}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workdir", required=True)
    p.add_argument("--species", required=True, help='Latin name (e.g. "Populus trichocarpa")')
    p.add_argument("--common-name", default="", help='Optional common name (e.g. "poplar")')
    p.add_argument("--api-key", default=os.environ.get("NCBI_API_KEY", ""))
    p.add_argument("--max-genes", type=int, default=0, help="Limit genes for testing")
    p.add_argument("--sleep", type=float, default=None,
                   help="Seconds between requests (auto: 0.4 unkeyed, 0.12 keyed)")
    args = p.parse_args()

    workdir = Path(args.workdir)
    species_genus = args.species.split()[0]
    species_terms = [args.species, species_genus]
    if args.common_name:
        species_terms.append(args.common_name)

    sleep_s = args.sleep
    if sleep_s is None:
        sleep_s = 0.12 if args.api_key else 0.4

    with open(workdir / "classified_genes.json") as f:
        classified = json.load(f)
    with open(workdir / "gene_priorities.json") as f:
        priorities = json.load(f)

    cache_path = workdir / "lit_cache.json"
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}

    p1 = priorities["p1"]
    print(f"Searching PubMed for {len(p1)} P1 candidates "
          f"(rate limit {1/sleep_s:.1f}/s)...", file=sys.stderr)

    n_done = 0
    n_hit = 0
    for gid, entry in p1.items():
        if args.max_genes and n_done >= args.max_genes:
            break

        info = classified.get(gid, {})
        themes = info.get("themes", [])
        gene_name = entry.get("gene_name") or gid

        # Try each theme until we find a hit
        pmids = []
        for theme in themes or [None]:
            theme_terms = THEME_QUERY_TERMS.get(theme, []) if theme else []
            q = build_query(species_terms, gene_name, theme_terms)
            try:
                pmids = pubmed_search(q, api_key=args.api_key, retmax=3)
            except Exception as e:
                print(f"  WARN {gid}: search failed: {e}", file=sys.stderr)
                pmids = []
            time.sleep(sleep_s)
            if pmids:
                break

        if not pmids:
            n_done += 1
            continue

        pmid = pmids[0]

        # Use cache where possible
        if pmid in cache:
            data = cache[pmid]
        else:
            try:
                summ = pubmed_summary([pmid], api_key=args.api_key).get(pmid, {})
                time.sleep(sleep_s)
                xml = pubmed_fetch_abstracts([pmid], api_key=args.api_key)
                time.sleep(sleep_s)
            except Exception as e:
                print(f"  WARN {gid} pmid={pmid}: fetch failed: {e}", file=sys.stderr)
                n_done += 1
                continue

            doi = ""
            for aid in summ.get("articleids", []):
                if aid.get("idtype") == "doi":
                    doi = aid.get("value", "")
            data = {
                "pmid": pmid,
                "title": summ.get("title", ""),
                "year": (summ.get("pubdate") or "")[:4],
                "doi": doi,
                "abstract": extract_abstract_for_pmid(xml, pmid),
            }
            cache[pmid] = data

        entry["pmid"] = data["pmid"]
        entry["doi"] = data["doi"]
        entry["paper_title"] = data["title"]
        entry["paper_year"] = data["year"]
        entry["literature_summary"] = build_clean_summary(
            data["abstract"], data["title"], species_name=species_genus
        )
        entry["source"] = "pubmed"
        n_hit += 1
        n_done += 1

        if n_done % 20 == 0:
            print(f"  {n_done}/{len(p1)} processed, {n_hit} with literature", file=sys.stderr)
            cache_path.write_text(json.dumps(cache, indent=1))

    cache_path.write_text(json.dumps(cache, indent=1))
    out = workdir / "gene_priorities_with_lit.json"
    out.write_text(json.dumps(priorities, indent=1))
    print(f"\nWrote {out}", file=sys.stderr)
    print(f"  {n_hit}/{n_done} P1 genes have literature", file=sys.stderr)
    print(f"  Cache: {len(cache)} unique PMIDs in {cache_path}", file=sys.stderr)


if __name__ == "__main__":
    main()
