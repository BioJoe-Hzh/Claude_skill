# gene-function-curator

A Claude Code / Claude Agent SDK **skill** that builds a publication-ready functional gene database for any plant or algal species. Given a genome annotation (GFF3) and functional/orthology data from [PLAZA 5.1](https://bioinformatics.psb.ugent.be/plaza/), Claude will:

1. Integrate GO, InterPro, MapMan annotations
2. Identify orthologs in user-specified reference species
3. Classify genes into 20 biological themes (cold tolerance, drought, wood formation, flowering, etc.)
4. Search PubMed for experimental validation literature
5. Extract clean key-finding summaries (no HTML entities, no mid-sentence truncation)
6. Produce a color-coded Excel workbook + BED files for probe/primer design

Species-agnostic (supports all of PLAZA Dicots / Monocots / Diatoms) and extensible to new annotation databases (Phytozome, Ensembl Plants, NCBI) — see [`references/adding-new-database.md`](references/adding-new-database.md).

## Install

Drop this directory into your Claude skills folder:

```bash
git clone https://github.com/<YOUR-USERNAME>/gene-function-curator.git ~/.claude/skills/gene-function-curator
```

Or, for a project-local skill:

```bash
git clone https://github.com/<YOUR-USERNAME>/gene-function-curator.git ./.claude/skills/gene-function-curator
```

## Requirements

Python 3.9+ with:

```bash
pip install requests openpyxl
```

Optional (for 3×higher PubMed rate limit): register a free NCBI API key at https://www.ncbi.nlm.nih.gov/account/ and set `NCBI_API_KEY` in your environment.

## Usage

In Claude Code, just ask in natural language — the skill auto-triggers on phrases like:

- "Build a functional gene database for *Populus trichocarpa*"
- "Find orthologs and literature for flowering-time genes in rice"
- "Curate cold-tolerance genes from PLAZA for *Eucalyptus grandis*"

Claude will walk you through the input checklist ([`assets/input_checklist.md`](assets/input_checklist.md)), run the pipeline, and deliver the Excel + BED outputs.

## Structure

```
gene-function-curator/
├── SKILL.md                   # Skill entry point (workflow + triggering)
├── assets/
│   └── input_checklist.md     # File checklist shown to users
├── references/                # On-demand deep docs
│   ├── plaza.md               # PLAZA 5.1 file formats
│   ├── pubmed.md              # Query construction + rate limits
│   ├── themes.md              # 20 default biological themes
│   ├── output-format.md       # Excel/BED schema
│   └── adding-new-database.md # Protocol for new databases
└── scripts/                   # Bundled pipeline
    ├── parse_plaza.py
    ├── prioritize_genes.py
    ├── fetch_literature.py
    ├── clean_abstract.py
    └── build_excel.py
```

## Extending to new databases

The skill is designed to "grow": when a user provides annotations from a database not yet supported (Phytozome, Ensembl Plants, NCBI, TAIR…), Claude reads the database's download docs, writes a new adapter mirroring `parse_plaza.py`'s output schema, and commits the learning back to `references/` + `scripts/`. See [`references/adding-new-database.md`](references/adding-new-database.md).

Pull requests welcome!

## Design decisions (brief)

- **PubMed over Semantic Scholar**: empirical tests showed S2 rate-limits aggressively (429) and misses abstracts for many plant-biology journals; PubMed has 100% abstract coverage and supports Boolean queries
- **Key-finding sentence extraction**: result-verb scoring beats full-abstract dumping; users can read one clean sentence per gene instead of wading through 300-word abstracts
- **HTML-entity hygiene**: PubMed XML leaks `&#x3b2;` (β), `&#xa0;` (nbsp); `clean_abstract.decode_xml()` handles these exhaustively
- **Sentence-boundary truncation**: never `...` — always cut at period/comma

## License

See [LICENSE](LICENSE).

## Citation

If this skill helps your research, please cite the databases it depends on:
- Van Bel et al. (2022) *PLAZA 5.0*. Nucleic Acids Research 50(D1): D1468–D1474.
- Goodstein et al. (2012) *Phytozome*. Nucleic Acids Research 40(D1): D1178–D1186.
- Paysan-Lafosse et al. (2023) *InterPro in 2022*. Nucleic Acids Research 51(D1): D418–D427.
- Schwacke et al. (2019) *MapMan4*. Molecular Plant 12(6): 879–892.
- Sayers et al. (2022) *NCBI databases and tools*. Nucleic Acids Research 50(D1): D20–D26.
