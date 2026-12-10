import sys
from pathlib import Path

# make `import src...` and `import api...` work when pytest runs from any folder
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
