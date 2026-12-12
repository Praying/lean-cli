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

import pytest
from click.testing import CliRunner

from lean.commands import lean


def test_lean_shows_help_when_called_without_arguments() -> None:
    result = CliRunner().invoke(lean, [])

    assert result.exit_code == 0
    assert "Usage: lean [OPTIONS]" in result.output


def test_lean_shows_help_when_called_with_help_option() -> None:
    result = CliRunner().invoke(lean, ["--help"])

    assert result.exit_code == 0
    assert "Usage: lean [OPTIONS]" in result.output


def test_lean_shows_error_when_running_unknown_command() -> None:
    result = CliRunner().invoke(lean, ["this-command-does-not-exist"])

    assert result.exit_code != 0
    assert "No such command" in result.output


def test_lean_runs_top_level_commands_by_unique_prefix() -> None:
    result = CliRunner().invoke(lean, ["ba", "--help"])

    assert result.exit_code == 0
    assert "Backtest a project locally" in result.output
    assert "backtest" in result.output


def test_lean_runs_nested_commands_by_unique_prefix() -> None:
    result = CliRunner().invoke(lean, ["config", "ge", "--help"])

    assert result.exit_code == 0
    assert "Get the current value of a configurable option." in result.output
    assert "KEY" in result.output


def test_lean_reports_ambiguous_prefixes() -> None:
    result = CliRunner().invoke(lean, ["c"])

    assert result.exit_code != 0
    assert "Too many matches: config, create-project" in result.output


@pytest.mark.parametrize("command", ["cloud", "private-cloud", "login", "logout", "whoami"])
def test_remote_commands_are_not_registered(command: str) -> None:
    result = CliRunner().invoke(lean, [command, "--help"])
    assert result.exit_code == 2
    assert "No such command" in result.output


@pytest.mark.parametrize("args", [["init", "--organization", "abc"],
                                  ["data", "download", "--dataset", "sample"],
                                  ["data", "download", "--data-provider-historical", "QuantConnect"],
                                  ["data", "download", "--project", "123"]])
def test_remote_options_are_rejected(args, requests_mock) -> None:
    result = CliRunner().invoke(lean, args)
    assert result.exit_code == 2
    assert not requests_mock.calls
