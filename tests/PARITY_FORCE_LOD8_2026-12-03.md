# Force LOD8 Parity Test — 2026-12-03

## Result

**PASS — byte-for-byte payload parity.**

Compared:

- stock FOLIP output generated with **Force LOD8 enabled**
- FOLIP Extended output generated with **LOD Detail Mode = Force Missing LOD8**

## Archive inventory

| Check | Result |
|---|---:|
| Files in stock output | 420 |
| Files in Extended output | 420 |
| Files only in stock | 0 |
| Files only in Extended | 0 |
| Common files | 420 |
| Common files with identical bytes | **420** |
| Common files with different bytes | **0** |

Every generated payload file is byte-identical.

This includes:

- `FOLIP - Master.esm`
- `FOLIP - Patch.esp`
- all generated TexGen rule lists
- generated materials
- generated/rasterized textures
- all other files present in the FOLIP output archive

## Plugin hashes

```text
FOLIP - Master.esm
SHA-256 8c318792a58df74b6c1a9159e5989ce1c5469d38d60ed83a3f4cb41b4f79d1f7

FOLIP - Patch.esp
SHA-256 56bd2e315eb646a655e65430b5eaa03afe8f30852853def66944e92be67c00a9
```

## ZIP-container difference

The two ZIP container hashes differ because the two runs were created at different times.

Metadata comparison:

| ZIP-entry property | Differences |
|---|---:|
| CRC | 0 |
| compressed size | 0 |
| uncompressed size | 0 |
| compression method | 0 |
| external attributes | 0 |
| create system | 0 |
| flag bits | 0 |
| timestamp | 420 |

The generated FOLIP payload is therefore identical; only ZIP entry timestamps differ.

## Acceptance-gate impact

The compatibility requirement:

> FOLIP Extended “Force Missing LOD8” preserves upstream FOLIP Force LOD8 behavior.

is satisfied at the strongest practical level available from generated output: **all generated payload files are byte-for-byte identical**.

A separate Normal-mode full generation is intentionally not required because these runs are expensive and the Normal policy is a no-op in `ApplyLODDetailMode`. It remains statically covered by the reference policy tests.

The next meaningful generation should test the actual new behavior: **Extended +1**.
