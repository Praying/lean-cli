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

from pathlib import Path

import pytest
from click.testing import CliRunner

from lean.commands import lean
from lean.container import container
from tests.test_helpers import create_fake_lean_cli_directory


def assert_project_exists(path: str) -> None:
    project_dir = (Path.cwd() / path)

    assert project_dir.exists()
    assert (project_dir / "main.py").exists()
    assert (project_dir / "research.ipynb").exists()


def assert_project_does_not_exist(path: str) -> None:
    project_dir = (Path.cwd() / path)
    assert not project_dir.exists()


def test_delete_project_removes_only_the_local_directory() -> None:
    create_fake_lean_cli_directory()
    project = Path.cwd() / "Python Project"
    container.project_config_manager.get_project_config(project).set("cloud-id", 11)
    assert_project_exists(project.name)
    result = CliRunner().invoke(lean, ["delete-project", project.name])
    assert result.exit_code == 0
    assert_project_does_not_exist(project.name)
    assert Path("CSharp Project/Main.cs").is_file()


@pytest.mark.parametrize("path", ["11", "data"])
def test_delete_project_rejects_non_project_paths(path: str) -> None:
    create_fake_lean_cli_directory()
    result = CliRunner().invoke(lean, ["project-delete", path])
    assert result.exit_code != 0
    assert (Path.cwd() / "data").exists()
    assert_project_exists("Python Project")
