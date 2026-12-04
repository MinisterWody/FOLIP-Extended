# FOLIP Extended — Architecture

**Status:** working design  
**Research baseline:** FOLIP 8.1 / `FOLIP-xEdit-Script` commit `df201f044530c8e464b607696ad7d98ed5703a29` (2026-11-22)

> **Configuration update — 2026-12-04:** the fixed-mode UI and `ApplyLODDetailMode` design in this document has been superseded by the cascading LOD8/LOD16 routing architecture in `ROUTING_UI_DESIGN.md`. Configurable LOD32 routing has been removed; Level3 remains exactly as resolved by normal FOLIP behavior. The FOLIP integration point, rule-resolution analysis, fake-static behavior, material/TexGen flow, MultiRefLOD boundaries and performance analysis remain applicable.

## 1. Purpose

FOLIP Extended adds optional object-LOD detail policies to the existing FOLIP xEdit patcher.

It does **not** create new LOD meshes. It changes which already-resolved LOD mesh path is written to each STAT `MNAM` level before normal FOLIP output generation.

The primary target is:

```text
Normal
LOD4  -> A
LOD8  -> B
LOD16 -> C

Extended +1
LOD4  -> A
LOD8  -> A
LOD16 -> B
```

where `A/B/C` are already-resolved paths, not inferred file names.

## 2. Why this belongs in the FOLIP patcher

FOLIP already resolves all relevant sources in `AssignLODModels`:

- existing STAT `MNAM` assignments;
- EditorID rules;
- model-path rules;
- plugin-specific `LODRules.json`;
- `UserRules.json`;
- automatic `_lod_0/_lod_1/_lod_2/_lod_3` discovery;
- Deep Scan matches;
- color-remapped/generated LOD variants;
- existing Force LOD8 behavior.

After that resolution, FOLIP has four strings:

```text
lod4
lod8
lod16
lod32
```

Those strings are later passed through FOLIP's existing material/TexGen processing and finally serialized into STAT `MNAM`.

This makes `AssignLODModels` the correct convergence point. FOLIP Extended should operate **after resolution but before change detection, material processing and output serialization**.

## 3. Confirmed upstream behavior

Current FOLIP implements Force LOD8 in three branches of `AssignLODModels`:

```pascal
if bForceLOD8 and (lod8 = '') and (lod4 <> '') then lod8 := lod4;
```

This proves that FOLIP already considers using a Level0 mesh at Level1 valid when Level1 is missing.

xLODGen also permits the same model path to be assigned to more than one object-LOD level. No duplicate NIF is required.

## 4. Modes

### 4.1 Normal

No transformation.

```text
A B C D -> A B C D
```

This mode must remain semantically equivalent to upstream FOLIP.

### 4.2 Force Missing LOD8

Preserves upstream Force LOD8 behavior:

```text
A B C D -> A B C D       if B exists
A - C D -> A A C D       if B is missing
```

### 4.3 Extended +1

Promotes each resolved level outward by one runtime band while leaving Level3 unchanged:

```text
A B C D -> A A B D
A - C D -> A A A D
A B - D -> A A B D
A - - D -> A A A D
```

The two promotions are independent:

- LOD4 can promote into LOD8 when LOD4 exists.
- The original LOD8 can promote into LOD16 even when LOD4 is absent.
- If original LOD8 is missing but LOD4 exists, LOD16 falls back to LOD4.

Examples:

```text
- B C D -> - B B D
- - C D -> - - C D
```

The feature never promotes a farther/less-detailed level inward; it only pushes an existing nearer level outward.

### 4.4 Future modes

Potential later modes:

- LOD8-only promotion: `A B C -> A A C`
- Maximum: `A B C -> A A A`
- size/category/reference-frequency filtered promotion

These are intentionally out of scope for the first implementation.

## 5. LOD32 policy

LOD32 / Level3 is outside the FOLIP Extended routing system and must remain untouched.

The script preserves the original FOLIP-resolved LOD32 path exactly. There is no LOD32 selector, route setting or preset behavior.

Reasons:

- the current project scope is improving LOD8 and LOD16 behavior;
- Level3 coverage and resource design require separate research;
- shifting LOD32 would significantly increase farthest-distance geometry cost;
- leaving it unchanged reduces compatibility risk.

## 6. Core implementation

The transformation should be centralized in one pure helper.

Recommended interface:

```pascal
procedure ApplyLODDetailMode(
    const mode: Integer;
    var lod4, lod8, lod16, lod32: string
);
```

The helper must snapshot original values before mutation.

Conceptual implementation:

```pascal
old4 := lod4;
old8 := lod8;
old16 := lod16;

case mode of
  LOD_DETAIL_NORMAL:
    ;

  LOD_DETAIL_FORCE8:
    if (lod8 = '') and (lod4 <> '') then
      lod8 := lod4;

  LOD_DETAIL_EXTENDED1:
    begin
      if old4 <> '' then
        lod8 := old4;

      if old8 <> '' then
        lod16 := old8
      else if old4 <> '' then
        lod16 := old4;
    end;
end;
```

`lod32` is never modified.

## 7. Required insertion order

Correct data path:

```text
existing MNAM / rules / asset scan
               |
               v
       Resolve A/B/C/D
               |
               v
      ApplyLODDetailMode
               |
               v
        change detection
               |
               v
  ProcessLODModel/material checks
               |
               v
         joLOD / joElements
               |
               v
        STAT MNAM output
               |
               v
      TexGen / FO4LODGen
```

The shift must happen before:

- comparison against original `olod4/olod8/olod16/olod32`;
- `ProcessLODModel`;
- storing values into `joLOD`.

Otherwise FOLIP may fail to create an override when the only change is the Extended policy, or fail to process the promoted resource.

## 8. Rule precedence

Current upstream rule precedence should remain intact.

FOLIP loads plugin-specific rules, then applies `UserRules.json` over the merged rules.

FOLIP Extended should not introduce a parallel global JSON map.

### 8.1 Per-rule override

A future/second-stage implementation should add an optional property:

```json
"loddetail": "inherit"
```

Accepted values:

```text
inherit
normal
force8
extended1
```

Default: `inherit`.

This is preferable to automatically exempting all UserRules because Deep Scan can itself write discovered matches into `UserRules.json`. Exempting every UserRule would make behavior change between the first and subsequent runs.

Resolution should be:

```text
global mode
   |
   +-- per-rule loddetail=inherit -> global mode
   |
   +-- explicit per-rule mode     -> per-rule mode
```

A user can therefore opt a problematic asset out with `loddetail=normal`.

## 9. UI design

Replace the existing binary Force LOD8 control with a single mutually-exclusive mode selector.

Recommended label:

```text
LOD Detail Mode: [ Normal                  v ]
                 [ Force Missing LOD8        ]
                 [ Extended +1               ]
```

Tooltip should explain:

- Normal = upstream behavior
- Force Missing LOD8 = existing FOLIP Force LOD8 behavior
- Extended +1 = LOD4 is also used for LOD8; original LOD8 is used for LOD16
- object LOD must be regenerated afterward
- Extended +1 costs additional geometry/performance

## 10. Settings migration

Current FOLIP stores:

```json
"ForceLOD8": "True/False"
```

FOLIP Extended should store:

```json
"LODDetailMode": "0/1/2"
```

Migration:

```text
if LODDetailMode exists:
    use it
else if ForceLOD8 == True:
    mode = Force Missing LOD8
else:
    mode = Normal
```

For interoperability with upstream FOLIP, continue writing `ForceLOD8=True` only when the selected mode is Force Missing LOD8. Extended +1 should write `ForceLOD8=False`.

## 11. Fake statics

FOLIP uses `AssignLODModels` for normal STATs and for objects used to create fake statics.

Because the transformation occurs inside `AssignLODModels`, fake statics automatically receive the same detail policy.

No separate fake-static implementation is needed.

## 12. MultiRefLOD

Do not modify MultiRefLOD.

FOLIP's MultiRefLOD machinery operates on references/linking behavior and group LOD ownership. FOLIP Extended changes only the resolved `MNAM` slots of applicable base objects.

The ownership boundary should remain:

- FOLIP Extended: base-object LOD slot policy
- existing FOLIP MultiRefLOD: reference grouping/override behavior
- xLODGen: final BTO construction

## 13. Is Full LOD

Do not alter `IsFullLOD` handling.

FOLIP already decides when a reference should remain Full LOD, when the flag can be removed, and when MultiRefLOD workarounds are needed.

Extended object-LOD detail should only affect objects that reach the normal object-LOD assignment path.

## 14. Color remaps

Do not infer filenames during promotion.

If the resolver returns:

```text
lod4 = some_color_variant_lod_0.nif
lod8 = some_color_variant_lod_1.nif
```

Extended should simply copy those resolved strings:

```text
lod8  = original lod4 path
lod16 = original lod8 path
```

This automatically preserves FOLIP's color-remap generation logic.

## 15. Deep Scan

Extended must operate on the result of Deep Scan, not before it.

Deep Scan may discover a valid LOD mesh and persist it into UserRules. Because detail promotion operates after resolution, the discovered path is treated exactly like any other resolved LOD path.

This is why the mode should not be implemented by filename rewriting.

## 16. Materials / TexGen

No new texture system is required.

FOLIP already calls `ProcessLODModel` for selected LOD models and builds its existing material/TexGen support lists.

The promoted model must flow through that same code.

Using the same mesh path in multiple levels does not require duplicate TexGen resources.

## 17. Diagnostics

Add counters for:

```text
objects processed
objects changed by policy
LOD8 promoted from LOD4
LOD16 promoted from original LOD8
LOD16 filled from LOD4 fallback
objects skipped because LOD4 is missing
objects with explicit per-rule overrides
```

Recommended end-of-run message:

```text
FOLIP Extended:
  Mode: Extended +1
  STATs promoted: 4213
  LOD8 <- LOD4: 4213
  LOD16 <- original LOD8: 3479
  LOD16 <- LOD4 fallback: 734
```

Optional detailed TSV/CSV reporting can be added later.

## 18. Compatibility

The implementation should remain compatible with:

- FOLIP-provided LOD assets;
- vanilla STAT LOD assignments;
- mod-provided LOD assets;
- plugin-specific FOLIP rule files;
- UserRules;
- Deep Scan;
- color-remap generated models;
- material swaps;
- fake statics;
- existing TexGen rules;
- normal FO4LODGen/xLODGen generation.

No direct modifications are required to:

- xLODGen;
- BTO files;
- atlas generation;
- terrain LOD;
- runtime engine code.

## 19. Performance model

Extended +1 trades geometry complexity for distance quality.

Example:

```text
Normal:
LOD4  800 tris
LOD8  250 tris
LOD16  80 tris

Extended:
LOD4  800 tris
LOD8  800 tris
LOD16 250 tris
```

Expected costs:

- larger generated BTO geometry;
- more vertex/index data;
- greater GPU geometry work;
- potentially more VRAM/streaming pressure;
- longer LOD generation;
- possibly larger disk footprint.

The cost is not equivalent to rendering full models at larger INI distances because xLODGen still batches compatible object LOD geometry.

Repeated kit pieces are a primary risk because reference frequency can dominate total geometry.

## 20. Test strategy

### 20.1 Phase 1 — parity refactor

Before Extended +1 is enabled:

1. centralize upstream Force LOD8 into the helper;
2. run Normal and compare against stock upstream;
3. run Force Missing LOD8 and compare against stock upstream Force LOD8.

Expected result: semantically identical STAT assignments.

### 20.2 Pure mapping tests

Test every combination:

```text
A B C D
A B - D
A - C D
A - - D
- B C D
- - C D
- - - D
```

Verify all modes.

### 20.3 Integration tests

Verify:

- existing STAT with all levels;
- vanilla STAT with only some levels;
- explicit EditorID rule;
- explicit model-path rule;
- Deep Scan discovered model;
- color-remap model;
- fake static;
- IsFullLOD case;
- MultiRefLOD case;
- material swap case;
- no-LOD rule / HasDistantLOD false.

### 20.4 Output comparison

Compare:

- generated FOLIP patch records;
- `joElements.json`;
- TexGen rule files;
- selected resource paths;
- FO4LODGen logs;
- BTO sizes/counts.

### 20.5 In-game tests

Benchmark fixed scenes in:

- dense Boston;
- long Commonwealth sightline;
- Far Harbor;
- Nuka-World;
- repeated architecture/rock kit area.

Capture:

- average FPS;
- frame-time distribution / 1% lows;
- GPU utilization;
- VRAM;
- visible transition improvement;
- missing/stuck LOD;
- alpha/material artifacts.

## 21. Development sequence

1. Preserve exact upstream baseline.
2. Add mode constants + `iLODDetailMode`.
3. Add pure `ApplyLODDetailMode`.
4. Route existing Force LOD8 behavior through helper.
5. Verify Normal/Force8 parity.
6. Add Extended +1 mapping.
7. Add UI selector and settings migration.
8. Add summary counters.
9. Add per-rule `loddetail` override.
10. Run full FOLIP integration tests.
11. Generate LOD and benchmark in game.
12. Publish beta.
13. Consider upstream PR once stable.

## 22. Release model

FOLIP Extended should remain a script-focused project.

It should **not** redistribute FOLIP's mesh library.

Recommended release contents:

```text
FOLIP Extended.pas
README / instructions
license + upstream attribution
optional rule examples
```

Users install official FOLIP and its supporting resources, then use the Extended script in the normal FOLIP generation workflow.

## 23. Maintenance strategy

Every release should record:

- FOLIP release tested;
- upstream xEdit-script commit;
- xEdit version tested;
- FO4LODGen version tested.

Keep implementation changes isolated so rebasing can follow:

```text
upstream/FOLIP.pas
        |
        +-- minimal FOLIP Extended policy changes
```

Avoid broad formatting/refactoring of upstream code.

## 24. Acceptance criteria for v0.1

- Normal mode matches upstream behavior.
- Force Missing LOD8 matches upstream behavior.
- Extended +1 passes the fallback matrix.
- LOD32 remains untouched for every FOLIP Extended route and preset.
- No NIF duplication/renaming is required.
- No new texture system is introduced.
- Promoted paths are visible to change detection and material processing.
- Fake statics receive the selected policy.
- no-LOD / `hasdistantlod=false` rules remain disabled.
- Deep Scan behavior is repeatable.
- MultiRefLOD and IsFullLOD behavior are unchanged.
- Commonwealth/Far Harbor/Nuka-World LOD generation completes without new errors.
- Performance/output-size impact is documented before public release.

## 25. Primary references

- FOLIP: https://www.nexusmods.com/fallout4/mods/61884
- FOLIP generation instructions: https://www.nexusmods.com/fallout4/articles/4162
- FOLIP xEdit Script: https://github.com/DoubleYouC/FOLIP-xEdit-Script
- xLODGen/DynDOLOD Object LOD: https://dyndolod.info/Help/Object-LOD
- xLODGen/DynDOLOD mesh rules: https://dyndolod.info/Help/Mesh-Mask-Reference-Rules
- FO4LODGen support thread: https://stepmodifications.org/forum/topic/17508-fo4lodgen/page/10/
