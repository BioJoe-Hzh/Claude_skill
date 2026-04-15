#!/usr/bin/env python3
"""
Prioritize genes into P1 / P2 / P3 tiers based on which species have
characterized literature for them (directly or via orthologs).

P1 = genes with species-specific literature (target species)
P2 = genes with literature in user-specified "reference" species (e.g. woody plants)
P3 = genes with literature in the default fallback species (e.g. Arabidopsis)

Inputs:
  <workdir>/classified_genes.json         (from parse_plaza.py)
  <workdir>/genefamily_data.ORTHOFAM.csv.gz  (for P2/P3 ortholog lookup)

Output:
  <workdir>/gene_priorities.json  with {"p1": {...}, "p2": {...}, "p3": {...}}

Each entry: {
  "gene_name": "CBF3",
  "source": "gene_family" | "potri_id_in_paper" | "curated" | "ortholog",
  "ortholog_source_gene": "AT1G23450" (for P2/P3),
  "pmid": "", "doi": "", "paper_title": "", "paper_year": "",
}

Usage:
  python prioritize_genes.py --workdir /path \\
    --species-code ptr \\
    --p2-species egr vvi mdo \\
    --p3-species ath
"""

import argparse
import csv
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path


def load_families(of_path):
    """Return {gf_id: {species: [genes]}} and {gene: gf_id}."""
    families = defaultdict(lambda: defaultdict(list))
    gene_to_gf = {}
    with gzip.open(of_path, "rt") as f:
        reader = csv.reader(f, delimiter=";")
        header = None
        for row in reader:
            if not row:
                continue
            if row[0].startswith("#"):
                header = [h.lstrip("#") for h in row]
                continue
            d = dict(zip(header, row))
            gf, sp, gid = d.get("gf_id"), d.get("species"), d.get("gene_id")
            if gf and sp and gid:
                families[gf][sp].append(gid)
                gene_to_gf[gid] = gf
    return families, gene_to_gf


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workdir", required=True)
    p.add_argument("--species-code", required=True, help="Target species (e.g., ptr)")
    p.add_argument("--p2-species", nargs="*", default=[],
                   help="Space-separated species codes for P2 tier (e.g., egr vvi mdo)")
    p.add_argument("--p3-species", nargs="*", default=["ath"],
                   help="Species codes for P3 tier (default: ath)")
    p.add_argument("--themes-only", action="store_true",
                   help="Restrict P1/P2/P3 to genes with ≥1 theme match")
    args = p.parse_args()

    workdir = Path(args.workdir)
    spp = args.species_code

    with open(workdir / "classified_genes.json") as f:
        classified = json.load(f)

    of_file = workdir / "genefamily_data.ORTHOFAM.csv.gz"
    print(f"Loading gene families from {of_file}...", file=sys.stderr)
    families, gene_to_gf = load_families(of_file)

    # Build reverse: for each target-species gene, what are its orthologs?
    # For each gene family, collect members by species
    p1, p2, p3 = {}, {}, {}

    for gid, info in classified.items():
        if args.themes_only and not info.get("themes"):
            continue

        gf = gene_to_gf.get(gid) or gene_to_gf.get(info.get("accession", ""))
        gene_name = gid  # Placeholder — real name comes from literature step

        entry = {
            "gene_name": gene_name,
            "source": "gene_family",
            "pmid": "",
            "doi": "",
            "paper_title": "",
            "paper_year": "",
            "literature_summary": "",
        }

        # Every annotated gene is at least P3-candidate (via any ortholog)
        # The distinction is made later by literature availability.
        # Here we split by which species the orthologs belong to.
        if gf:
            members = families[gf]
            has_p2 = any(sp in members for sp in args.p2_species)
            has_p3 = any(sp in members for sp in args.p3_species)
            if has_p2:
                entry["source"] = "gene_family"
                p2[gid] = entry.copy()
            elif has_p3:
                p3[gid] = entry.copy()
        # P1 is assigned in the literature step (a gene moves P2->P1 if target-species literature exists)
        p1_candidate = entry.copy()
        p1_candidate["source"] = "candidate"
        p1[gid] = p1_candidate

    out = {"p1": p1, "p2": p2, "p3": p3}
    out_path = workdir / "gene_priorities.json"
    with open(out_path, "w") as f:
        json.dump(out, f, indent=1)

    print(f"Wrote {out_path}", file=sys.stderr)
    print(f"  P1 candidates: {len(p1)}", file=sys.stderr)
    print(f"  P2 (ortholog in {args.p2_species}): {len(p2)}", file=sys.stderr)
    print(f"  P3 (ortholog in {args.p3_species}): {len(p3)}", file=sys.stderr)
    print("\nNext: run fetch_literature.py to populate PMIDs and summaries.", file=sys.stderr)


if __name__ == "__main__":
    main()
