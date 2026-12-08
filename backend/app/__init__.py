"""TelecomPulse Morocco — Backend application package.

Adds the project root to sys.path so the `ml` package (training,
preprocessing, explainability) is importable from the API process.
"""

import sys
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
