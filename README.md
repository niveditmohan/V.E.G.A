# V.E.G.A - Virtual Electronic General Assistant &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; · Mark IX

![banner](vega-banner.png)

**A private, local-first AI workspace** for research, brainstorming and parametric CAD. Talk or type; Vega keeps projects, mind maps, image research, a 3D CAD studio, weather, flights, cameras and music in one single-file web app that runs **on your own computer**.

> **Your data stays with you.** No Vega account, no Vega server, no telemetry. Your chat goes only to the AI provider you choose, using your own API key. Read the [Privacy notice](docs/PRIVACY.md) and the [Terms and disclaimer](docs/TERMS.md) before use. Vega is experimental: AI can be wrong, and CAD or electronics output must be verified before you rely on it.

![Workspace](docs/screenshots/workspace.png)

## Screenshots

<table>
  <tr>
    <th align="center">CAD studio</th>
    <th align="center">Image research</th>
  </tr>
  <tr>
    <td><img src="docs/screenshots/cad-studio.png" alt="CAD studio" width="100%"></td>
    <td><img src="docs/screenshots/image-research.png" alt="Image research" width="100%"></td>
  </tr>
  <tr>
    <th align="center">Weather</th>
    <th align="center">Flights</th>
  </tr>
  <tr>
    <td><img src="docs/screenshots/weather.png" alt="Weather" width="100%"></td>
    <td><img src="docs/screenshots/flights.PNG" alt="Flights" width="100%"></td>
  </tr>
</table>

_Screenshots use sample data._

## Quick start

You need **Python 3.9 or newer** (nothing else is required to run Vega) and a modern browser (Chrome or Edge recommended; Firefox lacks voice input).

| OS | Start |
|---|---|
| Windows | Double-click `start_vega.bat`, or run `py start_vega.py` |
| macOS / Linux | `./start_vega.sh`, or `python3 start_vega.py` |

Your browser opens at <http://127.0.0.1:8765>. On first run:

1. Read and accept the Terms and Privacy notice.
2. Pick an AI provider and paste **your own API key** (Google Gemini has a free tier; Groq and Anthropic also work). Get keys from the provider's website, set a spending limit, and never share them.
3. Optionally set your name and how Vega addresses you, and choose privacy options.

Options: `--port 9000`, `--no-browser`; environment variables `VEGA_PORT` and `VEGA_DATA` (where your data is kept).

### Optional: exact CAD

Run `setup_cad.sh` (macOS/Linux) or `setup_cad.bat` (Windows) once. It creates a private `.venv_cad` and installs [build123d](https://github.com/gumyr/build123d) (Apache-2.0, Python 3.11 to 3.14). Without it Vega uses a clearly labelled **"PREVIEW ENGINE - NOT CAD"** with primitive shapes only.

## Privacy at a glance

- Everything you create is stored in your browser and in the `data/` folder next to Vega (change it with `VEGA_DATA`). **API keys stay in browser storage only** and are never written to `data/` or exported.
- The launcher listens on `127.0.0.1` only, refuses requests from other websites, and does not log what you type or search.
- **Location is off by default**; if enabled, only a city name is given to the AI. **Unofficial sources** (DuckDuckGo scraping, community YouTube-search servers) are **off by default**.
- Settings has **Export my data** and **Erase all my data** buttons. Deleting the `data/` folder removes everything saved on disk.
- Public web services you use (weather, maps, image search and so on) can see your IP address. The full list is in the [Privacy notice](docs/PRIVACY.md).

## Legal

- Code: [MIT Licence](LICENSE). Third-party components and data attribution: [THIRD_PARTY_NOTICES](docs/THIRD_PARTY_NOTICES.md).
- [Terms of use and disclaimer](docs/TERMS.md) · [Privacy notice](docs/PRIVACY.md) · [Security policy](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md).
- Vega is independent and **not affiliated with** Google, Groq, Anthropic, or any other service it can connect to; all trademarks belong to their owners.
- You are responsible for your API costs, the content you create, and for using cameras and data sources you are allowed to use.

## Features

| Area | What you get |
|---|---|
| Orb | Dimensional canvas orb (wireframe sphere, rings, ~5k-particle shell, radial ticks). States: idle, listening (real mic level), thinking, speaking (word-boundary driven, an approximation), researching, designing, complete, error. Error is red with an explanation and is never shown as success. Adaptive quality + "Lower effects" setting, pauses when the tab is hidden. |
| Workspace | Panels around the orb (brief, plan, files, ideas, parts, next steps), connection lines, materialize animation, grow-from-panel expansion. Compact icon controls, slim auto-growing input (Enter sends, Shift+Enter newline). |
| Projects | Persistent (localStorage, mirrored to `vega_state.json` by the launcher). Decisions log, files, parts, tasks, preferences, revisions, all inspectable and editable. Tabs: Overview, Plan, CAD, Parts, Files, Ideas, plus Map, Visual, Schematic, Memory. |
| Mind map | Drag nodes, pan, zoom, collapse/expand, inline edit, status, add/delete, link files and images, compare (shift-select), AI expand, animated new edges, overlap relaxation. |
| Brainstorming | Save / reject / combine / vary ideas, trade-off compare, turn an idea into plan steps. |
| Image research | Parallel providers (DuckDuckGo via launcher, Openverse, Wikimedia Commons, Flickr), per-provider status, rank + de-duplicate, source and licence captions, lead image + gallery, multi-select compare, pin to project, FLIP grow/shrink lightbox. |
| Research synthesis | "How does X work": cited steps (or an explicit `unverified` tag), components and roles, sources, related ideas, and a diagram that is labelled **AI-GENERATED**. Reference photos are labelled as retrieved, not generated. |
| Image generation | Styles (engineering, sketch, isometric, technical, product, exploded), regenerate, 3 variations, compare, save to project, download, always labelled AI-generated. Default provider Pollinations (no key, prompts are sent to image.pollinations.ai). Optional Gemini image model uses your Gemini key and **may use paid quota**. |
| CAD studio | Own WebGL renderer (Canvas2D fallback when WebGL is missing). Free 360° orbit with no pole limit, pan, zoom, picking, axes gizmo, solid / translucent / wireframe / neutral, dimensions, section (uncapped, labelled), exploded view, optional particle reveal. Left: components, features, parameters, measured dimensions. Right: notes, validation, current operation, revision history. Bottom: orbit/pan/zoom/fit/reset/front/top/right/iso/export/undo/redo + edit box. |
| CAD edits | Parametric: UPPER_CASE parameters can be edited directly or by phrases such as "increase the width by 10 mm" with **no AI call** and a measured before/after check. Other edits go through the AI with the current source, with up to 3 attempts fed the error. A failed or invalid edit keeps the last valid version. Append-only version history with undo, redo, jump, and a SHA-256 of each STL. |
| Validation | Before a design is reported done: generation succeeded, bounding box vs the `# EXPECT:` size, solid validity and count, STL/STEP/SVG exist, preview mesh vs measured model, warnings recorded. After a deliberate parameter edit the EXPECT line is refreshed to the new measured size (stated in the revision note). |
| Voice in the viewport | "rotate the model", "turn it around", "show the top / front / iso", "zoom in / out", "focus on the selected part", "stop rotating", "wireframe", "section", "explode" all call real viewport methods. |
| Info views | Weather (icons, hourly, daily, source + reading time), flights (source + fetch time, routes only when found), cameras (status, last-frame time per tile, expand). |

## Tool / capability layer

Every capability below is a function in `VEGA.html` reached through `smartRoute()` (voice or text), with explicit permissions.

| Capability | Input | Output | Permission / boundary | Errors and progress |
|---|---|---|---|---|
| Web research | query | sources (title, URL, text) | launcher `/fetch` blocks localhost and private ranges | status chips, "unverified" tag when nothing retrieved |
| Image search | query, page | ranked, de-duplicated items | read-only, 7 s per-provider timeout | per-provider OK/failed chip |
| Image generation | prompt, style, seed | image blob (AI-labelled) | sends the prompt to the chosen provider; Gemini may bill | visible status, error shown, never a fake image |
| Project store | project JSON | saved project | browser storage; warns when full | toast on failure |
| File ops | name, bytes | file under `data/projects/<project>/` | launcher only; path sanitised and checked to stay inside that folder; delete asks for confirmation | HTTP error surfaced in the UI |
| CAD build | build123d source | STL, STEP, SVG, meta.json (measured size, volume, validity) | `cad_runner.py` in `.venv_cad`, AST allow-list, 120 s timeout | stderr returned, version kept |
| CAD edit / export | text or parameter | new version / saved file | writes only into the project folder | last valid version kept |
| Weather, flights, cameras | place | map / tiles | public APIs only; no camera credentials stored | disconnected / NO SIGNAL states |

## Security notes

- The launcher binds to `127.0.0.1`, and rejects a foreign `Origin`, a wrong `Host` (DNS-rebinding guard) and `Sec-Fetch-Site: cross-site`. Do not expose it to a network.
- File routes are scoped to `data/projects/<id>/`, names are sanitised, and path containment is verified. The `/fetch` helper blocks private, loopback and link-local addresses, including via redirects.
- Generated CAD code runs through `cad_runner.py` with an AST allow-list (imports limited to `build123d`, `math`, `typing`; no `open/exec/eval/__import__`, no dunder attributes). **This is a best-effort filter, not a sandbox.** For untrusted prompts run Vega in a container or VM.
- SVG from the AI is sanitised (script, foreignObject, image, iframe, use, `on*`, `href` removed) before display.
- Only add cameras and streams you own or are authorised to view. Vega stores no camera credentials.
- Electrical examples are low-voltage educational concepts, labelled unverified. Check component ratings before building anything.
- Report vulnerabilities privately; see [SECURITY.md](SECURITY.md).

## Credits

build123d (Apache-2.0) is the CAD engine; Leaflet and hls.js are loaded from a CDN. The project `nazirlouis/ada_v2` (MIT) was read for architecture ideas only; **no code was copied**. See [THIRD_PARTY_NOTICES](docs/THIRD_PARTY_NOTICES.md).

## Tests (tests/)

- `python -m unittest tests.test_cad_runner tests.test_launcher`: unit tests against a stub engine (no build123d needed) plus the real launcher's security checks.
- `python tests/smoke_build123d.py`: real build123d (run after the CAD setup).
- `tests/mock_server.py` is a **test double** for the launcher (its "CAD engine" just writes a box of the parameter size). `flow1..5.py` drive the real page in headless Chrome against it with a mocked AI: project creation, panels, all tabs, image search/lightbox/compare/pin, research, generation, CAD create/edit/undo/redo/failed-edit/voice/orbit/export/reload persistence, responsive sizes, reduced motion, chat streaming and error states. `view_harness.py` tests the viewer in WebGL and software modes.

## Known limitations (honest list)

1. The Windows PowerShell launcher (`start_vega.ps1`) was written without PowerShell available to run it and is **untested**. The cross-platform `start_vega.py` is tested and is the recommended launcher on every OS, including Windows.
2. Real build123d was not available where this was built. The CAD runner was tested against a stub; STEP/SVG output and the `Pos/fillet/filter_by` idioms in the prompt are validated only when **you** run `setup_cad.bat` (its smoke test covers an enclosure).
3. Gemini image generation and editing is implemented but untested. Without it, "edit" re-renders from a changed prompt and says so.
4. Microphone level was not tested with a real microphone. Speaking amplitude is approximate because browsers expose no audio data for speech synthesis.
5. Leaflet-based views (weather, flights, quakes) load their map library from a CDN; they were syntax-checked but not rendered in testing. Cameras were rendered with mocked feeds.
6. The section view is uncapped geometry (cut faces are shaded, not filled). No assembly constraints, no dimension drawing export beyond the SVG projection.
7. The viewport is a custom renderer, not Three.js, to avoid a CDN dependency; very large meshes (hundreds of thousands of triangles) may be slow.
8. Image search depends on third-party endpoints (DuckDuckGo scraping via the launcher is fragile) and Pollinations availability.
9. No accuracy percentage is claimed for AI explanations. Cited steps point to the sources actually retrieved, everything else is tagged unverified.

## License

[MIT](LICENSE)
