# Input File Checklist

Please provide the following five files so I can build your functional gene database. All five are free to download from public databases.

## 1. Gene structure (GFF3)

**What**: Gene coordinates and exon structure for your species.
**Where**:
- Phytozome (most plants): https://phytozome-next.jgi.doe.gov/
- Ensembl Plants: https://plants.ensembl.org/
- NCBI RefSeq: https://www.ncbi.nlm.nih.gov/datasets/

Download the annotation GFF3 matching the genome version (e.g., `Ptrichocarpa_533_v4.1.gene.gff3.gz`).

## 2–4. Functional annotations (from PLAZA 5.1)

Go to the PLAZA instance for your species:

| If your species is a… | Use this instance |
|---|---|
| Dicot (Arabidopsis, Populus, soybean, tomato…) | https://bioinformatics.psb.ugent.be/plaza/versions/plaza_v5_dicots/ |
| Monocot (rice, maize, wheat, barley…) | https://bioinformatics.psb.ugent.be/plaza/versions/plaza_v5_monocots/ |
| Diatom (Phaeodactylum, Thalassiosira…) | https://bioinformatics.psb.ugent.be/plaza/versions/plaza_diatoms_01/ |

Navigate: **Download** → **Functional Annotation** → pick the file for your species code.

Download all three:
- `go.<spp>.csv.gz` — Gene Ontology
- `interpro.<spp>.csv.gz` — Protein domains
- `mapman.<spp>.csv.gz` — Pathways

Where `<spp>` is your 3–4 letter species code (e.g., `ptr` for *Populus trichocarpa*, `ath` for *Arabidopsis thaliana*, `osa` for rice *japonica*, `ptri` for *Phaeodactylum tricornutum*). You can see all codes at the PLAZA home page under "Species in PLAZA".

## 5. Orthology (from PLAZA 5.1)

Same instance → **Download** → **GeneFamilies** →

- `genefamily_data.ORTHOFAM.csv.gz` — this is one file covering ALL species in the instance.

## Once you have them

Put all five files in one directory, then tell me:
1. The directory path
2. Your species Latin name (e.g., "Populus trichocarpa")
3. Your PLAZA species code (e.g., "ptr")
4. Biological themes you care about (e.g., "cold tolerance, wood formation, flowering time") — or say "all" for the default 20-theme set
5. For P2 prioritization: which "reference species" should I search for orthologous literature evidence? (default for dicots: woody plants — Eucalyptus, oak, spruce, pine, apple, peach, birch, willow; for monocots and diatoms: ask me and I'll suggest appropriate defaults)
