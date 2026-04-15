# PLAZA 5.1 Reference

PLAZA (https://bioinformatics.psb.ugent.be/plaza/) is a plant comparative genomics platform maintained by the Van de Peer Lab (VIB / UGent). Version 5.1 is the current release as of 2024–2026.

## Three instances

| Instance | FTP root | Web root | Notes |
|---|---|---|---|
| Dicots | `https://ftp.psb.ugent.be/pub/plaza/plaza_public_dicots_05/` | `/plaza/versions/plaza_v5_dicots/` | 50+ species |
| Monocots | `https://ftp.psb.ugent.be/pub/plaza/plaza_public_monocots_05/` | `/plaza/versions/plaza_v5_monocots/` | Rice has 3 variants: `osa` (japonica), `osaindica`, `osak` (koshihikari) |
| Diatoms | `https://ftp.psb.ugent.be/pub/plaza/plaza_diatoms_01/` | `/plaza/versions/plaza_diatoms_01/` | **FTP dir is `_01`, not `_05`** |

The `bioinformatics.psb.ugent.be` hostname 301-redirects to `www.vandepoelelab.be`. Use FTP for scripted downloads; the web UI blocks automated fetchers with 403.

## File naming

Per-species annotation files:
- `go.<spp>.csv.gz`
- `interpro.<spp>.csv.gz`
- `mapman.<spp>.csv.gz`

Where `<spp>` is 3–4 letters (mostly 3: `ptr`, `ath`, `osa`; occasionally 4: `ptri` for *Phaeodactylum tricornutum*).

Whole-database gene family files (one file covers all species in the instance):
- `genefamily_data.HOMFAM.csv.gz` — homology-based families
- `genefamily_data.ORTHOFAM.csv.gz` — orthology-based families (use this one)
- `genefamily_enrichment.HOMFAM.csv.gz` — *dicots only*
- `genefamily_enrichment.ORTHOFAM.csv.gz` — *dicots only*
- `genefamily_enrichment.hom.csv.gz` / `genefamily_enrichment.orth.csv.gz` — *monocots and diatoms* (shorter names)

## Column schemas (all CSV, semicolon-separated, gzipped)

**go.*.csv.gz**:
```
#species;gene_id;go;evidence;go_source;description
ptr;Potri.001G000200;GO:0003824;IEA;InterPro2GO;"catalytic activity"
```

**interpro.*.csv.gz**:
```
#species;gene_id;motif_id;description;start;stop;score
ptr;Potri.001G000200;IPR000001;"Kringle";45;120;0.001
```

**mapman.*.csv.gz**:
```
#species;gene_id;mapman_bincode;description
ptr;Potri.001G000200;27.3.26;"RNA.regulation.unspecified"
```

**genefamily_data.ORTHOFAM.csv.gz**:
```
#gf_id;species;gene_id
ORTHO05D000001;ptr;Potri.001G000200
ORTHO05D000001;ath;AT1G01010
...
```

To find Arabidopsis orthologs of a *Populus* gene: group by `gf_id`, filter for rows where `species == ath` within the same gene family as your query.

## Quirks and pitfalls

1. **Gene ID v4.1 suffix**: Phytozome GFF3 uses `Potri.001G000200.v4.1` as mRNA Parent. PLAZA tables use `Potri.001G000200` (no suffix). Strip with `.replace(".v4.1", "")`.
2. **`longest=1` attribute**: Phytozome marks the longest mRNA per gene; use this to pick the representative transcript for exon BED files.
3. **Semicolon separator**: Not comma. Many CSV parsers default to comma — explicitly pass `sep=';'`.
4. **Quoted descriptions**: May contain commas/semicolons within the quoted field. Use a proper CSV parser (`csv.reader` in Python, not `.split`).
5. **Evidence codes in GO**: `IEA` = electronic, `IDA` = direct assay, `IMP` = mutant phenotype, etc. For high-confidence classification, optionally filter out `IEA`-only genes in theme classification.

## Species code lookup

The full list is at each instance's "Species in PLAZA" page. Common codes:

| Code | Species |
|---|---|
| ath | *Arabidopsis thaliana* |
| ptr | *Populus trichocarpa* |
| egr | *Eucalyptus grandis* |
| vvi | *Vitis vinifera* |
| mdo | *Malus domestica* |
| gma | *Glycine max* |
| sly | *Solanum lycopersicum* |
| osa | *Oryza sativa* japonica |
| zma | *Zea mays* |
| sbi | *Sorghum bicolor* |
| tae | *Triticum aestivum* |
| ptri | *Phaeodactylum tricornutum* |
| tps | *Thalassiosira pseudonana* |
