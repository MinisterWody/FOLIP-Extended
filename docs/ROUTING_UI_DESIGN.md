# Configurable LOD Routing — Design Specification

**Status:** implementation design  
**Date:** 2026-12-04  
**Replaces:** fixed `LODDetailMode` enum as the primary configuration model.

## Goal

Allow users to configure LOD8, LOD16 and LOD32 independently while making inconsistent detail routing impossible to select in the UI.

The UI must never enter a state where a farther distance band can resolve to a more detailed source mesh than the preceding band.

No validation warning or disabled Start button should be required during normal use: invalid choices are simply not present.

## Routing model

LOD4 remains the immutable source anchor. Each farther target has one route policy:

- LOD8
- LOD16
- LOD32

Each route is one of:

- `Normal`
- `Use LODx if missing`
- `Always use LODx`

Only source tiers closer than the target are eligible.

### Source semantics

Routes read from the **original resolved source tiers**, not from already-remapped target values.

Example:

```text
Original: LOD4=A, LOD8=B, LOD16=C, LOD32=D

LOD8  = Always LOD4
LOD16 = Always LOD8
LOD32 = Always LOD16

Result: A, A, B, C
```

LOD16 reads original LOD8 (`B`), not the already-remapped LOD8 output (`A`).

### Missing requested source

When a selected source tier is absent, source lookup falls back toward more-detailed original tiers.

Example:

```text
Original: LOD4=A, LOD8=missing, LOD16=C

LOD16 = Always LOD8
Result LOD16 = A
```

This preserves the already-tested Extended +1 behavior.

If no eligible source exists:

- `Always use LODx` preserves the target's normal resolved value at runtime rather than deleting valid upstream data.
- `Use LODx if missing` leaves a missing target missing.

For **UI consistency filtering**, a Replace route with no available source is treated as unresolved rather than target-preserving. This prevents a rare missing-source edge case from incorrectly hiding an otherwise coherent route such as `LOD8<-LOD4, LOD16<-LOD4, LOD32<-LOD8`.

After runtime routing, an adjacent-band safety clamp ensures that target preservation can never create an actual detail inversion. If a farther resolved band becomes more detailed than the nearer band only because a requested source was absent, the farther band reuses the nearer band's resolved mesh.

## Route encoding

Use stable integer route IDs:

```text
0 = Normal
1 = Fill from LOD4
2 = Replace from LOD4
3 = Fill from LOD8
4 = Replace from LOD8
5 = Fill from LOD16
6 = Replace from LOD16
```

Odd non-zero IDs are Fill Missing.
Even non-zero IDs are Replace.
Source level is `(route - 1) div 2`.

## UI

Replace the single LOD Detail Mode selector with:

```text
LOD Routing Preset: [ Extended +1 ▼ ]

LOD8:   [ Always use LOD4       ▼ ]
LOD16:  [ Always use LOD8       ▼ ]
LOD32:  [ Normal                ▼ ]
```

Each combo contains only choices that are compatible with all preceding selections.

### Candidate options by target before filtering

LOD8:

```text
Normal
Use LOD4 if missing
Always use LOD4
```

LOD16:

```text
Normal
Use LOD8 if missing
Always use LOD8
Use LOD4 if missing
Always use LOD4
```

LOD32:

```text
Normal
Use LOD16 if missing
Always use LOD16
Use LOD8 if missing
Always use LOD8
Use LOD4 if missing
Always use LOD4
```

## Consistency rule

A configuration is consistent when, for every possible original LOD availability pattern:

> whenever two adjacent output bands both resolve to meshes, the farther band's source tier is not more detailed than the nearer band's source tier.

There are only four original source tiers and therefore only 16 availability patterns.

The UI should evaluate candidate routes exhaustively against all 16 states.

For LOD16 candidates:

```text
IsRoutePairMonotonic(LOD8 route, candidate LOD16 route)
```

For LOD32 candidates:

```text
IsRoutePairMonotonic(LOD16 route, candidate LOD32 route)
```

Because both adjacent pairs are monotonic, the complete chain is monotonic.

This is stricter and more correct than comparing only a route's maximum possible detail, because Fill Missing policies are conditional.

## Cascading behavior

Changing LOD8 immediately rebuilds LOD16's available options and then LOD32's.

Changing LOD16 immediately rebuilds LOD32.

Changing LOD32 only updates preset detection.

An invalid downstream selection never remains visible.

### Automatic clamping

If an upstream change makes the current downstream route unavailable:

1. preserve the same behavior (Fill or Replace) if possible;
2. choose the nearest less-detailed valid source;
3. otherwise fall back to Normal.

Example:

```text
Before:
LOD8  = Always LOD4
LOD16 = Always LOD4

User changes:
LOD8 = Normal

LOD16 automatically becomes:
Always LOD8
```

No error state is shown.

## Presets

Presets are convenience macros only. They are not separate execution modes.

Recommended presets:

### Normal

```text
LOD8  Normal
LOD16 Normal
LOD32 Normal
```

### Force Missing LOD8

```text
LOD8  Use LOD4 if missing
LOD16 Normal
LOD32 Normal
```

### Fill Missing Chain

```text
LOD8  Use LOD4 if missing
LOD16 Use LOD8 if missing
LOD32 Use LOD16 if missing
```

### Extended LOD8

```text
LOD8  Always use LOD4
LOD16 Normal
LOD32 Normal
```

### Extended +1

```text
LOD8  Always use LOD4
LOD16 Always use LOD8
LOD32 Normal
```

### Maximum Detail

```text
LOD8  Always use LOD4
LOD16 Always use LOD4
LOD32 Always use LOD4
```

Any manual change that does not match a preset displays `Custom`.

## Settings

New settings:

```json
"LOD8Route": 2,
"LOD16Route": 4,
"LOD32Route": 0
```

### Migration

If the new route settings exist, use them.

Otherwise migrate:

- old Normal -> 0 / 0 / 0
- old Force Missing LOD8 -> 1 / 0 / 0
- old Extended +1 -> 2 / 4 / 0

If only upstream `ForceLOD8=True` exists, migrate to 1 / 0 / 0.

After loading, normalize the route chain with the same monotonicity rules used by the UI. This protects against manually edited or stale JSON settings without exposing an invalid UI state.

For compatibility, continue writing legacy keys:

- exact Normal -> `LODDetailMode=0`, `ForceLOD8=False`
- exact Force Missing LOD8 -> `LODDetailMode=1`, `ForceLOD8=True`
- exact Extended +1 -> `LODDetailMode=2`, `ForceLOD8=False`
- all other custom routes -> `LODDetailMode=0`, `ForceLOD8=False`

## Core execution

Replace `ApplyLODDetailMode` with:

```text
ApplyLODRouting(
    LOD8Route,
    LOD16Route,
    LOD32Route,
    lod4,
    lod8,
    lod16,
    lod32
)
```

The function snapshots all four already-resolved paths before applying any route.

Each route reads only from the snapshots during normal routing. A final adjacent-band safety clamp may reuse the already-resolved nearer output only when missing-source preservation would otherwise create a detail inversion.

The call remains at the existing convergence point:

```text
FOLIP resolution
    -> ApplyLODRouting
    -> change detection
    -> ProcessLODModel
    -> joLOD / STAT MNAM output
```

## Tests

### Pure route tests

Verify:

- Normal identity.
- legacy Force LOD8 parity.
- current Extended +1 parity.
- Maximum Detail.
- every Fill Missing behavior.
- source fallback when requested source is absent.
- target preservation when Replace has no source.
- immutable original-source semantics.

### Exhaustive UI-validity tests

Enumerate every raw route triple:

```text
LOD8:  3 candidates
LOD16: 5 candidates
LOD32: 7 candidates
= 105 raw triples
```

For each triple, simulate all 16 availability states and classify it as monotonic or inconsistent.

The reference implementation currently yields **43 monotonic route triples** under these semantics.

Then verify:

- all 43 valid triples can be reached through cascading selectors;
- no inconsistent triple can be produced;
- clamping always returns a valid triple;
- every preset is valid.

### Regression tests

Verify route presets reproduce:

- upstream Normal;
- upstream Force LOD8;
- the already-tested Extended +1 mapping.

## Non-goals

- Per-record UI routing.
- Per-rule route overrides in this revision.
- Geometry-aware automatic route selection.
- Runtime switching.
- Altering xLODGen/FO4LODGen.

Those can be layered on top of the routing model later.
