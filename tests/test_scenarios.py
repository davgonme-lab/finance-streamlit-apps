"""Named scenarios move the curve the way their names say."""
import numpy as np

from shared.bond_math import shocked_curve
from shared.scenarios import SCENARIOS, apply

GRID = np.array([0.25, 1, 2, 5, 10, 20, 30])


def move(name):
    p, t = SCENARIOS[name]["rates"]
    return shocked_curve(GRID, np.zeros_like(GRID), p, t) * 100  # in bp


def test_flatteners_and_steepeners_have_the_right_shape():
    bear_flat, bear_steep = move("Bear flattener"), move("Bear steepener")
    bull_flat, bull_steep = move("Bull flattener"), move("Bull steepener")
    assert bear_flat[0] > bear_flat[-1] >= -1e-9          # short end up more
    assert bear_steep[-1] > bear_steep[0] >= 0           # long end up more
    assert bull_steep[0] < bull_steep[-1] <= 1e-9        # short end down more
    assert bull_flat[-1] < bull_flat[0] <= 0             # long end down more


def test_apply_sets_every_slider():
    vals = apply("Flight to quality", ["USD", "EUR", "JPY"])
    assert vals["p_USD"] == -50 and vals["fx_JPY"] == 3 and "fx_USD" not in vals
