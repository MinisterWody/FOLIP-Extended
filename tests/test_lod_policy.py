"""Reference tests for the FOLIP Extended LOD detail policy.

These tests model the intended behavior of ApplyLODDetailMode in
src/FOLIP_Extended.pas. They are deliberately independent of xEdit so the
mapping contract remains explicit and easy to verify during rebases.

They do NOT replace runtime testing in FO4Edit/xEdit.
"""

NORMAL = 0
FORCE8 = 1
EXTENDED1 = 2


def apply_policy(mode, lod4="", lod8="", lod16="", lod32=""):
    old4 = lod4
    old8 = lod8

    if mode == FORCE8:
        if not lod8 and lod4:
            lod8 = lod4

    elif mode == EXTENDED1:
        if old4:
            lod8 = old4

        if old8:
            lod16 = old8
        elif old4:
            lod16 = old4

    return lod4, lod8, lod16, lod32


def test_normal_is_identity():
    assert apply_policy(NORMAL, "A", "B", "C", "D") == ("A", "B", "C", "D")
    assert apply_policy(NORMAL, "A", "", "C", "D") == ("A", "", "C", "D")


def test_force8_matches_upstream_behavior():
    assert apply_policy(FORCE8, "A", "B", "C", "D") == ("A", "B", "C", "D")
    assert apply_policy(FORCE8, "A", "", "C", "D") == ("A", "A", "C", "D")
    assert apply_policy(FORCE8, "", "B", "C", "D") == ("", "B", "C", "D")


def test_extended_complete_chain():
    assert apply_policy(EXTENDED1, "A", "B", "C", "D") == ("A", "A", "B", "D")


def test_extended_missing_lod8_uses_promoted_lod4_for_lod16():
    assert apply_policy(EXTENDED1, "A", "", "C", "D") == ("A", "A", "A", "D")


def test_extended_missing_lod16_uses_original_lod8():
    assert apply_policy(EXTENDED1, "A", "B", "", "D") == ("A", "A", "B", "D")


def test_extended_only_lod4():
    assert apply_policy(EXTENDED1, "A", "", "", "D") == ("A", "A", "A", "D")


def test_extended_lod8_can_promote_without_lod4():
    assert apply_policy(EXTENDED1, "", "B", "C", "D") == ("", "B", "B", "D")


def test_extended_does_not_promote_lod16_inward():
    assert apply_policy(EXTENDED1, "", "", "C", "D") == ("", "", "C", "D")


def test_lod32_is_never_changed():
    assert apply_policy(EXTENDED1, "A", "B", "C", "MAP") == ("A", "A", "B", "MAP")
    assert apply_policy(FORCE8, "A", "", "C", "MAP") == ("A", "A", "C", "MAP")
