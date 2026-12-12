import unittest

from game import Game
from world import World

# Each segment is (direction, ticks, jump press ticks) from the original spawn.
ROOM_ROUTE = (
    # Climb the suspended platform from its right edge.
    (-1, 45, ()), (0, 16, (0, 5)), (-1, 24, ()),
    # Cross the small island and the center rock to the high right rock.
    (1, 36, ()), (0, 25, ()), (1, 26, (0, 5)), (0, 23, ()),
    (1, 30, (0, 5)), (0, 20, ()), (1, 21, ()), (1, 27, (0, 5)), (0, 26, ()),
    # Climb the top row from the right, then jump left between ledges.
    (0, 16, (0, 5)), (-1, 13, ()), (0, 20, ()), (-1, 26, (0,)), (0, 15, ()),
    (-1, 19, (0,)), (0, 20, ()), (-1, 19, (0,)), (0, 20, ()), (-1, 19, (0,)), (0, 20, ()),
    # Climb out of the center again, reach the final gem, and cross the pad.
    (1, 116, ()), (0, 30, ()), (-1, 23, (0, 5)), (0, 30, ()), (1, 31, (0, 5)), (0, 20, ()),
    (1, 21, ()), (1, 27, (0, 5)), (0, 26, ()), (1, 19, ()), (0, 55, ()), (-1, 39, ()), (1, 55, ()),
)


class RoomRouteTest(unittest.TestCase):
    def test_room_can_be_traversed_from_spawn(self):
        game = Game(World.load())
        scores = []
        bounces = 0
        for direction, ticks, jumps in ROOM_ROUTE:
            for tick in range(ticks):
                effects = game.update(direction, tick in jumps)
                if "coin" in effects:
                    scores.append(game.score)
                bounces += "bounce" in effects

        self.assertEqual(scores, [5, 10, 15, 20])
        self.assertEqual(bounces, 1)
        self.assertFalse(game.world.remaining_gems)
        self.assertTrue(game.player.grounded)
