# FOLIP Extended — LOD8/LOD16 Routing UI Design

**Status:** implemented design  
**Updated:** 2026-12-04

## Goal

Allow users to configure **LOD8 and LOD16** independently while making inconsistent detail routing impossible to select in the UI.

LOD32 is deliberately excluded from FOLIP Extended routing. The original FOLIP-resolved LOD32 assignment is always preserved.

## Routing model

FOLIP first resolves the normal four source paths:

```text
LOD4  = A
LOD8  = B
LOD16 = C
LOD32 = D
```

FOLIP Extended then applies routing only to the LOD8 and LOD16 targets.

Each configurable route has one of three behaviors:

- **Normal** — keep the target exactly as FOLIP resolved it.
- **Fill Missing** — keep an existing target; otherwise use the requested nearer source.
- **Replace** — prefer the requested nearer source even when the target already exists.

Sources are always read from the **immutable original resolved tiers**, not from already-routed output.

Example:

```text
LOD8  = Always use LOD4
LOD16 = Always use LOD8
```

For original `A B C D`, the result is:

```text
A A B D
```

LOD16 uses the original `B`, not the already-routed LOD8 value `A`.

## Missing-source fallback

When a selected source is absent, routing falls back toward more-detailed original tiers.

Example:

```text
Original: A - C D
LOD16: Always use LOD8
```

LOD8 is missing, so the route falls back to original LOD4:

```text
LOD16 = A
```

For **Replace**, if the requested source and all of its more-detailed fallbacks are missing, runtime behavior preserves an existing target instead of deleting valid upstream data.

## Monotonicity rule

A farther configurable band must never resolve to a more detailed source rank than the nearer configurable band.

Conceptually:

```text
rank(LOD16 output) >= rank(LOD8 output)
```

where:

```text
LOD4  rank = 0
LOD8  rank = 1
LOD16 rank = 2
```

The UI only exposes choices that satisfy this rule across every original LOD4/LOD8/LOD16 availability state.

## UI

```text
Object LOD Routing

Preset: [ Normal                    ▼ ]
LOD8:   [ Normal                    ▼ ]
LOD16:  [ Normal                    ▼ ]
```

LOD8 choices:

- Normal
- Use LOD4 if missing
- Always use LOD4

LOD16 choices are generated dynamically from the selected LOD8 route and may include:

- Normal
- Use LOD8 if missing
- Always use LOD8
- Use LOD4 if missing
- Always use LOD4

Choices that would create an inconsistent hierarchy are not shown.

## Cascading selectors

Changing LOD8 immediately rebuilds LOD16.

If the current LOD16 route becomes invalid, the script keeps its Fill/Replace behavior where possible and moves the requested source toward the nearest less-detailed valid source.

Example:

```text
Before:
LOD8  = Always LOD4
LOD16 = Always LOD4

User changes LOD8 to Normal.

LOD16 becomes:
Always LOD8
```

This avoids invalid intermediate states and warning-based validation.

## Coherent route space

Raw candidate counts:

```text
LOD8:  3
LOD16: 5
       ─
       15 raw pairs
```

Exhaustive availability-state validation yields **11 coherent route pairs**.

The reference tests verify that:

- all 11 coherent pairs are reachable through the cascading selectors;
- no inconsistent pair is reachable;
- runtime output remains monotonic;
- LOD32 is unchanged for every valid route pair.

## Presets

Presets are convenience mappings onto the same route engine.

### Normal

```text
LOD8  Normal
LOD16 Normal
```

### Force Missing LOD8

```text
LOD8  Use LOD4 if missing
LOD16 Normal
```

This preserves upstream FOLIP Force LOD8 semantics.

### Fill Missing Chain

```text
LOD8  Use LOD4 if missing
LOD16 Use LOD8 if missing
```

### Extended LOD8

```text
LOD8  Always use LOD4
LOD16 Normal
```

### Extended +1

```text
LOD8  Always use LOD4
LOD16 Always use LOD8
```

This is the already validated Extended +1 policy.

### Maximum Detail

```text
LOD8  Always use LOD4
LOD16 Always use LOD4
```

### Custom

`Custom` is a derived display state when the current pair does not match a named preset. It is not an actionable routing mode.

## Settings

Current settings:

```json
{
  "LOD8Route": 0,
  "LOD16Route": 0
}
```

Legacy migration remains supported:

- old `LODDetailMode=Normal` -> Normal / Normal
- old `LODDetailMode=Force8` -> Fill LOD8 from LOD4 / Normal
- old `LODDetailMode=Extended1` -> Replace LOD8 with LOD4 / Replace LOD16 with LOD8
- upstream `ForceLOD8=True` -> Force Missing LOD8

Older `LOD32Route` values are intentionally ignored. When user settings are saved, the obsolete key is removed.

Legacy compatibility keys continue to be written conservatively:

- exact Force Missing LOD8 -> `ForceLOD8=True`
- exact Extended +1 -> legacy `LODDetailMode=Extended1`
- custom route pairs -> legacy mode Normal / `ForceLOD8=False`

## Runtime application

Conceptual flow:

```text
FOLIP resolves LOD4/8/16/32
            |
            v
snapshot immutable original tiers
            |
            v
route LOD8
            |
            v
route LOD16
            |
            v
monotonic safety clamp
            |
            v
LOD32 remains original
            |
            v
normal FOLIP change detection / materials / TexGen / output
```

## Test strategy

The executable reference model in `tests/test_lod_routing.py` checks:

- upstream Force LOD8 mapping;
- Extended +1 mapping;
- immutable original-source semantics;
- Fill Missing Chain;
- Maximum Detail stopping at LOD16;
- Replace missing-source preservation;
- all 11 coherent route pairs;
- selector reachability;
- route clamping;
- runtime monotonicity;
- LOD32 preservation for every valid route pair;
- all presets.

## Non-goals

- Configurable LOD32 routing.
- Per-record UI routing.
- Per-rule route overrides in this revision.
- Geometry-aware automatic route selection.
- Runtime switching.
- Altering xLODGen/FO4LODGen.

Those can be explored separately without expanding the current LOD8/LOD16 router.
