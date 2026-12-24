from pathlib import Path
import os

import pytest

from haenv.bench.sets import DEFAULT, load
from haenv.locations import resource_path


@pytest.fixture(scope="session")
def board():
    if path := os.environ.get("HAENV_TEST_SET"):
        return load(Path(path))
    if not resource_path(f"benchmarks/sets/{DEFAULT}").is_dir():
        pytest.skip("benchmarks/sets/board-1.8 is absent and HAENV_TEST_SET is unset")
    return load(DEFAULT)
