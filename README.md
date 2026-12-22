# Vakpatir: Flutter Text-to-Speech (TTS) App

## 🎯 Overview
Vakpatir is a cross-platform mobile application built using the Flutter framework. It focuses on accessibility and utility by integrating robust Text-to-Speech (TTS) capabilities, allowing the application to read out text content intelligently to the user.

## 🚀 Key Features
- **Cross-Platform Support**: Compiles natively for iOS, Android, Web, and Desktop environments from a single codebase.
- **Text-to-Speech Integration**: Leverages the `flutter_tts` package for high-quality, customizable voice synthesis.
- **Modern UI/UX**: Uses Material Design principles and `font_awesome_flutter` icons for an intuitive and accessible user experience.

## 🛠️ Technology Stack
- **Framework**: Flutter
- **Language**: Dart (SDK >= 2.17.0 with Sound Null Safety)
- **Key Packages**: `flutter_tts`, `cupertino_icons`, `font_awesome_flutter`

## Sign recognition model (`ml/`)
The gesture input is backed by a TensorFlow model trained on the Kaggle ASL Alphabet dataset. MediaPipe extracts 21 hand landmarks per frame and a small classifier, exported to TensorFlow Lite, recognises A to Z plus `space` and `del` with 97.7% test accuracy. Recognised letters are spelled into words for the text-to-speech engine. Details, results and how to retrain are in [ml/README.md](ml/README.md).

## 💻 How to Run

### 1. Prerequisites
Ensure you have the Flutter SDK installed on your system.
```bash
flutter doctor
```

### 2. Setup
Clone the repository and fetch the required dependencies.
```bash
flutter pub get
```

### 3. Run the App
Launch your preferred emulator or connect a physical device, then run:
```bash
flutter run
```