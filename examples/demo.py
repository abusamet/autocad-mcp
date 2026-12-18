"""Run: PYTHONPATH=src python3 examples/demo.py"""
import json
from autocad_mcp.cli import demo
print(json.dumps(demo("demo-output"), indent=2))
