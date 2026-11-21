import asyncio
import sys

import numpy as np
import lib as fn


def calc_correction(x, y, z, satellite_list):
    satellites = asyncio.run(fn.get_sats())
    station_position = np.array([x, y, z], dtype=float)
    satellite_list = set(satellite_list.split(","))

    satellite_positions = []
    for sat in satellites:
        if sat.get("R") in satellite_list:
            satellite_positions.append([
                float(sat["x"]),
                float(sat["y"]),
                float(sat["z"]),
            ])

    if len(satellite_positions) < 4:
        raise ValueError("Нужно минимум 4 видимых спутника в Redis")

    satellite_positions = np.array(satellite_positions)

    estimated_position = fn.location(station_position, satellite_positions)
    return estimated_position[:3] - station_position


if __name__ == "__main__":
    dx, dy, dz = calc_correction(*map(float, sys.argv[1:4]), sys.argv[4])
    print(f"{dx:.6f} {dy:.6f} {dz:.6f}")
