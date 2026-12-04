"""Reference tests for configurable FOLIP Extended LOD8/LOD16 routing.

This models the intended Pascal implementation in src/FOLIP_Extended.pas.
LOD32 is deliberately outside the configurable router and must remain exactly
as resolved by normal FOLIP behavior.
"""

from itertools import product

NORMAL = 0
FILL4 = 1
REPLACE4 = 2
FILL8 = 3
REPLACE8 = 4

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

    # UI consistency evaluates routing intent. Runtime Replace preserves an
    # existing target if no routed source exists.
    return source


def route_compatible_with_target(target, route):
    return route == NORMAL or 0 <= source_level(route) < target


def pair_is_monotonic(near_target, near_route, far_target, far_route):
    if not route_compatible_with_target(near_target, near_route):
        return False
    if not route_compatible_with_target(far_target, far_route):
        return False

    # Only LOD4/8/16 availability matters to configurable routing now.
    for state in range(8):
        near = resolve_rank(state, near_target, near_route)
        far = resolve_rank(state, far_target, far_route)

        if near >= 0 and far >= 0 and far < near:
            return False

    return True


def route_pair_is_valid(r8, r16):
    return (
        route_compatible_with_target(1, r8)
        and route_compatible_with_target(2, r16)
        and pair_is_monotonic(0, NORMAL, 1, r8)
        and pair_is_monotonic(1, r8, 2, r16)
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


def apply_routes(r8, r16, lod4="", lod8="", lod16="", lod32=""):
    originals = [lod4, lod8, lod16, lod32]

    out8, rank8 = apply_route(1, lod8, r8, originals)
    out16, rank16 = apply_route(2, lod16, r16, originals)

    # Keep the runtime safety clamp even though exhaustive two-band routing
    # currently produces no inversion that requires it.
    if rank8 >= 0 and rank16 >= 0 and rank16 < rank8:
        out16, rank16 = out8, rank8

    # LOD32 is intentionally untouched.
    return lod4, out8, out16, lod32


def allowed_routes(target, previous_target, previous_route):
    candidates = [NORMAL]
    for source in range(target - 1, -1, -1):
        candidates.extend(
            (
                make_route(BEHAVIOR_FILL, source),
                make_route(BEHAVIOR_REPLACE, source),
            )
        )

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
    assert apply_routes(FILL4, NORMAL, "A", "", "C", "D") == ("A", "A", "C", "D")
    assert apply_routes(FILL4, NORMAL, "A", "B", "C", "D") == ("A", "B", "C", "D")


def test_current_extended_plus_one_mapping_is_preserved():
    routes = (REPLACE4, REPLACE8)

    assert apply_routes(*routes, "A", "B", "C", "D") == ("A", "A", "B", "D")
    assert apply_routes(*routes, "A", "", "C", "D") == ("A", "A", "A", "D")
    assert apply_routes(*routes, "", "B", "C", "D") == ("", "B", "B", "D")


def test_sources_are_original_not_already_remapped_outputs():
    assert apply_routes(REPLACE4, REPLACE8, "A", "B", "C", "D") == (
        "A",
        "A",
        "B",
        "D",
    )


def test_maximum_detail_stops_at_lod16():
    assert apply_routes(REPLACE4, REPLACE4, "A", "B", "C", "D") == (
        "A",
        "A",
        "A",
        "D",
    )


def test_fill_missing_chain_stops_at_lod16():
    assert apply_routes(FILL4, FILL8, "A", "", "", "D") == ("A", "A", "A", "D")
    assert apply_routes(FILL4, FILL8, "A", "B", "", "D") == ("A", "B", "B", "D")


def test_replace_does_not_delete_target_when_no_source_exists():
    assert apply_routes(REPLACE4, NORMAL, "", "B", "C", "D") == (
        "",
        "B",
        "C",
        "D",
    )


def test_lod32_is_untouched_for_every_route_pair():
    for r8 in (NORMAL, FILL4, REPLACE4):
        for r16 in (NORMAL, FILL4, REPLACE4, FILL8, REPLACE8):
            if not route_pair_is_valid(r8, r16):
                continue

            for lod4, lod8, lod16, lod32 in product(("", "A"), ("", "B"), ("", "C"), ("", "D")):
                assert apply_routes(r8, r16, lod4, lod8, lod16, lod32)[3] == lod32


def test_exact_number_of_monotonic_route_pairs():
    valid = [
        (r8, r16)
        for r8, r16 in product(
            (NORMAL, FILL4, REPLACE4),
            (NORMAL, FILL4, REPLACE4, FILL8, REPLACE8),
        )
        if route_pair_is_valid(r8, r16)
    ]

    assert len(valid) == 11


def test_cascading_selectors_reach_every_valid_pair_and_no_invalid_pair():
    reachable = {
        (r8, r16)
        for r8 in allowed_routes(1, 0, NORMAL)
        for r16 in allowed_routes(2, 1, r8)
    }

    expected = {
        (r8, r16)
        for r8, r16 in product(
            (NORMAL, FILL4, REPLACE4),
            (NORMAL, FILL4, REPLACE4, FILL8, REPLACE8),
        )
        if route_pair_is_valid(r8, r16)
    }

    assert reachable == expected
    assert len(reachable) == 11


def test_runtime_outputs_are_monotonic_for_every_valid_pair():
    for r8, r16 in (
        (pair)
        for pair in product(
            (NORMAL, FILL4, REPLACE4),
            (NORMAL, FILL4, REPLACE4, FILL8, REPLACE8),
        )
        if route_pair_is_valid(*pair)
    ):
        for lod4, lod8, lod16 in product(("", "A"), ("", "B"), ("", "C")):
            out = apply_routes(r8, r16, lod4, lod8, lod16, "D")
            rank = {"": -1, "A": 0, "B": 1, "C": 2}
            if rank[out[1]] >= 0 and rank[out[2]] >= 0:
                assert rank[out[2]] >= rank[out[1]]


def test_clamping_preserves_behavior_and_moves_to_nearest_less_detailed_source():
    # LOD16=Always LOD4 is valid while LOD8=Always LOD4.
    assert REPLACE4 in allowed_routes(2, 1, REPLACE4)

    # If LOD8 is changed to Normal, LOD16=Always LOD4 becomes invalid and
    # should clamp to Always LOD8 rather than exposing an invalid state.
    assert clamp_route(2, 1, NORMAL, REPLACE4) == REPLACE8

    # Same rule for Fill Missing.
    assert clamp_route(2, 1, NORMAL, FILL4) == FILL8


def test_presets_are_all_valid():
    presets = {
        "Normal": (NORMAL, NORMAL),
        "Force Missing LOD8": (FILL4, NORMAL),
        "Fill Missing Chain": (FILL4, FILL8),
        "Extended LOD8": (REPLACE4, NORMAL),
        "Extended +1": (REPLACE4, REPLACE8),
        "Maximum Detail": (REPLACE4, REPLACE4),
    }

    assert all(route_pair_is_valid(*routes) for routes in presets.values())


def run_all_tests():
    test_legacy_force_lod8_mapping()
    test_current_extended_plus_one_mapping_is_preserved()
    test_sources_are_original_not_already_remapped_outputs()
    test_maximum_detail_stops_at_lod16()
    test_fill_missing_chain_stops_at_lod16()
    test_replace_does_not_delete_target_when_no_source_exists()
    test_lod32_is_untouched_for_every_route_pair()
    test_exact_number_of_monotonic_route_pairs()
    test_cascading_selectors_reach_every_valid_pair_and_no_invalid_pair()
    test_runtime_outputs_are_monotonic_for_every_valid_pair()
    test_clamping_preserves_behavior_and_moves_to_nearest_less_detailed_source()
    test_presets_are_all_valid()


if __name__ == "__main__":
    run_all_tests()
    print("LOD8/LOD16 routing reference tests passed; LOD32 remains untouched.")
