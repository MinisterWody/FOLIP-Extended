"""Reference tests for configurable FOLIP Extended LOD routing.

This models the intended Pascal implementation in src/FOLIP_Extended.pas.
It exhaustively checks every source-availability state and every raw route
triple so the UI can expose all consistent configurations and no inconsistent
ones.
"""

from itertools import product

NORMAL = 0
FILL4 = 1
REPLACE4 = 2
FILL8 = 3
REPLACE8 = 4
FILL16 = 5
REPLACE16 = 6

BEHAVIOR_NORMAL = 0
BEHAVIOR_FILL = 1
BEHAVIOR_REPLACE = 2


def behavior(route):
    if route == NORMAL:
        return BEHAVIOR_NORMAL
    return BEHAVIOR_FILL if route % 2 else BEHAVIOR_REPLACE


def source_level(route):
    return -1 if route == NORMAL else (route - 1) // 2


def make_route(route_behavior, source):
    if route_behavior == BEHAVIOR_NORMAL:
        return NORMAL
    return source * 2 + (1 if route_behavior == BEHAVIOR_FILL else 2)


def state_has(state, level):
    return bool(state & (1 << level))


def fallback_source_rank(state, source):
    """Use requested original tier, then progressively more detailed tiers."""
    while source >= 0:
        if state_has(state, source):
            return source
        source -= 1
    return -1


def resolve_rank(state, target, route):
    own = target if state_has(state, target) else -1

    if route == NORMAL:
        return own

    source = fallback_source_rank(state, source_level(route))

    if behavior(route) == BEHAVIOR_FILL:
        return own if own >= 0 else source

    # For UI consistency, a Replace route with no available source is treated
    # as unresolved. Runtime application preserves the target and then applies
    # a monotonic safety clamp; that fallback must not make a logically valid
    # route disappear from the selector.
    return source


def route_compatible_with_target(target, route):
    return route == NORMAL or source_level(route) < target


def pair_is_monotonic(near_target, near_route, far_target, far_route):
    for state in range(16):
        near = resolve_rank(state, near_target, near_route)
        far = resolve_rank(state, far_target, far_route)

        if near >= 0 and far >= 0 and far < near:
            return False

    return True


def triple_is_valid(r8, r16, r32):
    return (
        route_compatible_with_target(1, r8)
        and route_compatible_with_target(2, r16)
        and route_compatible_with_target(3, r32)
        and pair_is_monotonic(0, NORMAL, 1, r8)
        and pair_is_monotonic(1, r8, 2, r16)
        and pair_is_monotonic(2, r16, 3, r32)
    )


def apply_route(target_level, target_value, route, originals):
    if route == NORMAL:
        return target_value, target_level if target_value else -1

    src = source_level(route)
    source_value = ""
    source_rank = -1

    while src >= 0:
        if originals[src]:
            source_value = originals[src]
            source_rank = src
            break
        src -= 1

    if behavior(route) == BEHAVIOR_FILL:
        if target_value:
            return target_value, target_level
        return source_value, source_rank

    # Runtime Replace preserves an existing target if no routed source exists.
    if source_value:
        return source_value, source_rank
    return target_value, target_level if target_value else -1


def apply_routes(r8, r16, r32, lod4="", lod8="", lod16="", lod32=""):
    originals = [lod4, lod8, lod16, lod32]

    out8, rank8 = apply_route(1, lod8, r8, originals)
    out16, rank16 = apply_route(2, lod16, r16, originals)

    # Missing-source preservation must never create a detail inversion.
    if rank8 >= 0 and rank16 >= 0 and rank16 < rank8:
        out16, rank16 = out8, rank8

    out32, rank32 = apply_route(3, lod32, r32, originals)
    if rank16 >= 0 and rank32 >= 0 and rank32 < rank16:
        out32, rank32 = out16, rank16

    return lod4, out8, out16, out32


def allowed_routes(target, previous_target, previous_route):
    candidates = [NORMAL]
    for source in range(target - 1, -1, -1):
        candidates.extend((make_route(BEHAVIOR_FILL, source), make_route(BEHAVIOR_REPLACE, source)))

    return [
        route
        for route in candidates
        if pair_is_monotonic(previous_target, previous_route, target, route)
    ]


def clamp_route(target, previous_target, previous_route, desired):
    allowed = allowed_routes(target, previous_target, previous_route)

    if desired in allowed:
        return desired

    desired_behavior = behavior(desired)
    desired_source = source_level(desired)

    if desired_behavior != BEHAVIOR_NORMAL:
        for source in range(desired_source + 1, target):
            candidate = make_route(desired_behavior, source)
            if candidate in allowed:
                return candidate

    return NORMAL


def test_legacy_force_lod8_mapping():
    assert apply_routes(FILL4, NORMAL, NORMAL, "A", "", "C", "D") == ("A", "A", "C", "D")
    assert apply_routes(FILL4, NORMAL, NORMAL, "A", "B", "C", "D") == ("A", "B", "C", "D")


def test_current_extended_plus_one_mapping_is_preserved():
    routes = (REPLACE4, REPLACE8, NORMAL)

    assert apply_routes(*routes, "A", "B", "C", "D") == ("A", "A", "B", "D")
    assert apply_routes(*routes, "A", "", "C", "D") == ("A", "A", "A", "D")
    assert apply_routes(*routes, "", "B", "C", "D") == ("", "B", "B", "D")


def test_sources_are_original_not_already_remapped_outputs():
    assert apply_routes(REPLACE4, REPLACE8, REPLACE16, "A", "B", "C", "D") == (
        "A",
        "A",
        "B",
        "C",
    )


def test_maximum_detail():
    assert apply_routes(REPLACE4, REPLACE4, REPLACE4, "A", "B", "C", "D") == (
        "A",
        "A",
        "A",
        "A",
    )


def test_fill_missing_chain():
    routes = (FILL4, FILL8, FILL16)
    assert apply_routes(*routes, "A", "", "", "") == ("A", "A", "A", "A")
    assert apply_routes(*routes, "A", "B", "", "") == ("A", "B", "B", "B")


def test_replace_does_not_delete_target_when_no_source_exists():
    assert apply_routes(REPLACE4, NORMAL, NORMAL, "", "B", "C", "D") == (
        "",
        "B",
        "C",
        "D",
    )


def test_missing_source_preservation_is_safely_clamped_at_runtime():
    # This is one of the explicitly requested valid configurations:
    # LOD8 <- LOD4, LOD16 <- LOD4, LOD32 <- LOD8.
    #
    # If LOD4 is absent while LOD8/LOD16 exist, Replace preserves those
    # original targets. LOD32 would otherwise jump back to the more detailed
    # LOD8 source, so runtime clamping keeps it at the LOD16 result.
    assert triple_is_valid(REPLACE4, REPLACE4, REPLACE8)
    assert apply_routes(REPLACE4, REPLACE4, REPLACE8, "", "B", "C", "") == (
        "",
        "B",
        "C",
        "C",
    )


def test_exact_number_of_monotonic_route_triples():
    valid = []

    for r8, r16, r32 in product(
        (NORMAL, FILL4, REPLACE4),
        (NORMAL, FILL4, REPLACE4, FILL8, REPLACE8),
        (NORMAL, FILL4, REPLACE4, FILL8, REPLACE8, FILL16, REPLACE16),
    ):
        if triple_is_valid(r8, r16, r32):
            valid.append((r8, r16, r32))

    assert len(valid) == 43


def test_cascading_selectors_reach_every_valid_triple_and_no_invalid_triple():
    reachable = set()

    for r8 in allowed_routes(1, 0, NORMAL):
        for r16 in allowed_routes(2, 1, r8):
            for r32 in allowed_routes(3, 2, r16):
                reachable.add((r8, r16, r32))

    expected = {
        (r8, r16, r32)
        for r8, r16, r32 in product(
            (NORMAL, FILL4, REPLACE4),
            (NORMAL, FILL4, REPLACE4, FILL8, REPLACE8),
            (NORMAL, FILL4, REPLACE4, FILL8, REPLACE8, FILL16, REPLACE16),
        )
        if triple_is_valid(r8, r16, r32)
    }

    assert reachable == expected
    assert len(reachable) == 43


def test_clamping_preserves_behavior_and_moves_to_nearest_less_detailed_source():
    # LOD16=Always LOD4 is valid while LOD8=Always LOD4.
    assert REPLACE4 in allowed_routes(2, 1, REPLACE4)

    # If LOD8 is changed to Normal, LOD16=Always LOD4 becomes invalid and
    # should clamp to Always LOD8 rather than showing an invalid state.
    assert clamp_route(2, 1, NORMAL, REPLACE4) == REPLACE8

    # Same rule for Fill Missing.
    assert clamp_route(2, 1, NORMAL, FILL4) == FILL8


def test_original_requested_quality_ladder_is_valid_and_reachable():
    requested = (
        (REPLACE4, REPLACE4, REPLACE4),
        (REPLACE4, REPLACE4, REPLACE8),
        (REPLACE4, REPLACE8, REPLACE8),
        (REPLACE4, REPLACE8, REPLACE16),
        (REPLACE4, REPLACE8, FILL16),
        (REPLACE4, FILL8, FILL16),
        (FILL4, FILL8, FILL16),
        (FILL4, FILL8, NORMAL),
        (FILL4, NORMAL, NORMAL),
        (NORMAL, NORMAL, NORMAL),
    )

    reachable = {
        (r8, r16, r32)
        for r8 in allowed_routes(1, 0, NORMAL)
        for r16 in allowed_routes(2, 1, r8)
        for r32 in allowed_routes(3, 2, r16)
    }

    assert all(triple_is_valid(*routes) for routes in requested)
    assert all(routes in reachable for routes in requested)


def test_presets_are_all_valid():
    presets = {
        "Normal": (NORMAL, NORMAL, NORMAL),
        "Force Missing LOD8": (FILL4, NORMAL, NORMAL),
        "Fill Missing Chain": (FILL4, FILL8, FILL16),
        "Extended LOD8": (REPLACE4, NORMAL, NORMAL),
        "Extended +1": (REPLACE4, REPLACE8, NORMAL),
        "Maximum Detail": (REPLACE4, REPLACE4, REPLACE4),
    }

    assert all(triple_is_valid(*routes) for routes in presets.values())


def run_all_tests():
    test_legacy_force_lod8_mapping()
    test_current_extended_plus_one_mapping_is_preserved()
    test_sources_are_original_not_already_remapped_outputs()
    test_maximum_detail()
    test_fill_missing_chain()
    test_replace_does_not_delete_target_when_no_source_exists()
    test_missing_source_preservation_is_safely_clamped_at_runtime()
    test_exact_number_of_monotonic_route_triples()
    test_cascading_selectors_reach_every_valid_triple_and_no_invalid_triple()
    test_clamping_preserves_behavior_and_moves_to_nearest_less_detailed_source()
    test_original_requested_quality_ladder_is_valid_and_reachable()
    test_presets_are_all_valid()


if __name__ == "__main__":
    run_all_tests()
    print("LOD routing reference tests passed.")
