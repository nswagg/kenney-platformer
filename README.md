# Kenney Platformer

A single-room Pygame port of the Godot platformer. Walk, jump, and use the bounce pad to collect four gems worth five points each. The artwork is from the Kenney 1-Bit Platformer Pack. See `assets/License.txt`.

## Run on Windows

Create a clean environment with Python 3.13. `pygame-ce` uses the `pygame` import name.

```powershell
python -m venv .venv-platformer
.\.venv-platformer\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

Move with **A/D** or **Left/Right**. Jump with **Space**, **W**, or **Up**. A quick second tap within the jump window gives a second jump. Press **Esc** or close the window to quit.

## Try the live sandbox

Run `python main.py --sandbox` to open the wider window. Drag the sliders to tune jump power, run speed, bounce power, and gem value. Select a slider to see the Python expression that reads it.

- **Restart level** resets the player, gems, bounce pad, and score. Your slider values carry over.
- **Restore defaults** resets the sliders while you stay in the current run.

The values last until you close the game.

## Find your way around the code

- `main.py` launches the game. `game.py` handles input and runs the game loop.
- `player.py` handles the player's movement, collisions, and animation frames.
- `world.py` loads the level and tracks pickups and bounce pad contact.
- `camera.py` draws the level from a fixed position. `hud.py` draws the gem counter on top.
- `audio.py` plays sound effects and footsteps.
- `sandbox.py` draws the controls. `tuning.py` holds the values they change.

## Validate and refresh the room

Run `python -m unittest discover -s tests` to check collisions, jumping, pickups, and rendering. To refresh the bundled room after editing and saving `world.tscn` in Godot, run:

```powershell
python tools/export_room.py 'D:\Godot\youtube\kenney-platformer' assets/room.json
```

The game loads its bundled room and assets directly. Each exported tile row holds its map X and Y, atlas column and row, and solid height in pixels.
