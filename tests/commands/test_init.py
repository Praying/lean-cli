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

import tempfile
import zipfile
from pathlib import Path
from typing import Optional
from unittest import mock

import pytest
from click.testing import CliRunner
from responses import RequestsMock

from lean.commands import lean
from lean.commands.init import _download_repository
from lean.container import container


@pytest.fixture(autouse=True)
def create_fake_archive(requests_mock: RequestsMock) -> None:
    archive_path = Path(tempfile.mkdtemp()) / "archive.zip"

    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("Lean-master/Data/equity/readme.md", "# This is just a test")
        archive.writestr("Lean-master/Launcher/config.json", """
{
  // this configuration file works by first loading all top-level
  // configuration items and then will load the specified environment
  // on top, this provides a layering affect. environment names can be
  // anything, and just require definition in this file. There's
  // two predefined environments, 'backtesting' and 'live', feel free
  // to add more!

  "environment": "backtesting", // "live-paper", "backtesting", "live-interactive", "live-interactive-iqfeed"

  // previous account defaults
  "job-user-id": "0",
  "api-access-token": "",
  "job-organization-id": "",

  // data documentation
  "data-folder": "data"
}
        """.strip())

    with open(archive_path, "rb") as archive:
        requests_mock.assert_all_requests_are_fired = False
        requests_mock.add(requests_mock.GET, "https://github.com/QuantConnect/Lean/archive/master.zip", archive.read())


def test_init_aborts_when_config_file_already_exists() -> None:
    (Path.cwd() / "lean.json").touch()

    result = CliRunner().invoke(lean, ["init"])

    assert result.exit_code != 0


def test_init_aborts_when_data_directory_already_exists() -> None:
    (Path.cwd() / "data").mkdir()

    result = CliRunner().invoke(lean, ["init"])

    assert result.exit_code != 0


def test_init_prompts_for_confirmation_when_directory_not_empty() -> None:
    (Path.cwd() / "my-custom-file.txt").touch()

    result = CliRunner().invoke(lean, ["init"], input="n\n")

    assert result.exit_code != 0
    assert "continue?" in result.output


def test_init_prompts_for_default_language_when_not_set_yet() -> None:
    result = CliRunner().invoke(lean, ["init"], input="csharp\n")

    assert result.exit_code == 0

    assert container.cli_config_manager.default_language.get_value() == "csharp"


def test_init_creates_data_directory_from_repo() -> None:
    result = CliRunner().invoke(lean, ["init"], input="csharp\n")

    assert result.exit_code == 0

    readme_path = Path.cwd() / "data" / "equity" / "readme.md"
    assert readme_path.exists()

    with open(readme_path) as readme_file:
        assert readme_file.read() == "# This is just a test"


def test_init_creates_clean_config_file_from_repo(requests_mock: RequestsMock) -> None:
    result = CliRunner().invoke(lean, ["init", "--language", "python"])
    assert [call.request.url for call in requests_mock.calls] == ["https://github.com/QuantConnect/Lean/archive/master.zip"]

    assert result.exit_code == 0

    config_path = Path.cwd() / "lean.json"
    assert config_path.exists()
    assert container.lean_config_manager.get_lean_config() == {"data-folder": "data"}
    assert not (Path.home() / ".lean" / "credentials").exists()


@pytest.mark.parametrize("content_length,expected_progress", [(None, "3.0 MB"), (3 * 1024 * 1024, "100% (3.0/3.0 MB)")])
def test_download_repository_shows_progress_on_a_single_line(requests_mock: RequestsMock,
                                                              content_length: Optional[int],
                                                              expected_progress: str) -> None:
    from io import StringIO
    from rich.console import Console

    chunks = [b"0" * 1024 * 1024] * 3
    response = mock.Mock()
    response.headers = {} if content_length is None else {"content-length": str(content_length)}
    response.iter_content.return_value = chunks
    container.http_client = mock.Mock()
    container.http_client.get.return_value = response

    output = StringIO()
    container.logger._console = Console(file=output, width=100)

    output_path = Path.cwd() / "archive.zip"
    _download_repository(output_path)

    assert output_path.read_bytes() == b"".join(chunks)

    progress_lines = [line for line in output.getvalue().splitlines() if "MB" in line]
    assert len(progress_lines) == 1
    assert progress_lines[0].rstrip().endswith(expected_progress)
