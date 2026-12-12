# QUANTCONNECT.COM - Democratizing Finance, Empowering Individuals.
# Lean CLI v1.0. Copyright 2021 QuantConnect Corporation.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

import pytest
from pyfakefs.fake_filesystem import FakeFilesystem

REPOSITORY_ROOT = Path(__file__).parent.parent
MODULES_FILE = "lean/models/cli/providers.json"


@pytest.fixture
def source_tree(fs: FakeFilesystem) -> Path:
    """A minimal real copy of the package sources holding the bundled local provider definitions."""
    # setup.py runs in a subprocess, which needs the real filesystem
    fs.pause()
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for relative_path in ["setup.py", "README.md", "lean/__init__.py", "lean/models/__init__.py", "lean/models/cli/__init__.py", MODULES_FILE]:
            (root / relative_path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPOSITORY_ROOT / relative_path, root / relative_path)
        yield root
    fs.resume()


def _run_setup(directory: Path, *arguments: str) -> None:
    subprocess.run([sys.executable, "setup.py", *arguments], cwd=directory, check=True, capture_output=True)


def _assert_wheel_has_bundled_providers(dist_directory: Path) -> None:
    with zipfile.ZipFile(next(dist_directory.glob("*.whl"))) as wheel:
        assert wheel.read(MODULES_FILE) == (REPOSITORY_ROOT / MODULES_FILE).read_bytes()
        assert MODULES_FILE in wheel.read(next(name for name in wheel.namelist() if name.endswith("RECORD"))).decode()


def test_setup_wheel_records_bundled_providers(source_tree: Path) -> None:
    _run_setup(source_tree, "bdist_wheel")

    _assert_wheel_has_bundled_providers(source_tree / "dist")


def test_setup_sdist_has_bundled_providers(source_tree: Path) -> None:
    _run_setup(source_tree, "sdist")

    with tarfile.open(next((source_tree / "dist").glob("*.tar.gz"))) as sdist:
        assert next(member for member in sdist.getmembers() if member.name.endswith(MODULES_FILE)).size > 0


def test_setup_wheel_built_from_sdist_records_bundled_providers(source_tree: Path) -> None:
    _run_setup(source_tree, "sdist")
    with tarfile.open(next((source_tree / "dist").glob("*.tar.gz"))) as sdist:
        sdist.extractall(source_tree / "extracted")
    sdist_tree = next((source_tree / "extracted").iterdir())

    _run_setup(sdist_tree, "bdist_wheel")

    _assert_wheel_has_bundled_providers(sdist_tree / "dist")
