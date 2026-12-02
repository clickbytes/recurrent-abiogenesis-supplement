"""Generate illustrative post-breakup activity trajectories as CSV."""

import argparse
import csv
import math
import sys


def trajectories(steps):
    # Each pair gives initial relative activity and a recovery time constant.
    cases = {
        "carryover": ((0.95, 4), (0.95, 4)),
        "retained_organisation": ((0.20, 2), (0.20, 8)),
        "environmental_reassembly": ((0.20, 8), (0.20, 8)),
    }
    for mechanism, parameters in cases.items():
        for material, (initial, tau) in zip(("fragment", "rearranged"), parameters):
            for step in range(steps + 1):
                activity = 1 - (1 - initial) * math.exp(-step / tau)
                yield mechanism, material, step, round(activity, 6)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=24)
    args = parser.parse_args()
    if args.steps < 0:
        parser.error("--steps must be nonnegative")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("mechanism", "material", "step", "relative_activity"))
    writer.writerows(trajectories(args.steps))
