# FOLIP Extended

**Experimental high-detail object LOD assignment extension for Fallout 4 / FOLIP.**

FOLIP Extended extends the FOLIP xEdit patcher with configurable object-LOD routing policies for **LOD8 and LOD16**. It can push already-resolved nearer LOD resources into those farther distance bands without copying or renaming NIFs and without modifying xLODGen.

**LOD32 is intentionally outside the configurable router and remains exactly as resolved by normal FOLIP behavior.**

## Core idea

Normal resolved assignments:

```text
LOD4  -> A
LOD8  -> B
LOD16 -> C
LOD32 -> D
```

Extended +1:

```text
LOD4  -> A
LOD8  -> A
LOD16 -> B
LOD32 -> D
```

The feature operates on **already-resolved LOD mesh paths**, so it can work with vanilla assignments, FOLIP assets, mod-provided LOD, explicit FOLIP rules, Deep Scan matches, and color-remapped/generated variants.

## Project status

Research / early implementation.

Current research baseline:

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
- Allow arbitrary consistent LOD8 / LOD16 routing
- Make inconsistent routing impossible to select in the UI
- Leave LOD32 untouched
- Make the change easy to rebase against upstream FOLIP

## Routing

Each configurable target exposes only compatible options:

- `Normal`
- `Use LODx if missing`
- `Always use LODx`

The LOD16 selector is rebuilt from the selected LOD8 policy so inconsistent detail ordering cannot be entered.

Convenience presets populate the same routing engine:

| Preset | LOD8 | LOD16 |
|---|---|---|
| Normal | Normal | Normal |
| Force Missing LOD8 | Fill from LOD4 | Normal |
| Fill Missing Chain | Fill from LOD4 | Fill from LOD8 |
| Extended LOD8 | Replace with LOD4 | Normal |
| Extended +1 | Replace with LOD4 | Replace with LOD8 |
| Maximum Detail | Replace with LOD4 | Replace with LOD4 |

The cascading selectors expose all **11 coherent route pairs** out of 15 raw LOD8/LOD16 combinations.

Missing-source edge cases preserve valid upstream target data, and a runtime monotonic safety clamp remains as a final guard.

## LOD32 policy

LOD32 / Level3 is not configurable in FOLIP Extended.

The script preserves the original FOLIP-resolved LOD32 assignment unchanged. Older `LOD32Route` settings are ignored and removed from UserSettings when settings are saved.

## Architecture

The integration point is FOLIP's existing `AssignLODModels` function, after FOLIP has resolved all source/rule candidates but before change detection, material processing and STAT `MNAM` serialization.

This keeps FOLIP Extended as a **policy layer**, not a new LOD generator.

See `docs/ARCHITECTURE.md` for the core FOLIP integration design and `docs/ROUTING_UI_DESIGN.md` for the configurable routing model.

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
