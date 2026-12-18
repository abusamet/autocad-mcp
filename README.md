<p align="center"><img src="assets/banner.svg" alt="autocad-mcp banner" width="100%"></p>

# autocad-mcp

**AI floor plans, katha plot layouts and BOQ for AutoCAD — 38 MCP tools, DXF output, zero dependencies.**

![License: MIT](https://img.shields.io/badge/License-MIT-C9A227) ![Python](https://img.shields.io/badge/Python-3.11%2B-0A1F44) ![MCP](https://img.shields.io/badge/MCP-stdio-0A1F44) ![Tests](https://img.shields.io/badge/tests-54%20passing-1a9850) ![PRs Welcome](https://img.shields.io/badge/PRs-welcome-C9A227)

## Why This Exists
Existing AutoCAD MCP servers need Windows + live AutoCAD COM, or the `ezdxf`
dependency, and focus on mechanical/P&ID work. **autocad-mcp** is original,
stdlib-only Python: an MCP client (Claude Desktop, Cursor, any MCP client)
draws real DXF files on any OS — with Bangladesh-first tools: katha/decimal
units, plot setbacks, RAJUK FAR/coverage general guidance, Bangla/Banglish
commands ("3 katha plot e 2 bed room plan"), and brick/cement/rod takeoff + BOQ.
Research notes: [docs/research.md](docs/research.md).

## Key Features
- **38 MCP tools** over stdio JSON-RPC: entities (line/circle/arc/rectangle/
  polyline/text/dimension/hatch), layers, blocks, session drawing
- **Generators**: floor plan (rooms/doors/windows), plot layout (setbacks/road/
  coverage), staircase calculator, structural column/beam concept grid
- **Advanced**: parametric grid-snap + wall-thickness offset, constraint checks,
  generative adjacency scoring, orientation + sunlight/ventilation hints,
  isometric 3D extrusion preview, AIA layer naming, audit/repair, history diff
- **Bangladesh**: katha/decimal conversion, `rajuk_check` FAR/coverage/setback
  general guidance, Bangla/English `parse_command`, quantity takeoff + BOQ CSV
- **Export**: DXF R12 (AC1009, recommended) / R2000 (AC1015, LWPOLYLINE),
  SVG preview, AutoLISP `TN-DRAW` script, DXF inspector, BOM

<p align="center"><img src="assets/architecture.svg" alt="architecture" width="100%"></p>

## Quick Start
```bash
git clone https://github.com/abusamet/autocad-mcp.git
cd autocad-mcp
PYTHONPATH=src python3 -m autocad_mcp demo --out demo-output   # DXF + SVG + 3D + AutoLISP
PYTHONPATH=src python3 -m autocad_mcp parse "3 katha plot e 2 bed room 2 bath living kitchen"
PYTHONPATH=src python3 -m autocad_mcp rajuk 3 30 6
PYTHONPATH=src python3 -m unittest discover -s tests           # 54 tests
```
Not on PyPI; install from git: `pip install git+https://github.com/abusamet/autocad-mcp.git`

## MCP Client Config
Claude Desktop (`claude_desktop_config.json`) / Cursor (`mcp.json`):
```json
{
  "mcpServers": {
    "autocad": {
      "command": "python3",
      "args": ["-m", "autocad_mcp", "serve"],
      "env": {"PYTHONPATH": "/path/to/autocad-mcp/src"}
    }
  }
}
```
Then ask: *"3 katha plot e 2 bed room plan banao, DXF export dao"* — the agent
parses the brief, checks general RAJUK guidance, draws the floor plan, validates
it and exports DXF + SVG preview.

## Agentic Prompts & Automation
- [prompts/system_agent.md](prompts/system_agent.md) — design agent workflow + guardrails
- [prompts/automation_workflow.md](prompts/automation_workflow.md) — brief-to-DXF pipeline

## Limitations (honest)
- DXF interchange + AutoLISP script; **no live AutoCAD COM control** and no DWG writing.
- R2000 export is best-effort; R12 is the safe interchange default.
- Hatch pattern clips to bounding box; dimensions are line+label (R12-safe).
- Structural grid, takeoff/BOQ and RAJUK check are **concept/estimate/general
  guidance only** — verify with a licensed engineer/architect and RAJUK/ECPS officially.
- Sample data is fictional.

## Roadmap
- DWG via external converter hooks, elevation/section generators, door/window
  schedule, electrical/plumbing layers, ECPS drawing-set checklist export.

## Contributing
PRs welcome — keep zero-dependency, add tests, fictional data only.

## License
MIT © 2026 Abu Samet Ibna Haque
