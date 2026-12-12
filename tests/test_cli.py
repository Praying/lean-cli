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

import os
import re
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import List, Optional

import pytest


@pytest.fixture(autouse=True)
def fake_filesystem() -> None:
    """A pytest fixture which disables the mocking of the filesystem for the tests in this file."""
    return


@pytest.fixture(autouse=True)
def requests_mock() -> None:
    """A pytest fixture which disables the mocking of HTTP requests for the tests in this file."""
    return


def run_command(args: List[str],
                cwd: Optional[Path] = None,
                input: List[str] = [],
                expected_return_code: int = 0,
                expected_output: Optional[str] = None,
                timeout: int = 120) -> str:
    """Runs a command and runs assertions on the return code and output.

    :param args: the command to run
    :param cwd: the directory to run the command in, or None to use the current directory
    :param input: the lines to provide to stdin
    :param expected_return_code: the expected return code of the command
    :param expected_output: the string the output of the command is expected to contain
    :param timeout: the timeout of the command in seconds
    :return: the output of the command
    """
    print(f"Running {args}")

    try:
        process = subprocess.run(args,
                                 cwd=cwd,
                                 input=str.encode("\n".join(input) + "\n"),
                                 stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT,
                                 timeout=timeout)
    except subprocess.TimeoutExpired as error:
        print(error.stdout.decode("utf-8"))
        raise error

    output = process.stdout.decode("utf-8")
    print(output)

    assert process.returncode == expected_return_code

    if expected_output is not None:
        assert expected_output in output

    return output


@pytest.mark.skipif(os.environ.get("LEAN_DOCKER_TESTS") != "1", reason="Set LEAN_DOCKER_TESTS=1 for Docker integration")
def test_cli(tmp_path, monkeypatch) -> None:
    """Tests the CLI by actually calling it like a real user would do.

    Unlike "normal" tests, this file only contains a single test method which steps through all commands.
    This is done on purpose to make the test as close to what real users do as possible.
    """
    monkeypatch.setenv("HOME", str(tmp_path))
    test_dir = tmp_path / "workspace"
    test_dir.mkdir()
    python_project_name = "Python Project"
    csharp_project_name = "CSharp Project"

    # Download sample data and LEAN configuration file
    run_command(["lean", "init"], cwd=test_dir, input=["python"])
    assert (test_dir / "data").is_dir()
    assert (test_dir / "lean.json").is_file()

    # Generate random data
    # This is the first command that uses the LEAN Docker image, so we increase the timeout to have time to pull it
    generate_output = run_command(["lean", "data", "generate",
                                   "--start", "20150101",
                                   "--symbol-count", "1",
                                   "--resolution", "Daily"],
                                  cwd=test_dir,
                                  timeout=600)
    assert "Begin data generation" in generate_output
    symbol_match = re.search(r"Symbol\[1\]: ([A-Z]+)", generate_output)
    assert symbol_match is not None
    assert (test_dir / "data" / "equity" / "usa" / "daily" / f"{symbol_match.group(1).lower()}.zip").is_file()

    # Configure global settings
    run_command(["lean", "config", "set", "default-language", "csharp"])
    run_command(["lean", "config", "get", "default-language"], expected_output="csharp")
    run_command(["lean", "config", "unset", "default-language"])
    run_command(["lean", "config", "get", "default-language"], expected_return_code=1)
    run_command(["lean", "config", "set", "default-language", "python"])
    run_command(["lean", "config", "get", "default-language"], expected_output="python")
    list_output = run_command(["lean", "config", "list"])
    assert len(re.findall(r"default-language[ ]+[^ ] python", list_output)) == 1

    # Create Python project
    run_command(["lean", "create-project", "--language", "python", python_project_name], cwd=test_dir)
    python_project_dir = test_dir / python_project_name
    assert (python_project_dir / "main.py").is_file()
    assert (python_project_dir / "research.ipynb").is_file()
    assert (python_project_dir / "config.json").is_file()
    assert (python_project_dir / ".vscode" / "launch.json").is_file()
    assert (python_project_dir / ".vscode" / "settings.json").is_file()
    assert (python_project_dir / ".idea" / f"{python_project_name}.iml").is_file()
    assert (python_project_dir / ".idea" / "misc.xml").is_file()
    assert (python_project_dir / ".idea" / "modules.xml").is_file()
    assert (python_project_dir / ".idea" / "workspace.xml").is_file()

    # Create C# project
    run_command(["lean", "create-project", "--language", "csharp", csharp_project_name], cwd=test_dir)
    csharp_project_dir = test_dir / csharp_project_name
    assert (csharp_project_dir / "Main.cs").is_file()
    assert (csharp_project_dir / "Research.ipynb").is_file()
    assert (csharp_project_dir / "config.json").is_file()
    assert (csharp_project_dir / f"{csharp_project_name}.csproj").is_file()
    assert (csharp_project_dir / ".vscode" / "launch.json").is_file()

    # Add custom Python library
    run_command(["lean", "library", "add", python_project_name, "qrcode"], cwd=test_dir)
    assert (python_project_dir / "requirements.txt").is_file()
    assert f"qrcode==" in (python_project_dir / "requirements.txt").read_text(encoding="utf-8")

    # Cannot add custom Python library incompatible with lean.constants.LEAN_PYTHON_VERSION
    run_command(["lean", "library", "add", python_project_name, "PyS3DE"], cwd=test_dir, expected_return_code=1)

    # Cannot add custom Python library without version when it's not on PyPI
    run_command(["lean", "library", "add", python_project_name, str(uuid.uuid4())],
                cwd=test_dir,
                expected_return_code=1)

    # Cannot add custom Python library with version when version is invalid
    run_command(["lean", "library", "add", python_project_name, "matplotlib", "--version", "0.0.0.0.0.1"],
                cwd=test_dir,
                expected_return_code=1)

    # Cannot add custom Python library with version when version is incompatible with lean.constants.LEAN_PYTHON_VERSION
    run_command(["lean", "library", "add", python_project_name, "matplotlib", "--version", "2.2.3"],
                cwd=test_dir,
                expected_return_code=1)

    # Add custom C# library
    run_command(["lean", "library", "add", csharp_project_name, "Microsoft.ML"], cwd=test_dir)
    csproj_file = csharp_project_dir / f"{csharp_project_name}.csproj"
    assert 'Include="Microsoft.ML"' in csproj_file.read_text(encoding="utf-8")

    # Cannot add custom C# library without version when it's not on NuGet
    run_command(["lean", "library", "add", csharp_project_name, str(uuid.uuid4())],
                cwd=test_dir,
                expected_return_code=1)

    # Copy over algorithms containing a SPY buy-and-hold strategy with custom libraries
    fixtures_dir = Path(__file__).parent / "fixtures"
    shutil.copy(fixtures_dir / "local" / "main.py", python_project_dir / "main.py")
    shutil.copy(fixtures_dir / "local" / "Main.cs", csharp_project_dir / "Main.cs")

    # Backtest Python project locally
    run_command(["lean", "backtest", python_project_name], cwd=test_dir, expected_output="Total Orders 1")
    python_backtest_dirs = list((python_project_dir / "backtests").iterdir())
    assert len(python_backtest_dirs) == 1

    # Backtest C# project locally
    run_command(["lean", "backtest", csharp_project_name], cwd=test_dir, expected_output="Total Orders 1")
    csharp_backtest_dirs = list((csharp_project_dir / "backtests").iterdir())
    assert len(csharp_backtest_dirs) == 1

    # Remove custom Python library
    run_command(["lean", "library", "remove", python_project_name, "qrcode"], cwd=test_dir)
    assert f"qrcode==" not in (python_project_dir / "requirements.txt").read_text(encoding="utf-8")

    # Remove custom C# library
    run_command(["lean", "library", "remove", csharp_project_name, "Microsoft.ML"], cwd=test_dir)
    assert 'Include="Microsoft.ML"' not in csproj_file.read_text(encoding="utf-8")

    # Custom Python library is removed, so Python backtest should now fail
    run_command(["lean", "backtest", python_project_name], cwd=test_dir, expected_return_code=1)

    # Custom C# library is removed, so C# backtest should now fail
    run_command(["lean", "backtest", csharp_project_name], cwd=test_dir, expected_return_code=1)

    # Generate reports
    # Report generation runs in the LEAN Docker image and its rendering time varies a lot between runs,
    # so we use a larger timeout to avoid spurious failures
    python_results_file = next(f for f in python_backtest_dirs[0].iterdir() if
                               f.suffix == ".json" and f.stem.isdigit())
    run_command(["lean", "report",
                 "--backtest-results", str(python_results_file),
                 "--report-destination", "python.html"], cwd=test_dir, timeout=600)

    csharp_results_file = next(f for f in csharp_backtest_dirs[0].iterdir() if
                               f.suffix == ".json" and f.stem.isdigit())
    run_command(["lean", "report",
                 "--backtest-results", str(csharp_results_file),
                 "--report-destination", "csharp.html"], cwd=test_dir, timeout=600)

    assert (test_dir / "python.html").is_file()
    assert (test_dir / "csharp.html").is_file()

    assert not (tmp_path / ".lean" / "credentials").exists()
