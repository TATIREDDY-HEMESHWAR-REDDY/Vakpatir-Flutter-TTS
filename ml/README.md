# Sign recognition model

Recognises ASL fingerspelling (A to Z, plus `space` and `del`) from a camera image so the app can spell a word and speak it with text-to-speech.

## How it works

1. **Hand landmarks**: MediaPipe Hand Landmarker finds the hand and returns 21 points (x, y, z).
2. **Normalise**: points are moved so the wrist is the origin, left hands are mirrored to look like right hands, and everything is scaled to the hand's size. The model never sees the background, lighting or where the hand is in the frame.
3. **Classify**: a small TensorFlow network (63 → 128 → 64 → 28, with dropout) predicts the letter. It is exported to TensorFlow Lite (24 KB) for the phone.
4. **Letters to words**: a letter is accepted after it is held for 8 frames at ≥ 80% confidence; `space` finishes the word (the app speaks it) and `del` removes the last letter.

## Data

Kaggle [ASL Alphabet](https://www.kaggle.com/datasets/grassknoted/asl-alphabet) (87,000 images, 29 classes). 600 images per class where a hand was detected were used (16,800 samples; the `nothing` class is dropped since it has no hand). The extracted landmarks are in `data/landmarks.npz`, so training can be rerun without the 1 GB dataset.

## Results

Split 70 / 15 / 15, stratified, seed 42. Training data is augmented with small rotations and jitter.

| | |
| --- | --- |
| Test accuracy (2,520 samples) | **97.7%** |
| Macro F1 | 0.977 |
| Weakest classes (F1) | M 0.93, N 0.94, space 0.95 |
| Most common mix-ups | N → M, P → Q, W → V, E → S |

On the dataset's separate 28-image test set, every image where MediaPipe found a hand was classified correctly (19 of 19). MediaPipe found no hand in 8 of the low-resolution images, plus the `nothing` image.

M/N and P/Q are the hardest pairs because they differ mostly by thumb position, which is the part MediaPipe places least precisely.

## Run

Python 3.12:
```bash
cd ml
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./download_models.sh

python predict.py photo.jpg          # classify images
python predict.py --camera           # webcam: spell words, sign 'space' to finish a word

# retrain
python extract.py <path to asl_alphabet_train> --per-class 600   # optional, data/ is included
python train.py
python -m pytest -q
```

Outputs in `models/`: `sign_classifier.tflite`, `sign_classifier.keras`, `labels.txt`, `metrics.json`.
