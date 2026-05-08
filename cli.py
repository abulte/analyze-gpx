#!/usr/bin/env python3
from minicli import run
from server import analyze_gpx


def main(path: str, sample_m: int = 100, verbose: bool = False):
    r = analyze_gpx(path, sample_distance_m=sample_m)

    print(f"Distance:       {r['distance_km']} km")
    print(f"Elevation gain: {r['elevation_gain_m']} m")
    print(f"Elevation loss: {r['elevation_loss_m']} m")
    print(f"Min elevation:  {r['min_elev_m']} m")
    print(f"Max elevation:  {r['max_elev_m']} m")
    print()
    print("Top climbs:")
    for k, c in enumerate(r["climbs"], 1):
        print(f"  {k}. {c['start_km']} km  —  {c['len_km']} km · {c['gain_m']} m · {c['pct']}%")
    if not r["climbs"]:
        print("  None detected.")
    print()
    profile = r["elevation_profile"]
    print(f"Elevation profile: {len(profile)} points at {sample_m}m intervals")
    if verbose:
        for point in profile:
            print(f"  {point[0]:7.2f} km  {point[1]:6.1f} m")
    else:
        print(f"  first: {profile[0]}  last: {profile[-1]}")


if __name__ == "__main__":
    run(main)
