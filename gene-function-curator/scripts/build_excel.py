#!/usr/bin/env python3
"""
Build the final Excel workbook + BED files from
gene_priorities_with_lit.json + classified_genes.json.

Outputs (in --workdir):
  <Species>_Functional_Gene_Database.xlsx   (3 sheets: P1, P2, P3)
  P1_<Species>_exons.bed
  P2_<Species>_exons.bed
  P3_<Species>_exons.bed
  All_priorities_exons.bed                  (3-col, deduplicated)

Usage:
  python build_excel.py --workdir /path \\
    --species "Populus trichocarpa" \\
    --gff foo.gff3.gz \\
    [--p2-label woody_plants] [--p3-label arabidopsis]
"""

import argparse
import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter


HEADERS = [
    "ID", "Gene Name", "CHROM", "Start", "End",
    "Accession", "Primary Theme", "All Themes",
    "Molecular Function", "Biological Function",
    "InterPro Domains", "MapMan Annotation",
    "AT Ortholog", "Evidence Source",
    "Literature Summary", "PMID", "DOI",
]
COL_WIDTHS = [5, 22, 8, 12, 12, 28, 18, 30, 22, 40, 35, 35, 14, 18, 65, 14, 25]

THEME_PRIORITY = [
    "Cold tolerance", "Dormancy", "Photoperiod", "Circadian rhythm",
    "Flowering time", "Drought tolerance", "Heat tolerance",
    "Wood formation", "Disease resistance", "Insect resistance",
    "Salt tolerance", "Oxidative stress", "Phenylpropanoid pathway",
    "Hormone signaling", "Photosynthesis", "Root development",
    "Senescence", "Epigenetics", "Nutrient metabolism",
    "Growth and development",
]


def primary_theme(themes):
    if not themes:
        return ""
    for t in THEME_PRIORITY:
        if t in themes:
            return t
    return themes[0]


def parse_exons(gff_path):
    """Return {gene_id: [(chrom, start, end), ...]} for the longest mRNA per gene."""
    longest = {}
    with gzip.open(gff_path, "rt") as f:
        for line in f:
            if line.startswith("#"):
                continue
            parts = line.strip().split("\t")
            if len(parts) < 9 or parts[2] != "mRNA":
                continue
            attrs = dict(re.findall(r'(\w+)=([^;]+)', parts[8]))
            if attrs.get("longest") == "1":
                longest[attrs["ID"]] = attrs.get("Parent", "").replace(".v4.1", "")

    exons = defaultdict(list)
    with gzip.open(gff_path, "rt") as f:
        for line in f:
            if line.startswith("#"):
                continue
            parts = line.strip().split("\t")
            if len(parts) < 9 or parts[2] not in ("exon", "CDS"):
                continue
            attrs = dict(re.findall(r'(\w+)=([^;]+)', parts[8]))
            parent = attrs.get("Parent", "")
            if parent in longest:
                exons[longest[parent]].append((parts[0], int(parts[3]), int(parts[4])))
    return exons


def build_row(gene_id, pi, classified, row_num):
    c = classified.get(gene_id, {})
    return [
        row_num,
        pi.get("gene_name") or gene_id,
        c.get("chrom", ""), c.get("start", ""), c.get("end", ""),
        c.get("accession", gene_id),
        primary_theme(c.get("themes", [])),
        "; ".join(c.get("themes", [])),
        (c.get("molecular_function") or "")[:500],
        (c.get("biological_function") or "")[:500],
        "; ".join((c.get("interpro") or [])[:3]),
        "; ".join((c.get("mapman") or [])[:2]),
        (c.get("at_orthologs") or [""])[0],
        pi.get("source", ""),
        pi.get("literature_summary", ""),
        f"PMID:{pi['pmid']}" if pi.get("pmid") else "",
        pi.get("doi", ""),
    ]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--workdir", required=True)
    p.add_argument("--species", required=True, help='Latin name')
    p.add_argument("--gff", required=True)
    p.add_argument("--p2-label", default="P2")
    p.add_argument("--p3-label", default="P3")
    args = p.parse_args()

    workdir = Path(args.workdir)
    spp_short = args.species.split()[0]

    with open(workdir / "classified_genes.json") as f:
        classified = json.load(f)
    lit_file = workdir / "gene_priorities_with_lit.json"
    if not lit_file.exists():
        lit_file = workdir / "gene_priorities.json"
    with open(lit_file) as f:
        priorities = json.load(f)

    p1, p2, p3 = priorities["p1"], priorities["p2"], priorities["p3"]
    print(f"P1={len(p1)} P2={len(p2)} P3={len(p3)}", file=sys.stderr)

    gff_path = Path(args.gff)
    if not gff_path.is_absolute():
        gff_path = workdir / args.gff
    print("Parsing exons...", file=sys.stderr)
    gene_exons = parse_exons(gff_path)
    print(f"  {len(gene_exons)} genes with exons", file=sys.stderr)

    # ─── Excel ───────────────────────────────────────────────────
    wb = Workbook()
    header_font = Font(name="Arial", bold=True, size=10, color="FFFFFF")
    cell_font = Font(name="Arial", size=9)
    link_font = Font(name="Arial", size=9, color="0563C1", underline="single")
    border = Border(*[Side(style="thin", color="D9D9D9")] * 4)

    sheets = [
        (f"P1_{spp_short}", p1, PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")),
        (f"P2_{args.p2_label}", p2, PatternFill(start_color="548235", end_color="548235", fill_type="solid")),
        (f"P3_{args.p3_label}", p3, PatternFill(start_color="BF8F00", end_color="BF8F00", fill_type="solid")),
    ]

    for idx, (name, gd, fill) in enumerate(sheets):
        ws = wb.active if idx == 0 else wb.create_sheet(name)
        if idx == 0:
            ws.title = name

        for ci, h in enumerate(HEADERS, 1):
            cell = ws.cell(row=1, column=ci, value=h)
            cell.font = header_font
            cell.fill = fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border

        sorted_ids = sorted(gd.keys(),
                            key=lambda g: (classified.get(g, {}).get("chrom", ""),
                                           classified.get(g, {}).get("start", 0)))

        for ri, gid in enumerate(sorted_ids, 2):
            row = build_row(gid, gd[gid], classified, ri - 1)
            for ci, val in enumerate(row, 1):
                cell = ws.cell(row=ri, column=ci, value=val)
                cell.font = cell_font
                cell.border = border
                cell.alignment = Alignment(vertical="top", wrap_text=(ci >= 8))
            doi_val = row[16]
            if doi_val and doi_val.startswith("10."):
                c = ws.cell(row=ri, column=17)
                c.hyperlink = f"https://doi.org/{doi_val}"
                c.font = link_font

        for ci, w in enumerate(COL_WIDTHS, 1):
            ws.column_dimensions[get_column_letter(ci)].width = w
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:{get_column_letter(len(HEADERS))}{len(sorted_ids)+1}"
        print(f"  {name}: {len(sorted_ids)} genes", file=sys.stderr)

    out_xlsx = workdir / f"{spp_short}_Functional_Gene_Database.xlsx"
    wb.save(out_xlsx)
    print(f"Saved {out_xlsx}", file=sys.stderr)

    # ─── BED files ───────────────────────────────────────────────
    for name, gd, _ in sheets:
        bed = workdir / f"{name}_exons.bed"
        n_exons = n_genes = 0
        with open(bed, "w") as f:
            for gid in sorted(gd.keys()):
                exons = gene_exons.get(gid, [])
                if exons:
                    n_genes += 1
                    for ch, s, e in sorted(exons):
                        f.write(f"{ch}\t{s-1}\t{e}\t{gid}\n")
                        n_exons += 1
        print(f"  {name}: {n_exons} exons, {n_genes} genes -> {bed.name}", file=sys.stderr)

    all_r = set()
    for gd in (p1, p2, p3):
        for gid in gd:
            for ex in gene_exons.get(gid, []):
                all_r.add(ex)
    all_bed = workdir / "All_priorities_exons.bed"
    with open(all_bed, "w") as f:
        for ch, s, e in sorted(all_r):
            f.write(f"{ch}\t{s-1}\t{e}\n")
    print(f"  All: {len(all_r)} unique regions -> {all_bed.name}", file=sys.stderr)


if __name__ == "__main__":
    main()
