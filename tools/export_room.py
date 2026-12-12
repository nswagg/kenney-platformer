"""Export the saved single-room Godot scene to the port's room format."""

import argparse
import base64
import json
from pathlib import Path
import re
import struct


def export_room(project):
    """Read the Godot scene and return the level data used by Pygame."""
    project = Path(project)
    scene = (project / "world.tscn").read_text(encoding="utf-8")
    encoded = re.search(r'^tile_map_data = PackedByteArray\("([^"]+)"\)$', scene, re.M)
    if encoded is None:
        raise ValueError("world.tscn is missing its packed tile layer")
    data = base64.b64decode(encoded[1], validate=True)
    if data[:2] != b"\x00\x00" or (len(data) - 2) % 12:
        raise ValueError("Unsupported Godot tile data format")

    # Turn each atlas tile's collision shape into a full or half-height box.
    collisions = {}
    for x, y, points in re.findall(
        r"^(\d+):(\d+)/0/physics_layer_0/polygon_0/points = PackedVector2Array\(([^\n]+)\)$",
        scene,
        re.M,
    ):
        polygon = tuple(map(float, points.split(",")))
        if polygon == (-8, -8, 8, -8, 8, 8, -8, 8):
            height = 16
        elif polygon[:4] == (-8, -8, 8, -8) and len(polygon) == 8 and (
            polygon[4] == 8 and polygon[6] == -8
            and abs(polygon[5]) < 0.25 and abs(polygon[7]) < 0.25
        ):
            height = 8
        else:
            raise ValueError(f"Unsupported collision polygon for atlas tile {x}:{y}")
        collisions[int(x), int(y)] = height

    atlas_tiles = {
        (int(x), int(y)) for x, y in re.findall(r"^(\d+):(\d+)/0 = \d+$", scene, re.M)
    }
    cells = []
    # Skip the two-byte format header, then read each placed tile as six numbers.
    for x, y, source, col, row, alternative in struct.iter_unpack("<hhHHHH", data[2:]):
        if source != 0 or alternative != 0 or (col, row) not in atlas_tiles:
            raise ValueError(f"Unsupported tile at ({x}, {y})")
        cells.append([x, y, col, row, collisions.get((col, row), 0)])
    if len({(x, y) for x, y, *_ in cells}) != len(cells):
        raise ValueError("Duplicate tile coordinates")
    cells.sort(key=lambda cell: (cell[1], cell[0]))

    # Read the spawn, pad, and pickup positions from the scene's node entries.
    positions = {
        (parent, name): [float(x), float(y)]
        for name, parent, x, y in re.findall(
            r'^\[node name="([^"]+)" parent="([^"]+)"[^\n]+\]\n'
            r'position = Vector2\((-?[\d.]+), (-?[\d.]+)\)$',
            scene,
            re.M,
        )
    }
    return {
        "tile_size": 16,
        "atlas_stride": 17,
        "spawn": positions[".", "Player"],
        "bounce_pad": positions[".", "BouncePad"],
        "gems": [pos for (parent, _), pos in positions.items() if parent == "Pickups"],
        "cells": cells,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("godot_project", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    room = export_room(args.godot_project)
    cells = room.pop("cells")
    metadata = json.dumps(room, indent=2).removesuffix("\n}")
    rows = ",\n".join(f"    {json.dumps(cell)}" for cell in cells)
    args.output.write_text(f'{metadata},\n  "cells": [\n{rows}\n  ]\n}}\n', encoding="utf-8")


if __name__ == "__main__":
    main()
