#!/usr/bin/env python3
import logging
from minicli import run
from server import analyze_gpx


def main(path: str, sample_m: int = 100, verbose: bool = False,
         start_dt: str = "", speed_kmh: float = 20.0):
    if verbose:
        logging.getLogger("httpx").setLevel(logging.DEBUG)
    r = analyze_gpx(path, sample_distance_m=sample_m, start_dt=start_dt, speed_kmh=speed_kmh)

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

    if "weather" in r:
        print()
        print("Weather along route:")
        for w in r["weather"]:
            wind = f"{w['wind_ms']:.1f} m/s" if w["wind_ms"] is not None else "n/a"
            precip = f"{int(w['precip_prob'] * 100)}%" if w["precip_prob"] is not None else "n/a"
            print(
                f"  {w['dist_km']:5.1f} km  {w['time']}  "
                f"{w['temp_c']:.1f}°C (feels {w['feels_like_c']:.1f}°C)  "
                f"wind {wind}  precip {precip}  {w['summary'] or ''}"
            )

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
