---
name: gene-function-curator
description: Curate functional gene databases for any plant/algal species — identify orthologs, classify genes by biological themes (cold tolerance, wood formation, flowering, etc.), search PubMed for experimental validation, and build publication-ready Excel + BED outputs. Use this skill whenever the user wants to (a) build a gene database for a species, (b) find orthologs of genes of interest, (c) curate literature evidence for a gene list, (d) design probes/primers targeting functionally-characterized genes, or mentions PLAZA, ORTHOFAM, gene family, functional annotation, InterPro, MapMan, or GO-based classification — even if they don't use the exact phrase "curate". This skill is species-agnostic (supports every species in PLAZA 5.1 Dicots/Monocots/Diatoms) and database-extensible (can be taught new annotation sources by reading their download docs — see references/adding-new-database.md).
---

# Gene Function Curator

Build a publication-ready functional gene database for any species by integrating (1) structural annotation (GFF3), (2) functional annotation (GO / InterPro / MapMan), (3) orthology (PLAZA ORTHOFAM), and (4) experimental literature (PubMed). Outputs are an Excel workbook (one row per gene, columns for annotations + literature evidence) plus BED files for downstream probe/primer design.

## When this skill is invoked

1. **Start by asking the user two questions**:
   - *Which species?* (e.g., "Populus trichocarpa", "Oryza sativa", "Phaeodactylum tricornutum") — you need the Latin name + PLAZA species code (3-4 letters, e.g., `ptr`, `osa`, `ptri`).
   - *What biological themes do they care about?* (e.g., cold tolerance, drought, wood formation, flowering — determines which genes get prioritized for literature curation). If they say "everything," default to the 20-theme list in `references/themes.md`.

2. **Show them the input file checklist** (`assets/input_checklist.md`) with direct links into the right PLAZA 5.1 instance for their species. Do not proceed until they have all five files. If their species is **not** in PLAZA, see `references/adding-new-database.md` to adapt on the fly.

3. **Confirm the PLAZA instance** before fetching URLs — this skill knows three:
   - **Dicots** (Populus, Arabidopsis, soybean, etc.) → `plaza_public_dicots_05`
   - **Monocots** (rice, maize, wheat, etc.) → `plaza_public_monocots_05`
   - **Diatoms** (Phaeodactylum, Thalassiosira) → `plaza_diatoms_01` (note: not `_05`)

## Workflow (5 steps)

Each step is implemented as a bundled script in `scripts/`. You should run them in order, inspecting output before proceeding to the next step. **Do not re-derive these scripts** — they encode subtle fixes (HTML entity cleanup, sentence-boundary truncation, Potri ID pattern matching) that took many iterations to get right.

### Step 1 — Collect inputs (interactive)

Use `assets/input_checklist.md` to request files from the user. Required:

| File | Source | Purpose |
|---|---|---|
| `*.gene.gff3.gz` | Phytozome / Ensembl Plants / NCBI | Gene coordinates, exon structure |
| `go.<spp>.csv.gz` | PLAZA Download → GO | Gene Ontology terms |
| `interpro.<spp>.csv.gz` | PLAZA Download → InterPro | Protein domains |
| `mapman.<spp>.csv.gz` | PLAZA Download → MapMan | Pathway annotation |
| `genefamily_data.ORTHOFAM.csv.gz` | PLAZA Download → GeneFamilies | Orthologous groups (whole-DB file) |

All files should go into one working directory. Ask the user for that path.

### Step 2 — Parse and merge annotations

Run `scripts/parse_plaza.py`:
```bash
python scripts/parse_plaza.py \
  --species-code ptr \
  --workdir /path/to/workdir \
  --gff <gff3-filename>
```
Produces `classified_genes.json` with per-gene fields: `accession`, `chrom`, `start`, `end`, `go_terms`, `interpro`, `mapman`, `at_orthologs`, `molecular_function`, `biological_function`, `themes`.

Theme classification uses keyword matching on GO/MapMan descriptions — see `references/themes.md` for the 20 themes and their keywords. Users can add custom themes by editing that file.

### Step 3 — Prioritize genes into P1/P2/P3

Run `scripts/prioritize_genes.py`:
- **P1** = Genes with species-specific literature (highest confidence)
- **P2** = Genes orthologous to characterized genes in other woody/close species
- **P3** = Genes orthologous to *Arabidopsis thaliana* characterized genes (or your reference species — configurable)

The P2 "reference species" list defaults to woody plants for dicots; for monocots, the user should specify (e.g., rice + maize for cereals). Ask them.

### Step 4 — Literature curation (PubMed)

Run `scripts/fetch_literature.py --species "Populus trichocarpa" --workdir <path>`.

For each P1 gene, this script:
1. Builds a PubMed query: `(<Species> OR <common_name>) AND <gene_name> AND (<theme_keywords>)`
2. Fetches top-3 PMIDs via `esearch.fcgi`
3. Fetches abstract + DOI via `efetch.fcgi` + `esummary.fcgi`
4. Extracts the single most informative key-finding sentence using the scoring heuristics in `scripts/clean_abstract.py` (result-verb patterns > background sentences; HTML entities decoded; sentence-boundary truncation at 400 chars)
5. Produces `literature_summary` in the format: `[Species] method → trait. Key finding sentence.`

**PubMed is the primary source**; Semantic Scholar was tested and rejected due to rate limits and missing abstracts. See `references/pubmed.md` for query construction details and rate-limit handling (3 req/sec without API key, 10 with).

For P2/P3 genes, the script reuses the literature found for their P1 ortholog (if any), annotated as "via ortholog". This avoids redundant searches and keeps query volume tractable.

### Step 5 — Build Excel + BED

Run `scripts/build_excel.py`:
- One sheet per priority tier (P1 / P2 / P3), color-coded
- 17 columns (see `references/output-format.md` for exact schema)
- BED files per tier + a combined file for probe design

## Extending to new databases

If a user provides annotation files from **Phytozome, Ensembl Plants, NCBI, TAIR, or a new release**, do NOT hack `parse_plaza.py`. Instead, follow `references/adding-new-database.md`:

1. Fetch the target database's download documentation via WebFetch
2. Identify equivalent files (GO / domains / orthologs) and their column schemas
3. Write a new parser in `scripts/parse_<dbname>.py` mirroring `parse_plaza.py`'s output JSON schema
4. Add a short reference file `references/<dbname>.md` documenting URL patterns and quirks
5. Commit the new adapter back to the skill so future users benefit

This is the intended growth path — the skill learns new data sources by having Claude read their docs and sinking that knowledge into `references/`.

## Common pitfalls

- **Gene ID format mismatch**: Different annotation versions use different IDs (`Potri.001G123400` vs `POPTR_0001s12340` vs `Potri.001G123400.v4.1`). The skill strips `.v4.1` suffixes by default; if the user's GFF3 uses older IDs, warn them before Step 2.
- **Missing PLAZA species**: If species is not in PLAZA 5.1, suggest Phytozome + OrthoFinder as an alternative pipeline (documented in `references/adding-new-database.md`).
- **PubMed false positives**: Short gene names like "FT", "CO", "GI" are ambiguous (common English words, country codes). The query builder in `fetch_literature.py` always AND-combines with species + theme to filter these. If results still look off, raise the minimum required token count in the query.
- **HTML entities in abstracts**: PubMed XML sometimes returns `&#x3b2;` (β), `&#xa0;` (non-breaking space). `clean_abstract.py` handles these via `html.unescape()` + numeric-entity regex. Never paste raw PubMed text into the Excel output without running it through this cleaner.
- **Truncation with "..."**: Never cut mid-sentence. The cleaner finds the nearest period before the 400-char cap; if none, falls back to comma. If you see "..." in output, it's a bug — file it.

## Reference files (read when relevant)

- `references/plaza.md` — PLAZA 5.1 URLs, file naming, per-instance differences (dicots/monocots/diatoms)
- `references/pubmed.md` — Query patterns, rate limits, XML parsing notes
- `references/themes.md` — The 20 default themes + keyword rules
- `references/output-format.md` — Excel column schema + BED conventions
- `references/adding-new-database.md` — Protocol for extending to Phytozome, Ensembl Plants, etc.

## Quality gates before declaring done

Before telling the user the database is ready, run these checks:
1. `grep -c '&#' <xlsx>` equivalent → must be 0 (no unescaped HTML entities)
2. No `literature_summary` field ends with `...`
3. Average `literature_summary` length between 150–400 chars
4. Every P1 gene with a PMID also has a non-empty `literature_summary`
5. BED file coordinates are 0-based half-open (standard BED), not 1-based
