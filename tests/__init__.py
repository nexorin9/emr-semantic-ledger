"""tests package"""
import sys
from pathlib import Path

# Ensure the emr-semantic-ledger project root is at the front of sys.path
_project_root = Path(__file__).parent.parent
_root_str = str(_project_root.as_posix())
if _root_str not in sys.path:
    sys.path.insert(0, _root_str)

# Also ensure absolute path to src is available
_src_path = str((_project_root / "src").as_posix())
if _src_path not in sys.path:
    sys.path.insert(0, _src_path)