# Normal-Mode Parity Test — 2026-12-03

## Result

**PASS — byte-for-byte payload parity.**

Compared:

- stock FOLIP output: `FOLIP Output.zip`
- FOLIP Extended output with **LOD Detail Mode = Normal**: `FOLIP extended Output.zip`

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

Because the corresponding files are byte-identical, both runs produced:

```text
FOLIP - Master.esm
SHA-256 8c318792a58df74b6c1a9159e5989ce1c5469d38d60ed83a3f4cb41b4f79d1f7

FOLIP - Patch.esp
SHA-256 56bd2e315eb646a655e65430b5eaa03afe8f30852853def66944e92be67c00a9
```

## Why the ZIP hashes differ

The two ZIP containers themselves are not byte-identical:

```text
FOLIP extended Output.zip
SHA-256 bc531563996fcead4959b7dfaf6a6b9c6c15dac69bddfc4a1a1a3bb42ab6a275

FOLIP Output.zip
SHA-256 b4aba1c254d9943c6209eae3863e974250e6a9359a6440e32a37b9b1e537400e
```

This is expected because they were generated at different times.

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

Therefore the container-level hash difference is attributable to ZIP entry timestamps rather than generated FOLIP content.

## Acceptance-gate impact

The architecture requirement:

> Normal mode matches upstream behavior.

is satisfied at the strongest practical level available from generated output: **all generated payload files are byte-for-byte identical**.

The next parity gate is stock **Force LOD8** versus FOLIP Extended **Force Missing LOD8**, followed by the first Extended +1 functional test.
