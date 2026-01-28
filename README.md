# AR Based Fruit Ninja

An Augmented Reality (AR) version of the classic Fruit Ninja game that uses Hand Tracking to control the blade. Built with:

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer_Vision-green.svg)](https://opencv.org/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-Hand_Tracking-orange.svg)](https://developers.google.com/mediapipe) 
## 🎮 Features

- **Hand Tracking Control**: Use your index finger tip as the blade to slice fruits in real-time.
- **Game Modes**:
  - **Single Player**: Classic arcade mode with lives, power-ups, and a local leaderboard.
  - **Local Multiplayer**: Split-screen competitive mode for two players on the same camera.
- **Power-Ups**:
  - **❄️ Ice**: Freezes/Slows down time (extends game duration).
  - **⚡ Blitz**: Triggers a frenzy mode with increased spawn rates.
  - **🍍 Gold Fruit**: Grants bonus points.
- **Interactions**:
  - Slice fruits to gain points.
  - Avoid bombs (they reduce lives).
  - Slice power-ups for special effects.

## 🛠️ Libraries Used

This project relies on the following Python libraries:

- **[OpenCV (cv2)](https://pypi.org/project/opencv-python/)**: For image processing, video capture, and rendering.
- **[MediaPipe](https://pypi.org/project/mediapipe/)**: For efficient on-device real-time hand tracking.
- **[NumPy](https://pypi.org/project/numpy/)**: For numerical operations and array manipluation.

## ⚙️ Installation

1. **Clone or Download** this repository.
2. **Install Dependencies**:
   Ensure you have Python installed. Then run the following command to install the required libraries:

   ```bash
   pip install opencv-python mediapipe numpy
   ```

## 🚀 How to Run

Navigate to the project directory in your terminal:

```bash
cd "path/to/project_folder"
```

### Single Player Mode
Run the `Single_player.py` script:
```bash
python Single_player.py
```

### Multiplayer Mode
Run the `Multi_player.py` script:
```bash
python Multi_player.py
```

## 🕹️ Controls

- **Gameplay**:
  - Show your hand to the camera.
  - **Index Finger Tip**: Acts as your blade. Move it across fruits to slice them.
- **Menu Navigation**:
  - Use your **Mouse** to click buttons like "START" or "RESTART".

## 🍎 Game Rules

- **Fruits**: Slice to score points (+10).
- **Bombs**: 
  - **Single Player**: Lose a life (-1 Heart). Game over at 0 lives.
  - **Multiplayer**: Lose a life.
- **Power-ups**:
  - **Ice**: Adds time (+5 seconds).
  - **Gold**: Bonus points (+100).
  - **Blitz**: Activates rapid spawn mode for 5 seconds.

## 🏆 Leaderboard

The game maintains a local session-based leaderboard to track high scores.

---
*Created with Python, OpenCV & MediaPipe*
