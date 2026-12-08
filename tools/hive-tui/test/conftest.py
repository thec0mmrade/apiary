import shutil
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

REPO = HERE.parents[2]
COMMONS = REPO / "commons"
TEMPLATES = REPO / "templates"
FIXTURE_RUN = HERE / "fixtures" / "run"


@pytest.fixture
def run_dir(tmp_path: Path) -> Path:
    dst = tmp_path / "run"
    shutil.copytree(FIXTURE_RUN, dst)
    return dst
