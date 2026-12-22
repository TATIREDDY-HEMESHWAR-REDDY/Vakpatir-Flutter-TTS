#!/usr/bin/env sh
# MediaPipe hand landmarker (Apache 2.0, from Google's MediaPipe model storage)
set -e
cd "$(dirname "$0")"
mkdir -p models
curl -sSfL -o models/hand_landmarker.task \
  https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
echo "Saved models/hand_landmarker.task"
