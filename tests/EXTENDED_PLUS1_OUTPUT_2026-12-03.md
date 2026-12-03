# Extended +1 Functional Output Test — 2026-12-03

## Result

**PASS — generated patch behavior matches the intended Extended +1 architecture.**

Compared:

- baseline: stock FOLIP generated with **Force LOD8 enabled**
- candidate: FOLIP Extended generated with **LOD Detail Mode = Extended +1**

## Archive-level result

Both archives contain 420 payload files.

| Check | Result |
|---|---:|
| Files only in baseline | 0 |
| Files only in Extended +1 | 0 |
| Byte-identical files | **418** |
| Different files | **2** |

The only changed payloads are:

- `FOLIP - Master.esm`
- `FOLIP - Patch.esp`

All TexGen lists, generated materials, generated/rasterized textures and every other output file are byte-identical.

This is the desired architectural boundary: Extended +1 changes the patch records, not the asset-generation pipeline.

## Record inventory

### FOLIP - Master.esm

| Metric | Baseline | Extended +1 | Delta |
|---|---:|---:|---:|
| STAT records | 3,682 | 5,038 | **+1,356** |
| REFR records | 5,013 | 5,013 | 0 |
| CELL records | 1,187 | 1,187 | 0 |
| MSWP records | 591 | 591 | 0 |

### FOLIP - Patch.esp

| Metric | Baseline | Extended +1 | Delta |
|---|---:|---:|---:|
| STAT records | 242 | 457 | **+215** |
| REFR records | 17 | 17 | 0 |
| CELL records | 8 | 8 | 0 |

Total newly-required STAT overrides: **1,571**.

No non-STAT gameplay/reference record type gained or lost records.

## Common-record validation

For every STAT that exists in both baseline and Extended +1, the Extended MNAM assignment was compared against the exact policy transform:

```text
A B C D -> A A B D
A A C D -> A A A D
- B C D -> - B B D
```

where the input is the already-resolved Force-LOD8 baseline.

Results:

| Plugin | Common STATs checked | Correct Extended mapping | Mismatches |
|---|---:|---:|---:|
| FOLIP - Master.esm | 3,682 | **3,682** | **0** |
| FOLIP - Patch.esp | 242 | **242** | **0** |
| **Total** | **3,924** | **3,924** | **0** |

For all common STATs:

- record header flags are unchanged;
- all non-MNAM subrecords are unchanged;
- only MNAM changes where the policy requires it.

This is strong evidence that the implementation is isolated to LOD-slot assignment as designed.

## MNAM change distribution in common records

### FOLIP - Master.esm

| Changed levels | STAT count |
|---|---:|
| LOD8 + LOD16 | 1,883 |
| LOD16 only | 1,777 |
| LOD8 only | 7 |
| No change | 15 |

### FOLIP - Patch.esp

| Changed levels | STAT count |
|---|---:|
| LOD16 only | 226 |
| LOD8 + LOD16 | 16 |

The 15 unchanged Master STATs are valid no-op cases (for example records with no applicable Level0/Level1 source, or records whose outward assignment was already equivalent).

## Newly-added STAT override shapes

The 1,571 records that did not need an override in stock Force LOD8 but do need one in Extended +1 all fall into expected assignment shapes.

### FOLIP - Master.esm — 1,356 new STAT overrides

| Resulting shape | Count |
|---|---:|
| A, A, A | 986 |
| -, B, B | 228 |
| A, A, B | 142 |
| Unexpected shape | **0** |

### FOLIP - Patch.esp — 215 new STAT overrides

| Resulting shape | Count |
|---|---:|
| A, A, A | 83 |
| A, A, B | 132 |
| Unexpected shape | **0** |

This is consistent with Extended +1 needing to create overrides for records whose upstream/stock assignments were already acceptable to Force LOD8 but whose farther level now needs promotion.

## TES4 header differences

The TES4 records differ only as required by the extra STAT records.

The HEDR record count increases by exactly the number of additional STAT overrides:

- Master: +1,356
- Patch: +215

Master lists, ONAM data and other inspected TES4 subrecords remain unchanged.

## Plugin size impact

| Plugin | Baseline | Extended +1 | Increase |
|---|---:|---:|---:|
| FOLIP - Master.esm | 8,049,327 B | 9,937,780 B | +1,888,453 B (+23.46%) |
| FOLIP - Patch.esp | 349,028 B | 650,753 B | +301,725 B (+86.45%) |

The total ZIP grows only modestly because plugin record data compresses well:

- baseline ZIP: 111,493,240 B
- Extended +1 ZIP: 111,621,029 B
- increase: 127,789 B

## Policy impact

Across the generated Extended plugins:

- total STAT records: 5,495
- records newly added or changed relative to Force LOD8: **5,480**
- common STAT mapping mismatches against the intended policy: **0**
- unexpected new record types: **0**
- unrelated generated asset differences: **0**

## Conclusion

The first real Extended +1 generation behaves exactly as intended at the FOLIP patch layer.

Confirmed:

1. Extended +1 remains confined to STAT LOD assignments.
2. Existing common records follow the exact resolved-path remapping policy.
3. No record flags or unrelated STAT data are altered.
4. New overrides are created only where the new policy requires a record that stock Force LOD8 did not need to touch.
5. The extra TES4 record counts match those new STAT overrides exactly.
6. TexGen/material/texture output remains unchanged.

### Next test

No additional FOLIP regeneration is necessary unless the script changes.

The next meaningful validation stage is downstream:

1. install the Extended +1 FOLIP output;
2. run the normal TexGen / FO4LODGen object-LOD generation;
3. confirm generation completes without new errors;
4. compare generated BTO size/geometry and visually inspect LOD4->LOD8 and LOD8->LOD16 transitions;
5. benchmark representative scenes.

