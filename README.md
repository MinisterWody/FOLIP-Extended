# FOLIP Extended

**Experimental high-detail object LOD assignment extension for Fallout 4 / FOLIP.**

FOLIP Extended extends the FOLIP xEdit patcher with configurable object-LOD routing policies that can push existing detail into farther distance bands **without copying or renaming NIFs and without modifying xLODGen**.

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

LOD8, LOD16 and LOD32 can now be routed independently. The UI only exposes combinations that remain monotonic with distance, so an inconsistent detail hierarchy cannot be selected.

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
- Keep Normal behavior equivalent to upstream FOLIP
- Keep legacy Force LOD8 behavior available
- Preserve the tested Extended +1 mapping
- Allow arbitrary consistent LOD8 / LOD16 / LOD32 routing
- Make inconsistent routing impossible to select in the UI
- Make the change easy to rebase against upstream FOLIP

## Routing

Each target level exposes only compatible options such as:

- `Normal`
- `Use LODx if missing`
- `Always use LODx`

Convenience presets populate the same routing engine:

| Preset | LOD8 | LOD16 | LOD32 |
|---|---|---|---|
| Normal | Normal | Normal | Normal |
| Force Missing LOD8 | Fill from LOD4 | Normal | Normal |
| Fill Missing Chain | Fill from LOD4 | Fill from LOD8 | Fill from LOD16 |
| Extended LOD8 | Replace with LOD4 | Normal | Normal |
| Extended +1 | Replace with LOD4 | Replace with LOD8 | Normal |
| Maximum Detail | Replace with LOD4 | Replace with LOD4 | Replace with LOD4 |

The cascading selectors currently expose all **43** coherent route triples out of 105 raw combinations. Missing-source edge cases are handled by a runtime monotonic safety clamp rather than hiding valid route choices.

## Architecture

The intended integration point is FOLIP's existing `AssignLODModels` function, after FOLIP has resolved all source/rule candidates but before change detection, material processing and STAT `MNAM` serialization.

This keeps FOLIP Extended as a **policy layer**, not a new LOD generator.

See `docs/ARCHITECTURE.md` for the core FOLIP integration design and `docs/ROUTING_UI_DESIGN.md` for the configurable routing architecture.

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
