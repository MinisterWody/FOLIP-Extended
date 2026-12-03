# FOLIP Extended

**Experimental high-detail object LOD assignment extension for Fallout 4 / FOLIP.**

FOLIP Extended extends the FOLIP xEdit patcher with optional policies that push existing object-LOD detail one distance band farther **without copying or renaming NIFs and without modifying xLODGen**.

## Core idea

Normal resolved assignments:

```text
LOD4  -> A
LOD8  -> B
LOD16 -> C
```

Extended +1:

```text
LOD4  -> A
LOD8  -> A
LOD16 -> B
```

The feature operates on **already-resolved LOD mesh paths**, so it can work with vanilla assignments, FOLIP assets, mod-provided LOD, explicit FOLIP rules, Deep Scan matches, and color-remapped/generated variants.

LOD32 / Level 3 is intentionally left unchanged.

## Project status

Research / early implementation.

The current research baseline is:

- FOLIP 8.1
- FOLIP xEdit Script upstream commit `df201f044530c8e464b607696ad7d98ed5703a29` (2026-11-22)
- Fallout 4 object LOD generated through the normal FOLIP + TexGen + FO4LODGen/xLODGen workflow

## Design goals

- No duplicated FOLIP NIFs
- No new texture system
- No xLODGen fork
- Preserve FOLIP rule resolution and material/TexGen handling
- Preserve fake statics, Deep Scan, color remaps, enable-parent handling and MultiRefLOD
- Keep Normal mode equivalent to upstream FOLIP
- Keep legacy Force LOD8 behavior available
- Provide a clean Extended +1 mode
- Make the change easy to rebase against upstream FOLIP

## Planned modes

| Mode | LOD4 | LOD8 | LOD16 | LOD32 |
|---|---|---|---|---|
| Normal | A | B | C | D |
| Force Missing LOD8 | A | A only if B is missing | C | D |
| Extended +1 | A | A | B, otherwise A | D |

## Architecture

The intended integration point is FOLIP's existing `AssignLODModels` function, after FOLIP has resolved all source/rule candidates but before change detection, material processing and STAT `MNAM` serialization.

This keeps FOLIP Extended as a **policy layer**, not a new LOD generator.

See `docs/ARCHITECTURE.md` for the working design.

## Dependencies

FOLIP Extended is intended to require the normal FOLIP toolchain rather than redistribute FOLIP's asset library:

- Far Object LOD Improvement Project (FOLIP)
- FOLIP xEdit Script package / auxiliary resources
- FO4LODGen Resources
- TexGen / FO4LODGen as required by the normal FOLIP workflow

## Upstream

FOLIP xEdit Script:
https://github.com/DoubleYouC/FOLIP-xEdit-Script

The upstream script is MIT licensed. Derived source in this repository retains the upstream copyright/license notice; see `THIRD_PARTY_NOTICES.md`.

## License

Project-specific additions are MIT licensed. See `LICENSE`.
