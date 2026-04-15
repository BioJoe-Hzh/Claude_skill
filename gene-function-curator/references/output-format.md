# Output Format

## Excel workbook

**Filename**: `<Species>_Functional_Gene_Database.xlsx`

Three sheets, color-coded headers:
- **P1_<Species>** (blue `#2F5496`) — genes with species-specific literature
- **P2_<Reference_group>** (green `#548235`) — genes orthologous to characterized genes in reference species (woody plants / cereals / diatom relatives)
- **P3_Arabidopsis** (gold `#BF8F00`) — genes orthologous only to Arabidopsis characterized genes

### Columns (17 total)

| # | Header | Width | Content |
|---|---|---|---|
| 1 | ID | 5 | Row number |
| 2 | Gene Name | 22 | Common name if known (e.g., "CBF3"), else accession |
| 3 | CHROM | 8 | Chromosome (e.g., "Chr01") |
| 4 | Start | 12 | Gene start (1-based) |
| 5 | End | 12 | Gene end |
| 6 | Accession | 28 | Full accession with version (e.g., "Potri.001G000200.v4.1") |
| 7 | Primary Theme | 18 | First theme match by priority |
| 8 | All Themes | 30 | Semicolon-separated |
| 9 | Molecular Function | 22 | GO molecular function |
| 10 | Biological Function | 40 | GO biological process |
| 11 | InterPro Domains | 35 | Top 3, semicolon-separated |
| 12 | MapMan Annotation | 35 | Top 2 |
| 13 | AT Ortholog | 14 | First Arabidopsis ortholog |
| 14 | Evidence Source | 18 | "curated" / "gene_family" / "potri_id_in_paper" / "ortholog" |
| 15 | Literature Summary | 65 | `[Species] method → trait. Key finding.` (≤400 chars) |
| 16 | PMID | 14 | "PMID:12345678" |
| 17 | DOI | 25 | Hyperlinked to `https://doi.org/<DOI>` |

### Formatting

- Header: Arial 10pt bold white on colored fill, centered, wrapped
- Body: Arial 9pt, top-aligned, wrapped for columns 8+
- Thin light-gray borders (`#D9D9D9`)
- Frozen pane at row 2 (header stays visible on scroll)
- Auto-filter on full header range
- DOI cells are hyperlinked with underline/blue font

## BED files

One per tier plus a combined file:
- `P1_<Species>_exons.bed`
- `P2_<Reference_group>_exons.bed`
- `P3_Arabidopsis_exons.bed`
- `All_priorities_exons.bed` (deduplicated, 3-column, for probe design)

### Format

BED is 0-based, half-open. Per-tier files have 4 columns:
```
Chr01    123456    123789    Potri.001G000200
Chr01    124123    124589    Potri.001G000200
```
(One row per exon; gene ID as feature name)

Combined file is 3-column (no gene ID) since a single region may map to multiple genes:
```
Chr01    123456    123789
Chr01    124123    124589
```

## Why these choices

- **Single "Literature Summary" column** (not separate evidence + summary): earlier versions had two columns that were redundant. One clean column with "[Species] method → trait. Key finding." is more readable.
- **17 columns, not more**: tested up to 22 columns, users found it overwhelming. 17 fits on a single monitor at default widths.
- **BED over GFF3 for output**: probe design tools (Twist, Agilent SureSelect, MyBaits) consume BED natively.
- **Exons, not whole genes**: for eDNA / capture probe design, targeting only exons saves ~70% of probe budget while preserving nearly all mappable reads.
