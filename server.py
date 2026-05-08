#!/usr/bin/env python3
import math
import gpxpy
import srtm
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("gpx-elevation")
_elev_data = srtm.get_data()

# Climb detection thresholds
_MIN_GRADE = 0.02        # minimum average gradient (fraction, not %)
_MIN_GAIN_M = 30         # minimum net elevation gain (metres)
_MIN_LENGTH_M = 500      # minimum climb length (metres)
_MAX_GAP_FRACTION = 0.30 # descent from peak that terminates a climb (fraction of total gain)
_RDP_EPSILON = 1.5       # elevation residual threshold for RDP simplification (metres)


def _haversine(lat1, lon1, lat2, lon2):
    R = 6_371_000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin(math.radians(lat2 - lat1) / 2) ** 2
         + math.cos(phi1) * math.cos(phi2)
         * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * R * math.asin(math.sqrt(a))


def _rdp(pts, epsilon):
    """Iterative RDP on (dist_m, elev_m) pairs, using elevation residual as the metric."""
    n = len(pts)
    if n < 3:
        return list(pts)
    keep = {0, n - 1}
    stack = [(0, n - 1)]
    while stack:
        start, end = stack.pop()
        if end - start < 2:
            continue
        d1, e1 = pts[start]
        d2, e2 = pts[end]
        dspan = d2 - d1
        max_res, max_k = 0.0, start + 1
        for k in range(start + 1, end):
            dk, ek = pts[k]
            res = abs(ek - e1) if dspan == 0 else abs(ek - (e1 + (dk - d1) / dspan * (e2 - e1)))
            if res > max_res:
                max_res, max_k = res, k
        if max_res > epsilon:
            keep.add(max_k)
            stack.append((start, max_k))
            stack.append((max_k, end))
    return [pts[k] for k in sorted(keep)]


def _find_climbs(pts):
    """pts: list of (dist_m, elev_m). Returns climbs sorted by gain descending.

    Uses RDP simplification to remove GPS noise, then walks segments with a
    fractional descent tolerance to detect and separate back-to-back climbs.
    """
    simplified = _rdp(pts, _RDP_EPSILON)
    if len(simplified) < 2:
        return []

    segs = []
    for j in range(len(simplified) - 1):
        d1, e1 = simplified[j]
        d2, e2 = simplified[j + 1]
        length = d2 - d1
        if length > 0:
            segs.append((d1, d2, e1, e2, length, (e2 - e1) / length))

    if not segs:
        return []

    climbs = []
    ns = len(segs)
    i = 0
    while i < ns:
        d1, _d2, e1, _e2, _l, grade = segs[i]
        if grade <= 0:
            i += 1
            continue

        start_d, start_e = d1, e1
        peak_d, peak_e = d1, e1

        j = i
        while j < ns:
            _sd, ed, _se, ee, _sl, _sg = segs[j]
            if ee > peak_e:
                peak_e, peak_d = ee, ed
            total_gain = peak_e - start_e
            if total_gain > 0 and (peak_e - ee) > total_gain * _MAX_GAP_FRACTION:
                break
            j += 1

        length_m = peak_d - start_d
        ele_gain = peak_e - start_e
        avg_grade = ele_gain / length_m if length_m > 0 else 0

        if ele_gain >= _MIN_GAIN_M and length_m >= _MIN_LENGTH_M and avg_grade >= _MIN_GRADE:
            climbs.append({
                "start_km": round(start_d / 1000, 2),
                "len_km": round(length_m / 1000, 2),
                "gain_m": round(ele_gain),
                "pct": round(avg_grade * 100, 1),
            })

        i = next((k for k in range(i + 1, ns) if segs[k][0] >= peak_d), ns)

    return sorted(climbs, key=lambda c: c["gain_m"], reverse=True)


def _sample_elevation(pts, sample_m):
    """Resample (dist_m, elev_m) at regular sample_m intervals via linear interpolation.

    Returns [[km, elev_m], ...] from 0 to the end of the route.
    """
    if not pts:
        return []
    total = pts[-1][0]
    result = []
    target = 0.0
    j = 0
    while target <= total + 1e-9:
        while j < len(pts) - 1 and pts[j + 1][0] <= target:
            j += 1
        if j >= len(pts) - 1:
            elev = pts[-1][1]
        else:
            d1, e1 = pts[j]
            d2, e2 = pts[j + 1]
            t = (target - d1) / (d2 - d1) if d2 != d1 else 0.0
            elev = e1 + t * (e2 - e1)
        result.append([round(target / 1000, 2), round(elev, 1)])
        target += sample_m
    return result


@mcp.tool()
def analyze_gpx(path_or_content: str, sample_distance_m: int = 100) -> dict:
    """Analyze a GPX file: distance, elevation stats, top climbs, and elevation profile.

    Args:
        path_or_content: Local file path or raw GPX XML content.
        sample_distance_m: Distance between elevation profile samples in metres (default 100).

    Returns a dict with keys: distance_km, elevation_gain_m, elevation_loss_m,
    min_elev_m, max_elev_m, climbs, elevation_profile.
    elevation_profile is a list of [km, elev_m] pairs sampled every sample_distance_m.
    """
    if path_or_content.lstrip().startswith("<"):
        gpx = gpxpy.parse(path_or_content)
    else:
        with open(path_or_content) as f:
            gpx = gpxpy.parse(f)

    _elev_data.add_elevations(gpx)

    raw = [
        pt
        for track in gpx.tracks
        for seg in track.segments
        for pt in seg.points
    ]
    if not raw:
        return {"error": "No track points found."}

    pts: list[tuple[float, float]] = []
    cum = 0.0
    prev = raw[0]
    pts.append((0.0, prev.elevation or 0.0))
    for pt in raw[1:]:
        cum += _haversine(prev.latitude, prev.longitude, pt.latitude, pt.longitude)
        pts.append((cum, pt.elevation or 0.0))
        prev = pt

    elevs = [e for _, e in pts]
    gain = sum(max(pts[i + 1][1] - pts[i][1], 0) for i in range(len(pts) - 1))
    loss = sum(max(pts[i][1] - pts[i + 1][1], 0) for i in range(len(pts) - 1))

    return {
        "distance_km": round(cum / 1000, 1),
        "elevation_gain_m": round(gain),
        "elevation_loss_m": round(loss),
        "min_elev_m": round(min(elevs)),
        "max_elev_m": round(max(elevs)),
        "climbs": _find_climbs(pts),
        "elevation_profile": _sample_elevation(pts, sample_distance_m),
    }


if __name__ == "__main__":
    mcp.run()
