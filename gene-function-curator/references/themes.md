# Biological Themes

The skill classifies genes into themes by keyword-matching GO, InterPro, and MapMan descriptions. The default 20-theme set was developed for temperate tree biology but is easily extended.

## Default themes (priority order, most specific first)

| Theme | GO/MapMan keywords |
|---|---|
| Cold tolerance | cold, freezing, frost, chilling, low temperature, CBF, DREB, ICE |
| Dormancy | dormancy, bud set, bud break, bud burst, endodormancy, paradormancy |
| Photoperiod | photoperiod, day length, daylight, FT, CONSTANS, PHYA |
| Circadian rhythm | circadian, clock, LHY, CCA1, TOC1, GIGANTEA |
| Flowering time | flowering, floral transition, FT, FLC, SOC1, LFY, AP1 |
| Drought tolerance | drought, water deficit, osmotic stress, ABA, dehydration |
| Heat tolerance | heat shock, thermotolerance, HSP, HSF |
| Wood formation | wood, xylem, secondary cell wall, cambium, CesA, IRX, lignification |
| Disease resistance | pathogen, disease, immune, NBS-LRR, R gene, pathogenesis-related |
| Insect resistance | insect, herbivore, jasmonate defense, terpene synthase, chitinase |
| Salt tolerance | salt, salinity, NaCl, SOS, NHX |
| Oxidative stress | oxidative, reactive oxygen, ROS, SOD, catalase, peroxidase |
| Phenylpropanoid pathway | phenylpropanoid, lignin, flavonoid, PAL, CHS, 4CL |
| Hormone signaling | auxin, cytokinin, gibberellin, ethylene, brassinosteroid, jasmonate, salicylate |
| Photosynthesis | photosynthesis, chlorophyll, thylakoid, photosystem, RuBisCO, LHC |
| Root development | root, lateral root, root hair, gravitropism |
| Senescence | senescence, aging, SAG, chlorophyll degradation |
| Epigenetics | DNA methylation, histone, chromatin remodeling, siRNA |
| Nutrient metabolism | nitrogen, phosphorus, sulfate, ammonium, potassium transporter |
| Growth and development | growth, development, cell division, meristem, leaf development |

## Theme priority

When a gene matches multiple themes, the first in this list wins as "Primary Theme" (Excel column). All matches go into "All Themes" (semicolon-separated).

## Extending for a specific study

Users often want a focused theme set. To customize, either:
1. **Filter the default set** — tell the skill "only run cold tolerance and dormancy"; unused themes are simply skipped during literature search
2. **Add a new theme** — append to `themes.md` with format:
   ```
   | My new theme | keyword1, keyword2, ... |
   ```
   And re-run Step 2. Keyword matching is case-insensitive substring on GO/InterPro/MapMan description fields.

## Examples of non-default themes

For diatoms, replace wood/dormancy themes with:
- Silica metabolism (silicon transporter, frustule, SIT)
- Lipid accumulation (TAG, DGAT, oleosin)
- Photoprotection (xanthophyll, LHCX, NPQ)

For cereals, add:
- Grain filling (starch synthase, storage protein)
- Tillering (MAX, TB1, DWARF)
- Rust/mildew resistance (specific R-gene families)

## Implementation notes

Keyword matching lives in `scripts/parse_plaza.py` in `classify_themes()`. Each theme is a `(name, [regex patterns])` tuple. Patterns are compiled once and applied to the concatenation of all description fields for each gene. Performance: ~20k genes × 20 themes × 5 keywords/theme ≈ 2M regex applications, under 2 seconds.
