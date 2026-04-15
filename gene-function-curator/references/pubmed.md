# PubMed Literature Curation

PubMed is the primary literature source for this skill. Semantic Scholar was evaluated and rejected (rate limits, inconsistent abstract coverage).

## API endpoints (NCBI E-utilities)

- Search: `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi`
- Summary (DOI, title, year): `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi`
- Full abstract XML: `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi`

## Rate limits

- **Without API key**: 3 requests per second, ~100/min sustained
- **With API key** (free from NCBI): 10 req/sec — recommended for >500 genes
- Insert `time.sleep(0.4)` between calls if unkeyed
- Batch up to 200 PMIDs per `efetch` call to minimize round-trips

## Query construction

For each gene, build a Boolean query:

```
({Species_latin} OR {common_name}) AND {gene_name_or_synonym} AND ({theme_keyword_1} OR {theme_keyword_2})
```

Example for Populus CBF3 (cold theme):
```
(Populus OR poplar) AND CBF3 AND (cold OR freezing OR frost OR chilling)
```

**Why AND with species AND theme?** Short gene names (FT, CO, GI) are ambiguous (English words, country codes). Triple-filtering on species + name + theme reduces false positives to near zero.

For gene family searches (e.g., all WRKY in Populus):
```
(Populus OR poplar) AND WRKY AND (transcription factor)
```

## Abstract extraction

Abstracts come as XML. Parse with:

```python
abstract_start = xml.find("<AbstractText", idx)
abstract_end = xml.find("</Abstract>", idx)
raw = xml[abstract_start:abstract_end]
text = re.sub(r'<[^>]+>', '', raw).strip()
```

Then run through `clean_abstract.py`:
1. `html.unescape()` for `&amp;`, `&lt;`, etc.
2. Regex for numeric entities: `&#x[0-9a-f]+;` → chr(int(hex)), `&#\d+;` → chr(int)
3. Whitespace normalization: `re.sub(r'\s+', ' ', text)`

## Key finding extraction

From the abstract, extract the single most informative sentence (the "key finding"). Score each sentence:

**High-value patterns (+6 to +10 points)**:
- "we show/demonstrate/reveal/found"
- "these results indicate/suggest"
- "plays a key/crucial role"
- "is required/essential for"
- "positively/negatively regulates"
- "directly interacts/binds"
- "overexpression/knockout showed/resulted"

**Low-value patterns (skip entirely)**:
- Opens with "Plants are…" / "Trees are…" (background)
- "In recent years" / "However" / "The aim of this study"
- "remains unclear/unknown"

**Bonuses**:
- Contains species-specific gene ID (e.g., `Potri.001G123400`): +3
- Contains classical gene family name (CBF, DREB, FT, WRKY, MYB, NAC, CesA, HSP): +2

Output format:
```
[{Species}] {method(s)} → {trait(s)}. {Best-scoring sentence}.
```

Example:
```
[Populus] overexpression → cold response. Overexpression of CBF3 in transgenic poplar enhanced freezing tolerance by 4°C and upregulated downstream COR genes.
```

## Truncation handling

- Max summary length: 400 chars
- Never cut mid-sentence. Find the last period before char 400; if none, fall back to last comma; last resort, append ".".
- Never emit "..." — that's a bug signal.

## Retry/fallback strategy

- If PubMed returns 0 hits for `(species) AND (gene) AND (theme)`, retry without theme
- If still 0, retry without species
- If still 0, mark gene as "no direct literature" and fall back to ortholog's literature (see Step 4 in SKILL.md)

## API key setup

Users can register for a free NCBI API key at https://www.ncbi.nlm.nih.gov/account/. Append `&api_key=<KEY>` to all E-utility requests. Raises limit from 3→10 req/sec.

In `fetch_literature.py`, set via environment variable:
```bash
export NCBI_API_KEY=xxxxx
python scripts/fetch_literature.py ...
```
