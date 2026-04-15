# Adding a New Annotation Database

This skill ships with a PLAZA 5.1 adapter. Other annotation sources (Phytozome, Ensembl Plants, NCBI RefSeq, TAIR, Gramene, MaizeGDB, RiceDB) can be added at runtime — this is the intended growth path.

## When to add an adapter

- User's species is not in PLAZA (e.g., non-model crops, recently sequenced genomes)
- User already has annotations from another source and doesn't want to re-download
- A newer PLAZA version is released (PLAZA 6.0 eventually)
- User wants to add a specialty database (e.g., Araport11 for Arabidopsis, TAIR functional annotation)

## Protocol

### 1. Fetch the database's download documentation

Use WebFetch on the database's download page. Extract:
- URL scheme (HTTPS / FTP)
- Directory structure
- File naming conventions
- Column schemas of key files
- Any per-version or per-species quirks

Save notes to `references/<dbname>.md` following the structure of `references/plaza.md`.

### 2. Map equivalent files

Identify the database's equivalents of these five PLAZA file types:

| PLAZA file | What to find in the new DB |
|---|---|
| `go.<spp>.csv.gz` | GO annotation per gene (GAF format, CSV, TSV) |
| `interpro.<spp>.csv.gz` | Protein domain predictions (InterProScan output, Pfam TSV) |
| `mapman.<spp>.csv.gz` | Pathway annotation — may be absent; fall back to KEGG or AraCyc |
| `genefamily_data.ORTHOFAM.csv.gz` | Orthologous groups (OrthoFinder output, PANTHER, Ensembl Compara) |
| GFF3 | Same across all sources |

Missing MapMan is acceptable — skill degrades gracefully (Excel column shows blank).

### 3. Write the parser

Copy `scripts/parse_plaza.py` → `scripts/parse_<dbname>.py` and modify only the I/O section. The output JSON schema MUST remain identical:

```json
{
  "<gene_id>": {
    "accession": "<full_accession>",
    "chrom": "Chr01",
    "start": 12345,
    "end": 67890,
    "go_terms": ["GO:0003824", ...],
    "go_descriptions": ["catalytic activity", ...],
    "interpro": ["IPR000001 Kringle", ...],
    "mapman": ["27.3.26 RNA.regulation", ...],
    "at_orthologs": ["AT1G01010", ...],
    "molecular_function": "...",
    "biological_function": "...",
    "themes": ["Cold tolerance", "Dormancy"]
  }
}
```

This keeps Steps 3–5 (prioritize, literature, excel) database-agnostic.

### 4. Add a CLI flag

Update `scripts/parse_*.py` so the top-level invocation picks the right parser:
```bash
python scripts/parse_annotations.py --source plaza --species-code ptr ...
python scripts/parse_annotations.py --source ensembl --species-code populus_trichocarpa ...
```

A thin dispatcher (~20 lines) in `scripts/parse_annotations.py` imports the right module by source name.

### 5. Test on a known gene set

Run Steps 2–5 for 10–50 well-characterized genes and spot-check:
- Themes assigned correctly (no "Cold tolerance" mislabeled as "Growth")
- Orthologs match known homology (e.g., *Populus* FT1 ↔ *Arabidopsis* FT)
- Literature summaries describe known biology

### 6. Commit back to the skill

Once validated:
1. Add `references/<dbname>.md`
2. Add `scripts/parse_<dbname>.py`
3. Update `SKILL.md`'s "When this skill is invoked" section to mention the new source
4. Add the new source to `assets/input_checklist.md`

## Known candidate databases (not yet adapted)

| Database | URL | Notes |
|---|---|---|
| Phytozome v13 | https://phytozome-next.jgi.doe.gov/ | Requires login; good GFF3 + functional annotation per species |
| Ensembl Plants | https://plants.ensembl.org/ | FTP-accessible; Compara for orthology |
| TAIR / Araport11 | https://www.arabidopsis.org/ | Gold standard for Arabidopsis — useful for P3 tier |
| Gramene | https://www.gramene.org/ | Grass-family focus |
| NCBI RefSeq | https://www.ncbi.nlm.nih.gov/refseq/ | Universal coverage; less rich functional annotation |
| CoGe | https://genomevolution.org/coge/ | Comparative genomics |

## Growth principle

Every time a user onboards a new database, the agent should:
1. Read that database's public download documentation
2. Produce a reference file documenting what it learned
3. Write an adapter that matches the common JSON schema
4. Validate on known genes
5. Leave the result in the skill for the next user

This is how the skill "grows" without hand-edits from the maintainer.
