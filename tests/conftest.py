"""pytest configuration - must be loaded first"""
import sys as _sys
from pathlib import Path

# Fix sys.path FIRST, before any other imports
_project_root = Path(__file__).parent.parent
_root = str(_project_root)
_src = str(_project_root / "src")

# Remove any conflicting paths
_conflicting = [p for p in _sys.path if "round_003_20260517" in p or "src.data.parser" in p]
for p in _conflicting:
    _sys.path.remove(p)

# Insert our paths at the front
_sys.path.insert(0, _root)
_sys.path.insert(0, _src)