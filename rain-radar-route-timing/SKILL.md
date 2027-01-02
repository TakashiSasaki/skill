---
name: rain-radar-route-timing
description: Find the optimal departure time and route to avoid rain during travel by combining route directions with interactive rain cloud radar maps (such as tenki.jp and Yahoo! Weather). Use when a user asks when to depart to avoid rain, wants to check rain cloud radar along a route, or plans travel by motorcycle, bicycle, or on foot during rainy weather.
---
# Rain Radar Route Timing

Determine the best departure time and route to minimize rain exposure by combining route directions with high-resolution interactive rain cloud radar imagery and time-slider forecasts.

## When to Use

- The user wants to know the optimal departure time to avoid or minimize rain during a trip (e.g. by motorcycle, scooter, bicycle, or walking).
- The user asks to check rain cloud radar (`雨雲レーダー`) or short-term precipitation forecasts along a travel route.
- Hourly tabular forecasts (1-hour intervals) are too coarse to identify 10-to-30-minute rain gaps along a specific route.

## Steps

### 1. Identify the Route and Travel Vector

1. Use `google_maps_tool:find_directions` to get candidate routes, travel duration, and intermediate waypoints between the origin and destination.
2. Note the geographic direction of travel (e.g. south to north) and road characteristics relevant to rain safety (such as tram rails, metal grates, or shortest-duration corridors).

### 2. Check Baseline Hourly Weather

1. Use `google:search` and `google:browse` on weather forecast pages (such as `tenki.jp` and `weather.yahoo.co.jp`) to get hourly precipitation amounts, wind speed/direction, and active weather advisories.
2. Whenever **Webmux** (`webmux_search`, `webmux_read`) is bound in the current turn, proactively pair it with Google Search/Browse without waiting for `@Webmux`: use `webmux_search(..., scope='realtime')` to check real-time local ground reports (e.g. sudden downpours or road conditions on X) and `webmux_read` to read weather pages that block standard browsing.
3. Do not stop at 1-hour tabular data, as 1-hour buckets often hide short dry windows or misrepresent exact peak rain timing within the hour.

### 3. Inspect High-Resolution Rain Cloud Radar via Browser

Use `web_browser_agent:actuate` to open interactive rain cloud radar maps and inspect the exact movement of rain bands across the origin, intermediate route, and destination:

1. Navigate to `https://tenki.jp/radar/map/` (or `https://tenki.jp/rader/map/`, regional radar pages like `https://tenki.jp/radar/`, and `https://weather.yahoo.co.jp/weather/zoomradar/`).
2. **Pan the map**: Drag the map so that the entire travel corridor (origin, key roads, and destination) is centered in the viewport.
3. **Zoom in**: Click the `+` / `-` zoom buttons or use mouse wheel scrolling to zoom in until neighborhood names and major roads along the route are clearly visible.
4. **Scrub the time slider**: Move the time slider in 5-to-10-minute increments across the entire candidate travel window.
5. At each time step, record:
   - Radar echo color and intensity (none/clear, light blue, blue, green/yellow, red) at the origin, along the route, and at the destination.
   - The direction and speed of rain band movement (e.g. moving from southwest to northeast).
   - Exact start and end times of any dry gaps (no-echo zones) passing over the corridor.

### 4. Synthesize Optimal Departure Time

1. Compare the **rain cloud movement vector** with the **user's travel vector**:
   - If traveling in the same general direction as the rain clouds, wait until the trailing edge of the rain band has cleared the destination (not just the origin) so the user does not catch up to the rain mid-trip.
   - Ensure arrival occurs before the leading edge of the next approaching rain band reaches the corridor.
2. Present a time-stepped table (5-to-10-minute resolution) showing radar intensity at the origin, along the route, and at the destination, and highlight the exact recommended departure window.

## Gotchas

- **Hourly tables vs. radar images**: A 1-hour forecast table may show "light rain" for an entire hour even when radar shows a heavy band in the first 20 minutes followed by a 40-minute dry gap. Always verify with the zoomed radar map and time slider.
- **WebGL limitations on some radar sites**: If a radar page (such as Yahoo! Zoom Radar) fails to render map tiles due to browser WebGL limitations, rely on `https://tenki.jp/radar/map/` with drag-panning, `+`/`-` or wheel zooming, and slider scrubbing for visual radar confirmation.
- **Webmux binding**: Do not call `retriever:expand_tools` with `webmux_*` names (custom MCP servers are bound directly by the host environment and return `not_found` there). If Webmux is not bound in the current turn, proceed with Google Search/Browse and the browser radar check.
