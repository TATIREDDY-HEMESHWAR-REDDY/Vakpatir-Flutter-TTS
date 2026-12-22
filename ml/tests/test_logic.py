import numpy as np
import pytest

from landmarks import normalise, NUM_FEATURES
from predict import WordBuilder


def hand(seed=0):
    return np.random.default_rng(seed).uniform(0.2, 0.8, (21, 3)).astype(np.float32)


def test_normalise_is_position_and_scale_invariant():
    pts = hand()
    a = normalise(pts)
    moved = pts * 0.5 + np.array([0.1, 0.2, 0.0], np.float32)  # smaller and elsewhere in frame
    moved[:, 2] = pts[:, 2] * 0.5
    assert a.shape == (NUM_FEATURES,)
    np.testing.assert_allclose(a, normalise(moved), atol=1e-5)
    assert np.allclose(a[:3], 0)  # wrist at origin
    assert np.linalg.norm(a.reshape(21, 3)[:, :2], axis=1).max() == pytest.approx(1.0)


def test_left_hand_is_mirrored_to_right():
    pts = hand(1)
    mirrored = pts.copy()
    mirrored[:, 0] = 1 - mirrored[:, 0]
    np.testing.assert_allclose(normalise(pts, "Right"), normalise(mirrored, "Left"), atol=1e-5)


def feed(wb, seq):
    out = []
    for label in seq:
        w = wb.push(label, 0.95)
        if w:
            out.append(w)
    return out


def test_letters_need_to_be_held():
    wb = WordBuilder(hold=3)
    feed(wb, ["H", "H", "I", "I", "I"])
    assert wb.word == "I"


def test_spells_and_finishes_words():
    wb = WordBuilder(hold=2)
    words = feed(wb, ["H", "H", None, "I", "I", "space", "space", "Y", "Y"])
    assert words == ["HI"]
    assert wb.finish() == "Y"


def test_double_letters_need_a_break():
    wb = WordBuilder(hold=2)
    feed(wb, ["L", "L", "L", "L"])          # holding L doesn't repeat it
    assert wb.word == "L"
    feed(wb, [None, "L", "L"])             # hand drops and comes back: second L
    assert wb.word == "LL"


def test_del_and_low_confidence():
    wb = WordBuilder(hold=2, min_prob=0.8)
    feed(wb, ["A", "A", "B", "B", "del", "del"])
    assert wb.word == "A"
    for _ in range(5):
        wb.push("C", 0.5)                   # never confident enough
    assert wb.word == "A"
