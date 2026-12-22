"""Extract normalised hand landmarks from the Kaggle ASL Alphabet dataset.

Usage: python extract.py <path to asl_alphabet_train> [--per-class 600]
Writes data/landmarks.npz (X: n x 63, y: class index, labels).
"""
import argparse
import os
import random

import cv2
import numpy as np

from landmarks import HandDetector

# 'nothing' images have no hand, so there is nothing to learn from landmarks.
SKIP = {"nothing"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("train_dir")
    ap.add_argument("--per-class", type=int, default=600)
    ap.add_argument("--out", default="data/landmarks.npz")
    args = ap.parse_args()

    labels = sorted(d for d in os.listdir(args.train_dir)
                    if os.path.isdir(os.path.join(args.train_dir, d)) and d not in SKIP)
    detector = HandDetector()
    X, y, missed = [], [], {}
    rng = random.Random(42)
    for idx, label in enumerate(labels):
        folder = os.path.join(args.train_dir, label)
        files = sorted(os.listdir(folder))
        rng.shuffle(files)
        got = 0
        for f in files:
            if got >= args.per_class:
                break
            bgr = cv2.imread(os.path.join(folder, f))
            if bgr is None:
                continue
            feats = detector.features(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
            if feats is None:
                missed[label] = missed.get(label, 0) + 1
                continue
            X.append(feats)
            y.append(idx)
            got += 1
        print(f"{label:>6}: {got} samples, {missed.get(label, 0)} images with no hand detected", flush=True)
    detector.close()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    np.savez_compressed(args.out, X=np.array(X, np.float32), y=np.array(y, np.int64), labels=np.array(labels))
    print(f"Saved {len(X)} samples, {len(labels)} classes to {args.out}")


if __name__ == "__main__":
    main()
