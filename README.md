# analyze-gpx

GPX route analysis: elevation profile, climb detection, and weather forecast. Runs as an MCP tool or a CLI.

## Setup

```bash
uv sync
```

For weather support, create a `.env` with your Pirate Weather key (get one at [pirateweather.net](https://pirateweather.net)):

```
PIRATEWEATHER_API_KEY=your_key_here
```

Missing elevations are filled automatically from [SRTM](https://www2.jpl.nasa.gov/srtm/) tiles, downloaded on first use and cached locally.

## CLI

```bash
# Basic analysis
python cli.py route.gpx

# With weather (ride starting Saturday at 9am)
python cli.py route.gpx --start-dt "2026-05-10T09:00"

# Custom speed assumption and sample resolution
python cli.py route.gpx --start-dt "2026-05-10T09:00" --speed-kmh 25 --sample-m 250

# Show full elevation profile
python cli.py route.gpx --verbose
```

## MCP

Install into Claude Desktop:

```bash
uv run mcp install server.py --name "GPX Elevation" --with-editable .
```

### Tool: `analyze_gpx`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `path_or_content` | string | — | File path or raw GPX XML |
| `sample_distance_m` | int | 100 | Metres between elevation profile samples |
| `start_dt` | string | — | ISO datetime for ride start, e.g. `"2026-05-10T09:00"` |
| `speed_kmh` | float | 20.0 | Average speed used to estimate arrival times at weather waypoints |

Returns a dict with `distance_km`, `elevation_gain_m`, `elevation_loss_m`, `min_elev_m`, `max_elev_m`, `climbs`, `elevation_profile`, and (if `start_dt` provided) `weather`.

## Output

**Climbs** — detected with RDP simplification + fractional descent tolerance. Filtered to ≥ 2% average grade, ≥ 500 m length, ≥ 30 m gain.

**Elevation profile** — `[[km, elev_m], ...]` sampled every `sample_distance_m` metres via linear interpolation on cumulative distance (not raw GPX point count).

**Weather** — [Pirate Weather](https://pirateweather.net) forecast sampled every 25 km along the route. Includes temperature, feels-like, wind speed/bearing, precipitation probability, and a text summary. Accepts start dates up to 7 days ahead; past dates use the time machine endpoint automatically.

## Stack

- [gpxpy](https://github.com/tkrajina/gpxpy) — GPX parsing
- [srtm.py](https://github.com/tkrajina/srtm.py) — SRTM elevation tiles
- [FastMCP](https://github.com/jlowin/fastmcp) — MCP server framework
- [httpx](https://www.python-httpx.org) — HTTP client for weather API
- [minicli](https://github.com/jlongman/minicli) — CLI wrapper
- [uv](https://github.com/astral-sh/uv) — dependency management
