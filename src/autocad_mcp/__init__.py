# SPDX-License-Identifier: MIT
"""autocad-mcp: zero-dependency AutoCAD MCP server (DXF). Author: Abu Samet Ibna Haque."""
__version__ = "0.1.0"
from .drawing import Drawing
from .dxf import drawing_to_dxf, inspect_dxf
__all__ = ["Drawing", "drawing_to_dxf", "inspect_dxf", "__version__"]
