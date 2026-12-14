"""Two operating factories that differ only at two routing junctions."""
from upgrades.floorplan import make_floorplan

ORDERS = ("junction-iris", "junction-onyx")
CANDIDATES = ((7, 15), (12, 1), (19, 1))


def make_level(name):
    upper, lower = ("W", "E") if name == ORDERS[0] else ("E", "W")
    level = make_floorplan(upper, lower)
    level.update(save_tick=180, warmup=120, minimum=40, budget=192,
                 upgrade_sites=CANDIDATES)
    return level
