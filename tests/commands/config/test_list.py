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

from unittest import mock

from click.testing import CliRunner
from rich.console import ConsoleDimensions

from lean.commands import lean
from lean.container import container


@mock.patch("rich.console.Console.size", new_callable=mock.PropertyMock)
def test_config_list_lists_all_options(size) -> None:
    size.return_value = ConsoleDimensions(1000, 1000)

    result = CliRunner().invoke(lean, ["config", "list"])

    assert result.exit_code == 0

    for option in container.cli_config_manager.all_options:
        assert option.key in result.output
        assert option.description in result.output


@mock.patch("rich.console.Console.size", new_callable=mock.PropertyMock)
def test_config_list_excludes_account_settings(size) -> None:
    size.return_value = ConsoleDimensions(1000, 1000)
    result = CliRunner().invoke(lean, ["config", "list"])
    assert result.exit_code == 0
    assert "user-id" not in result.output
    assert "api-token" not in result.output
