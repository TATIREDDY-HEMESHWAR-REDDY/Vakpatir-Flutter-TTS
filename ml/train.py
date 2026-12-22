"""Train the sign classifier on extracted landmarks and export it to TFLite.

Usage: python train.py [--data data/landmarks.npz]
Outputs models/sign_classifier.keras, models/sign_classifier.tflite, models/labels.txt,
models/metrics.json.
"""
import argparse
import json
import os

import numpy as np
import tensorflow as tf
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

from landmarks import NUM_FEATURES

SEED = 42


def build_model(num_classes):
    return tf.keras.Sequential([
        tf.keras.layers.Input(shape=(NUM_FEATURES,)),
        tf.keras.layers.Dense(128, activation="relu"),
        tf.keras.layers.Dropout(0.3),
        tf.keras.layers.Dense(64, activation="relu"),
        tf.keras.layers.Dropout(0.2),
        tf.keras.layers.Dense(num_classes, activation="softmax"),
    ])


def augment(X, rng, copies=2):
    """Small random rotations and jitter, so the model doesn't need a perfectly posed hand."""
    out = [X]
    pts = X.reshape(-1, 21, 3)
    for _ in range(copies):
        a = rng.uniform(-0.25, 0.25, size=len(X))  # about +/-15 degrees
        c, s = np.cos(a)[:, None], np.sin(a)[:, None]
        rot = pts.copy()
        rot[:, :, 0] = c * pts[:, :, 0] - s * pts[:, :, 1]
        rot[:, :, 1] = s * pts[:, :, 0] + c * pts[:, :, 1]
        rot += rng.normal(0, 0.01, rot.shape)
        out.append(rot.reshape(len(X), -1).astype(np.float32))
    return np.concatenate(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/landmarks.npz")
    ap.add_argument("--out", default="models")
    args = ap.parse_args()

    tf.keras.utils.set_random_seed(SEED)
    d = np.load(args.data)
    X, y, labels = d["X"], d["y"], [str(l) for l in d["labels"]]

    # 70 / 15 / 15 stratified split
    X_tr, X_tmp, y_tr, y_tmp = train_test_split(X, y, test_size=0.3, stratify=y, random_state=SEED)
    X_val, X_te, y_val, y_te = train_test_split(X_tmp, y_tmp, test_size=0.5, stratify=y_tmp, random_state=SEED)
    rng = np.random.default_rng(SEED)
    X_aug = augment(X_tr, rng)
    y_aug = np.tile(y_tr, len(X_aug) // len(X_tr))

    model = build_model(len(labels))
    model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.fit(X_aug, y_aug, validation_data=(X_val, y_val), epochs=150, batch_size=64, verbose=2,
              callbacks=[tf.keras.callbacks.EarlyStopping(patience=15, restore_best_weights=True)])

    pred = model.predict(X_te, verbose=0).argmax(1)
    acc = float((pred == y_te).mean())
    report = classification_report(y_te, pred, target_names=labels, output_dict=True, zero_division=0)
    print(classification_report(y_te, pred, target_names=labels, digits=3, zero_division=0))
    cm = confusion_matrix(y_te, pred)
    confusions = sorted(((int(cm[i, j]), labels[i], labels[j]) for i in range(len(labels))
                         for j in range(len(labels)) if i != j and cm[i, j]), reverse=True)[:5]

    os.makedirs(args.out, exist_ok=True)
    model.save(os.path.join(args.out, "sign_classifier.keras"))
    tflite = tf.lite.TFLiteConverter.from_keras_model(model)
    tflite.optimizations = [tf.lite.Optimize.DEFAULT]
    with open(os.path.join(args.out, "sign_classifier.tflite"), "wb") as f:
        f.write(tflite.convert())
    with open(os.path.join(args.out, "labels.txt"), "w") as f:
        f.write("\n".join(labels) + "\n")
    metrics = {
        "test_accuracy": round(acc, 4),
        "macro_f1": round(report["macro avg"]["f1-score"], 4),
        "samples": {"train": len(X_tr), "val": len(X_val), "test": len(X_te)},
        "classes": len(labels),
        "worst_classes": sorted(((round(report[l]["f1-score"], 3), l) for l in labels))[:3],
        "top_confusions": [f"{t} -> {p}: {n}" for n, t, p in confusions],
        "tensorflow": tf.__version__,
    }
    with open(os.path.join(args.out, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
