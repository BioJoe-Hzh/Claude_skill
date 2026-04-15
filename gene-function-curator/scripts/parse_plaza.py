#!/usr/bin/env python3
"""
Parse PLAZA 5.1 annotation files + GFF3 into a unified classified_genes.json.

Inputs (all in --workdir):
  <gff3>                         (path via --gff)
  go.<spp>.csv.gz                GO annotation
  interpro.<spp>.csv.gz          InterPro domains
  mapman.<spp>.csv.gz            MapMan pathway
  genefamily_data.ORTHOFAM.csv.gz  Orthology (whole-instance file)

Output:
  <workdir>/classified_genes.json

Usage:
  python parse_plaza.py --species-code ptr --workdir /path --gff foo.gff3.gz \\
    [--reference-species ath] [--themes-file ../references/themes.md]
"""

import argparse
import csv
import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path


# Default theme definitions — keyword substrings matched against description fields
DEFAULT_THEMES = [
    ("Cold tolerance", ["cold", "freezing", "frost", "chilling", "low temperature", "cbf", "dreb", "ice1"]),
    ("Dormancy", ["dormancy", "bud set", "bud break", "bud burst", "endodormancy"]),
    ("Photoperiod", ["photoperiod", "day length", "daylight"]),
    ("Circadian rhythm", ["circadian", "clock", "lhy", "cca1", "toc1", "gigantea"]),
    ("Flowering time", ["flowering", "floral transition", "flc", "soc1", "leafy", "apetala"]),
    ("Drought tolerance", ["drought", "water deficit", "osmotic stress", "dehydration"]),
    ("Heat tolerance", ["heat shock", "thermotoleran", "hsp", "hsf"]),
    ("Wood formation", ["wood", "xylem", "secondary cell wall", "cambium", "cellulose synth", "lignification"]),
    ("Disease resistance", ["pathogen", "disease", "immune", "nbs-lrr", "pathogenesis-related"]),
    ("Insect resistance", ["insect", "herbivore", "jasmonate defense", "terpene synthase"]),
    ("Salt tolerance", ["salt", "salinity", "sodium", "sos", "nhx"]),
    ("Oxidative stress", ["oxidative", "reactive oxygen", "superoxide", "catalase", "peroxidase"]),
    ("Phenylpropanoid pathway", ["phenylpropanoid", "lignin", "flavonoid", "chalcone"]),
    ("Hormone signaling", ["auxin", "cytokinin", "gibberellin", "ethylene", "brassinosteroid", "jasmonate", "salicylate", "abscisic"]),
    ("Photosynthesis", ["photosynthesis", "chlorophyll", "thylakoid", "photosystem", "rubisco"]),
    ("Root development", ["root hair", "lateral root", "gravitropism"]),
    ("Senescence", ["senescence", "aging", "chlorophyll degradation"]),
    ("Epigenetics", ["dna methylation", "histone", "chromatin remodel", "sirna"]),
    ("Nutrient metabolism", ["nitrogen", "phosphorus", "sulfate", "ammonium", "potassium transporter"]),
    ("Growth and development", ["cell division", "meristem", "leaf development"]),
]


def parse_gff3(gff_path):
    """Extract gene coordinates from GFF3. Returns {gene_id: (chrom, start, end, accession)}."""
    genes = {}
    with gzip.open(gff_path, "rt") as f:
        for line in f:
            if line.startswith("#"):
                continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 9 or parts[2] != "gene":
                continue
            attrs = dict(re.findall(r'(\w+)=([^;]+)', parts[8]))
            accession = attrs.get("ID", "") or attrs.get("Name", "")
            gene_id = accession.replace(".v4.1", "")  # Strip Phytozome v4.1 suffix
            genes[gene_id] = (parts[0], int(parts[3]), int(parts[4]), accession)
    return genes


def parse_plaza_csv(path, spp_filter=None):
    """Parse a PLAZA CSV (semicolon-separated, gzipped).
    Returns list of dict rows. If spp_filter set, only rows where species==spp_filter.
    """
    rows = []
    with gzip.open(path, "rt") as f:
        reader = csv.reader(f, delimiter=";")
        header = None
        for row in reader:
            if not row:
                continue
            if row[0].startswith("#"):
                header = [h.lstrip("#") for h in row]
                continue
            if not header:
                continue
            d = dict(zip(header, row))
            if spp_filter and d.get("species") != spp_filter:
                continue
            rows.append(d)
    return rows


def classify_themes(descriptions, themes):
    """Given a list of description strings, return list of matched theme names."""
    combined = " ".join(descriptions).lower()
    matched = []
    for name, keywords in themes:
        if any(kw in combined for kw in keywords):
            matched.append(name)
    return matched


def main():
    p = argparse.ArgumentParser(description="Parse PLAZA 5.1 annotations -> classified_genes.json")
    p.add_argument("--species-code", required=True, help="PLAZA species code (e.g., ptr, ath, osa)")
    p.add_argument("--workdir", required=True, help="Directory containing all input files")
    p.add_argument("--gff", required=True, help="GFF3 filename (relative to workdir or absolute)")
    p.add_argument("--reference-species", default="ath",
                   help="Species code to use for ortholog lookup (default: ath=Arabidopsis)")
    p.add_argument("--output", default=None, help="Output JSON path (default: <workdir>/classified_genes.json)")
    args = p.parse_args()

    workdir = Path(args.workdir)
    spp = args.species_code
    ref_spp = args.reference_species

    gff_path = Path(args.gff)
    if not gff_path.is_absolute():
        gff_path = workdir / args.gff

    out_path = Path(args.output) if args.output else workdir / "classified_genes.json"

    print(f"Parsing GFF3: {gff_path}", file=sys.stderr)
    genes = parse_gff3(gff_path)
    print(f"  {len(genes)} genes", file=sys.stderr)

    result = {}
    for gid, (chrom, start, end, accession) in genes.items():
        result[gid] = {
            "accession": accession,
            "chrom": chrom,
            "start": start,
            "end": end,
            "go_terms": [],
            "go_descriptions": [],
            "interpro": [],
            "mapman": [],
            "at_orthologs": [],
            "molecular_function": "",
            "biological_function": "",
            "themes": [],
        }

    # GO
    go_file = workdir / f"go.{spp}.csv.gz"
    if go_file.exists():
        print(f"Parsing GO: {go_file}", file=sys.stderr)
        bio_by_gene = defaultdict(list)
        mol_by_gene = defaultdict(list)
        for row in parse_plaza_csv(go_file, spp_filter=spp):
            gid = row.get("gene_id", "").replace(".v4.1", "")
            if gid not in result:
                continue
            desc = row.get("description", "").strip('"')
            result[gid]["go_terms"].append(row.get("go", ""))
            result[gid]["go_descriptions"].append(desc)
            source = row.get("go_source", "").lower()
            if "biological_process" in source or row.get("go", "").startswith("GO:"):
                if any(x in source for x in ("molecular_function", "catalytic")):
                    mol_by_gene[gid].append(desc)
                else:
                    bio_by_gene[gid].append(desc)
        for gid in result:
            result[gid]["molecular_function"] = "; ".join(set(mol_by_gene[gid]))[:500]
            result[gid]["biological_function"] = "; ".join(set(bio_by_gene[gid]))[:500]
    else:
        print(f"  WARNING: {go_file} not found", file=sys.stderr)

    # InterPro
    ip_file = workdir / f"interpro.{spp}.csv.gz"
    if ip_file.exists():
        print(f"Parsing InterPro: {ip_file}", file=sys.stderr)
        for row in parse_plaza_csv(ip_file, spp_filter=spp):
            gid = row.get("gene_id", "").replace(".v4.1", "")
            if gid not in result:
                continue
            motif = row.get("motif_id", "")
            desc = row.get("description", "").strip('"')
            result[gid]["interpro"].append(f"{motif} {desc}".strip())
    else:
        print(f"  WARNING: {ip_file} not found", file=sys.stderr)

    # MapMan
    mm_file = workdir / f"mapman.{spp}.csv.gz"
    if mm_file.exists():
        print(f"Parsing MapMan: {mm_file}", file=sys.stderr)
        for row in parse_plaza_csv(mm_file, spp_filter=spp):
            gid = row.get("gene_id", "").replace(".v4.1", "")
            if gid not in result:
                continue
            bincode = row.get("mapman_bincode", "")
            desc = row.get("description", "").strip('"')
            result[gid]["mapman"].append(f"{bincode} {desc}".strip())
    else:
        print(f"  WARNING: {mm_file} not found", file=sys.stderr)

    # ORTHOFAM
    of_file = workdir / "genefamily_data.ORTHOFAM.csv.gz"
    if of_file.exists():
        print(f"Parsing ORTHOFAM: {of_file}", file=sys.stderr)
        families = defaultdict(lambda: defaultdict(list))
        for row in parse_plaza_csv(of_file):
            gf = row.get("gf_id", "")
            sp = row.get("species", "")
            gid = row.get("gene_id", "")
            if gf and sp and gid:
                families[gf][sp].append(gid)
        # Map species gene -> reference-species orthologs
        spp_to_ref = {}
        for gf, members in families.items():
            if spp in members and ref_spp in members:
                for g in members[spp]:
                    spp_to_ref.setdefault(g.replace(".v4.1", ""), []).extend(members[ref_spp])
        for gid, orths in spp_to_ref.items():
            if gid in result:
                result[gid]["at_orthologs"] = list(set(orths))
    else:
        print(f"  WARNING: {of_file} not found", file=sys.stderr)

    # Classify themes
    print("Classifying themes...", file=sys.stderr)
    for gid, v in result.items():
        descs = v["go_descriptions"] + v["interpro"] + v["mapman"]
        v["themes"] = classify_themes(descs, DEFAULT_THEMES)

    with open(out_path, "w") as f:
        json.dump(result, f, indent=1)

    themed = sum(1 for v in result.values() if v["themes"])
    print(f"\nWrote {out_path}", file=sys.stderr)
    print(f"  {len(result)} genes total, {themed} with ≥1 theme match", file=sys.stderr)


if __name__ == "__main__":
    main()
