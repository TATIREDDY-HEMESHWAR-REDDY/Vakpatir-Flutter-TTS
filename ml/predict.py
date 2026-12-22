"""Run the TFLite sign classifier and turn a stream of letters into words.

python predict.py image.jpg [more.jpg ...]   classify still images
python predict.py --camera                  live webcam, prints words as they're spelled
"""
import argparse
import os

import numpy as np

from landmarks import HERE

MODEL_PATH = os.path.join(HERE, "models", "sign_classifier.tflite")
LABELS_PATH = os.path.join(HERE, "models", "labels.txt")


class SignClassifier:
    def __init__(self, model_path=MODEL_PATH, labels_path=LABELS_PATH):
        try:
            from ai_edge_litert.interpreter import Interpreter  # TensorFlow 2.20+
        except ImportError:
            from tensorflow.lite import Interpreter  # older TensorFlow
        self.interpreter = Interpreter(model_path=model_path)
        self.interpreter.allocate_tensors()
        self.inp = self.interpreter.get_input_details()[0]["index"]
        self.out = self.interpreter.get_output_details()[0]["index"]
        with open(labels_path) as f:
            self.labels = f.read().split()

    def predict(self, features):
        """Return (label, probability) for one 63-value landmark vector."""
        self.interpreter.set_tensor(self.inp, np.asarray(features, np.float32).reshape(1, -1))
        self.interpreter.invoke()
        probs = self.interpreter.get_tensor(self.out)[0]
        i = int(probs.argmax())
        return self.labels[i], float(probs[i])


class WordBuilder:
    """Turns per-frame predictions into text.

    A letter is accepted once it has been the confident prediction for `hold` frames in a
    row, and the same letter isn't repeated until the hand changes or disappears. 'space'
    finishes the current word (returned, so the app can speak it) and 'del' removes the
    last letter.
    """

    def __init__(self, hold=8, min_prob=0.8):
        self.hold = hold
        self.min_prob = min_prob
        self.word = ""
        self._last = None
        self._count = 0
        self._accepted = None

    def push(self, label, prob=1.0):
        """Feed one frame (label None = no hand). Returns a finished word or None."""
        if label is None or prob < self.min_prob:
            self._last, self._count = None, 0
            if label is None:
                self._accepted = None
            return None
        if label == self._last:
            self._count += 1
        else:
            self._last, self._count = label, 1
        if self._count != self.hold or label == self._accepted:
            return None
        self._accepted = label
        if label == "space":
            word, self.word = self.word, ""
            return word or None
        if label == "del":
            self.word = self.word[:-1]
        else:
            self.word += label
        return None

    def finish(self):
        word, self.word = self.word, ""
        return word or None


def main():
    import cv2
    from landmarks import HandDetector

    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="*")
    ap.add_argument("--camera", action="store_true")
    args = ap.parse_args()
    detector, clf = HandDetector(), SignClassifier()

    if not args.camera:
        for path in args.images:
            feats = detector.features(cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB))
            print(os.path.basename(path), "no hand" if feats is None else "%s (%.2f)" % clf.predict(feats))
        detector.close()
        return

    cap, words = cv2.VideoCapture(0), WordBuilder()
    print("Spell with ASL letters; sign 'space' to finish a word. Ctrl+C to stop.")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            feats = detector.features(cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB))
            word = words.push(*(clf.predict(feats) if feats is not None else (None, 0.0)))
            if word:
                print(word, flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        last = words.finish()
        if last:
            print(last)
        cap.release()
        detector.close()


if __name__ == "__main__":
    main()
