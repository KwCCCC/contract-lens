"""mock_contract/tests/ 가 mock_contract/scripts/ 의 모듈을 직접 import 할 수 있도록 sys.path 에 추가."""
from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
