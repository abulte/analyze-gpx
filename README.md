# gpx-mcp

MCP server that analyses a GPX file and returns elevation statistics and the top 5 climbs.

## Tool

`analyze_gpx(path: str) -> str`

```
Distance:       142.3 km
Elevation gain: 3 847 m
Elevation loss: 3 912 m
Min elevation:  312 m
Max elevation:  2 115 m

Top climbs:
  1. 47.2 km  —  12.4 km · 1 203 m · 9.7%
  2. 98.6 km  —  8.1 km · 872 m · 10.8%
  3. 12.0 km  —  6.3 km · 541 m · 8.6%
  4. 71.4 km  —  4.7 km · 398 m · 8.5%
  5. 31.9 km  —  3.2 km · 214 m · 6.7%
```

Missing elevations are filled automatically from [SRTM](https://www2.jpl.nasa.gov/srtm/) tiles (downloaded on first use, then cached).

## Install

```bash
uv run mcp install server.py --name "GPX Elevation" --with-editable .
```

Restart Claude Desktop after running.

## Stack

- [gpxpy](https://github.com/tkrajina/gpxpy) — GPX parsing
- [srtm.py](https://github.com/tkrajina/srtm.py) — SRTM elevation tiles
- [FastMCP](https://github.com/jlowin/fastmcp) — MCP server framework
- [uv](https://github.com/astral-sh/uv) — dependency management, no install step
