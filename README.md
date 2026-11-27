# SPELLBOUND: Rise of the Arcane
## Cinematic 2.5D fantasy action RPG — Python build

This is the upgraded playable project. It replaces the first prototype's primitive wizard drawing with an original illustrated wizard pose set, adds illustrated enemy artwork, three stage backgrounds, atmospheric effects, a redesigned HUD, stage progression, boss encounters, QR spell unlocking, and optional webcam controls.

## What is implemented

- Three playable stages: The Forgotten Forest, The Crystal Temple, and The Void Citadel.
- Two encounters per stage: a regular enemy followed by a stage boss.
- Original illustrated Arcane Wizard pose images, used by idle, movement, casting, shield, and hurt animation states.
- Illustrated Hellfang Alpha and Void Guardian enemy artwork; the Crystal Warden uses a recolored Hellfang asset in this build.
- Three scenic stage backgrounds with animated foreground ambience, floating motes, drifting fog, and parallax-like camera movement.
- Fireball, Ice Blast, Lightning Strike, and Healing Aura.
- Real projectile travel, collision, damage, enemy attacks, player health, mana regeneration, and stage progression.
- QR scanning that unlocks and equips spell cards.
- Optional MediaPipe hand tracking and Face Mesh geometry.
- Spectral hand overlay that follows the tracked hand.
- Keyboard/mouse fallback so the game can still be played without a camera.
- Main menu, how-to-play, camera calibration, spell collection, pause, stage-clear, victory, and defeat screens.

## Important honesty note about artwork and animation

The wizard is an original generated 4x2 pose sheet sliced into transparent character images. Those poses are used for game states, with additional movement, bobbing, shield, and casting effects. Hellfang Alpha and Void Guardian are cutouts extracted from generated concept artwork; their in-game animation is currently transform/effect-based rather than a fully hand-animated frame-by-frame monster sprite sheet. The three environments are scenic crops from generated concept art, enlarged and enhanced for gameplay backgrounds.

This build is a substantial playable visual upgrade, but it is not equivalent to a fully hand-painted commercial game asset pipeline. For the next art pass, the best improvement would be purpose-made, consistent frame-by-frame sprite sheets for each enemy and independent foreground/midground/background environment layers.

## Requirements

Recommended: Python 3.10 or 3.11.

```bash
python -m venv .venv
```

Windows:
```bash
.venv\Scripts\activate
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install:
```bash
pip install -r requirements.txt
```

MediaPipe wheels vary by operating system and Python version. If MediaPipe installation fails, use Python 3.10 or 3.11 and install the pinned version shown in `requirements.txt`. The game can still run without MediaPipe, using keyboard and mouse controls.

## Generate physical QR spell cards

```bash
python generate_cards.py
```

Print the cards in `qr_cards/`. Fireball is unlocked at the beginning. Scanning the other physical cards unlocks and equips Ice Blast, Lightning Strike, and Healing Aura.

## Run

```bash
python main.py
```

## Controls

| Input | Action |
|---|---|
| A / D or Left / Right | Move |
| W or Up | Jump |
| Hold Shift + A/D | Run |
| Hold E, release E | Charge and cast |
| Mouse movement | Aim |
| Left mouse click | Cast immediately |
| Hold fist, open palm | Webcam charge and cast |
| Move tracked hand | Aim with spectral hand |
| Pinch | Target-lock gesture status |
| Q | Toggle QR scanning |
| 1–4 | Equip an unlocked spell |
| P / ESC | Pause or resume |
| H | How-to-play (from menu) |
| C | Camera calibration (from menu) |
| S | Settings (from menu) |
| L | Spell collection (from menu) |
| F11 | Toggle fullscreen |
| R / Enter | Restart after ending |

## Camera and face tracking

The program processes camera frames locally. It does not save face images or video.

Face expression labels are estimated using simple face-landmark geometry. This is a playful input mechanic, not a validated emotion-recognition system. A smile-like reading provides a spell damage bonus; a surprise-like reading triggers a defensive shield with a cooldown.

Hand tracking recognizes open palm, fist, and pinch. Gesture reliability depends on lighting, camera placement, and hand orientation. Keyboard and mouse controls remain available as fallback.

## Code organization

- `game/config.py`: resolution, colors, spell definitions, stage definitions.
- `game/assets.py`: image loading and animation frame handling.
- `game/tracking.py`: webcam, hand, face, and QR processing.
- `game/entities.py`: player, enemies, and projectiles.
- `game/effects.py`: particles and floating damage numbers.
- `game/stages.py`: stage progression.
- `game/ui.py`: HUD, panels, buttons, and spectral hand rendering.
- `game/game.py`: game loop, states, input, and system coordination.
- `main.py`: application entry point.

## Current limitations

- This project has not been performance-tested on the user's specific laptop or webcam.
- The generated artwork is not a complete set of frame-by-frame animation sheets.
- Soundtrack and bespoke sound effects are not included yet.
- Face-expression estimation is heuristic and can be inaccurate.
- The stage environments use generated concept-art crops rather than independently painted parallax layers.

These limitations are documented intentionally rather than claiming features that are not yet complete.

## Quick launch scripts

- Windows: double-click `run_windows.bat`.
- macOS/Linux: run `bash run_mac_linux.sh`.

The scripts create a virtual environment, install dependencies, generate the QR cards, and launch the game. For the most reliable MediaPipe installation, use Python 3.10 or 3.11.

## Run the included logic checks

From the project folder:

```bash
python -m unittest discover -s tests -v
```

These checks validate the spell/QR data and all three stage-progression transitions. They do not replace a full live test of the Pygame window, camera, or MediaPipe tracking.
