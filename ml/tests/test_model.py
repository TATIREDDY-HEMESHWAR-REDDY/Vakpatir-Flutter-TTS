import os

import numpy as np
import pytest

from landmarks import NUM_FEATURES
from predict import SignClassifier, MODEL_PATH, LABELS_PATH

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "landmarks.npz")


@pytest.fixture(scope="module")
def clf():
    if not os.path.exists(MODEL_PATH):
        pytest.skip("run train.py first")
    return SignClassifier()


def test_labels_cover_alphabet_space_and_del(clf):
    assert len(clf.labels) == 28
    assert set("ABCDEFGHIJKLMNOPQRSTUVWXYZ") | {"space", "del"} == set(clf.labels)


def test_output_is_a_probability(clf):
    label, prob = clf.predict(np.zeros(NUM_FEATURES, np.float32))
    assert label in clf.labels and 0.0 <= prob <= 1.0


@pytest.mark.skipif(not os.path.exists(DATA), reason="run extract.py first")
def test_tflite_export_agrees_with_training_data(clf):
    d = np.load(DATA)
    rng = np.random.default_rng(0)
    idx = rng.choice(len(d["y"]), 600, replace=False)
    labels = [str(l) for l in d["labels"]]
    correct = sum(clf.predict(d["X"][i])[0] == labels[d["y"][i]] for i in idx)
    assert correct / len(idx) > 0.95
