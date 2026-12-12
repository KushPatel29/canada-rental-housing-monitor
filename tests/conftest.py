import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
sys.path.insert(0, str(ROOT / "synthetic"))
sys.path.insert(0, str(ROOT / "tests" / "fixtures"))

SILVER = Path(os.environ.get("RM_SILVER", ROOT / "data" / "silver"))
GOLD = Path(os.environ.get("RM_GOLD", ROOT / "data" / "gold"))
SYNTHETIC = Path(os.environ.get("RM_SYNTHETIC", ROOT / "data" / "raw_synthetic"))
