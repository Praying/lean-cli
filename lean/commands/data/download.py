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
from datetime import datetime
from json import dump, loads
from pathlib import Path

from docker.types import Mount
from typing import Any, Dict, List, Optional
from click import command, option, prompt
from lean.click import LeanCommand, CaseInsensitiveChoice
from lean.components.util.json_modules_handler import config_build_for_name
from lean.constants import DEFAULT_ENGINE_IMAGE
from lean.container import container
from lean.models.api import QCResolution, QCSecurityType, QCDataType
from lean.models.click_options import get_configs_for_options, options_from_json
from lean.models.data import DatasetDateOption, DatasetTextOption, DatasetTextOptionTransform, OptionResult
from lean.models.logger import Option
from lean.models.cli import cli_data_downloaders

# Local reads do not need a downloader.
_downloaders = [provider for provider in cli_data_downloaders if provider.get_name() != "Local"]

# Match CLI display names to the case-sensitive sibling fork directories.
_local_brokerages = {
    "Binance": "Binance",
    "Bybit": "ByBit",
    "Coinbase Advanced Trade": "Coinbase",
    "dYdX": "dYdX",
    "Kraken": "Kraken",
    "Oanda": "OANDA",
}


def _get_historical_data_provider() -> str:
    options = [Option(id=provider.get_name(), label=provider.get_name()) for provider in _downloaders]
    return container.logger.prompt_list("Select a historical data provider", options)


def _get_download_specification_from_config(data_provider_config_json: Dict[str, Any], default_param: List[str],
                                            key_config_data: str) -> List[str]:
    """
    Get parameter from data provider config JSON or return default parameters.

    Args:
    - data_provider_config_json (Dict[str, Any]): Configuration JSON.
    - default_param (List[str]): Default parameters.
    - key_config_data (str): Key to look for in the config JSON.

    Returns:
    - List[str]: List of parameters.
    """

    if data_provider_config_json and "module-specification" in data_provider_config_json:
        if "download" in data_provider_config_json["module-specification"]:
            return data_provider_config_json["module-specification"]["download"].get(key_config_data, default_param)

    return default_param


def _get_user_input_or_prompt(user_input_data: str, available_input_data: List[str], data_provider_name: str,
                              prompt_message_helper: str, skip_validation: Optional[bool] = False) -> str:
    """
    Get user input or prompt for selection based on data types.

    Args:
    - user_input_data (str): User input data.
    - available_input_data (List[str]): List of available input data options.
    - data_provider_name (str): Name of the data provider.
    - skip_validation (Optional[bool]): Whether to skip validation of user input data. Default is False.

    Returns:
    - str: Selected data type or prompted choice.

    Raises:
    - ValueError: If user input data is not in supported data types.
    """

    if not user_input_data:
        if skip_validation:
            return prompt(prompt_message_helper, "")
        # Prompt user to select a ticker's security type
        options = [Option(id=data_type, label=data_type) for data_type in available_input_data]
        return container.logger.prompt_list(prompt_message_helper, options)

    elif user_input_data.lower() not in [available_data.lower() for available_data in available_input_data]:
        if skip_validation:
            return user_input_data
        # Raise ValueError for unsupported data type
        raise ValueError(
            f"The {data_provider_name} data provider does not support {user_input_data}. "
            f"Please choose a supported data from: {available_input_data}."
        )

    return user_input_data


def _configure_date_option(date_value: str, option_id: str, option_label: str) -> OptionResult:
    """
    Configure the date based on the provided date value, option ID, and option label.

    Args:
    - date_value (str): Existing date value.
    - option_id (str): Identifier for the date option.
    - option_label (str): Label for the date option.

    Returns:
    - str: Configured date.
    """

    date_option = DatasetDateOption(id=option_id, label=option_label,
                                    description=f"Enter the {option_label} "
                                                f"for the historical data request in the format YYYYMMDD.")

    if not date_value:
        if option_id == "end":
            return date_option.configure_interactive_with_default(datetime.today().strftime("%Y%m%d"))
        else:
            return date_option.configure_interactive()

    return date_option.configure_non_interactive(date_value)


class QCDataTypeCustomChoice(CaseInsensitiveChoice):
    def get_metavar(self, param, ctx=None) -> str:
        choices_str = "|".join(QCDataType.get_all_members_except('Open Interest'))

        # Use square braces to indicate an option or optional argument.
        return f"[{choices_str}]"


def _replace_data_type(ctx, param, value):
    if value == QCDataType.Open_Interest:
        return QCDataType.OpenInterest
    return value


@command(cls=LeanCommand, requires_lean_config=True, requires_docker=True, name="download")
@option("--data-provider-historical",
        type=CaseInsensitiveChoice([data_downloader.get_name() for data_downloader in _downloaders]),
        help="The name of the downloader data provider.")
@options_from_json(get_configs_for_options("download"))
@option("--data-type", callback=_replace_data_type,
        type=QCDataTypeCustomChoice(QCDataType.get_all_members()),
        help="Specify the type of historical data")
@option("--resolution", type=CaseInsensitiveChoice(QCResolution.get_all_members()),
        help="Specify the resolution of the historical data")
@option("--security-type", type=CaseInsensitiveChoice(QCSecurityType.get_all_members()),
    help="Specify the security type of the historical data")
@option("--market", type=str,
        help="Specify the market name for tickers (e.g., 'USA', 'NYMEX', 'Binance')"
             " (if not provided or empty the default market for the requested security type will be used)")
@option("--ticker",
        type=str,
        help="Specify comma separated list of tickers to use for historical data request.")
@option("--start",
        type=str,
        help="Specify the start date for the historical data request in the format yyyyMMdd.")
@option("--end",
        type=str,
        help="Specify the end date for the historical data request in the format yyyyMMdd. (defaults to today)")
@option("--image",
        type=str,
        help=f"The LEAN engine image to use (defaults to {DEFAULT_ENGINE_IMAGE})")
@option("--update",
        is_flag=True,
        default=False,
        help="Pull the LEAN engine image before running the Downloader Data Provider")
@option("--no-update",
        is_flag=True,
        default=False,
        help="Use the local LEAN engine image instead of pulling the latest version")
def download(data_provider_historical: Optional[str],
             data_type: Optional[str],
             resolution: Optional[str],
             security_type: Optional[str],
             market: Optional[str],
             ticker: Optional[str],
             start: Optional[str],
             end: Optional[str],
             image: Optional[str],
             update: bool,
             no_update: bool,
             **kwargs) -> None:
    """Download historical data with a third-party provider installed in the local LEAN image."""
    if data_provider_historical is None:
        data_provider_historical = _get_historical_data_provider()

    data_downloader_provider = next(data_downloader for data_downloader in _downloaders
                                    if data_downloader.get_name() == data_provider_historical)

    data_provider_config_json = None
    root = container.cli_config_manager.lean_root.get_value()
    fork = _local_brokerages.get(data_provider_historical)
    if root and fork:
        spec = Path(root).parent / f"Lean.Brokerages.{fork}" / f"{fork.lower()}.json"
        if spec.is_file():
            data_provider_config_json = loads(spec.read_text(encoding="utf-8-sig"))

    if data_provider_config_json is None and data_provider_historical == "Binance":
        # A Docker-only installation may not have the source tree.
        data_provider_config_json = {"module-specification": {"download": {
            "data-types": ["Trade"], "resolutions": ["Minute", "Hour", "Daily"],
            "security-types": ["Crypto", "CryptoFuture"], "markets": ["Binance", "BinanceUS"]}}}
    elif data_provider_config_json is None and data_downloader_provider.specifications_url is not None:
        data_provider_config_json = container.http_client.get(data_downloader_provider.specifications_url).json()

    data_provider_support_security_types = _get_download_specification_from_config(data_provider_config_json,
                                                                                   QCSecurityType.get_all_members(),
                                                                                   "security-types")
    data_provider_support_data_types = _get_download_specification_from_config(data_provider_config_json,
                                                                               QCDataType.get_all_members(),
                                                                               "data-types")
    data_provider_support_resolutions = _get_download_specification_from_config(data_provider_config_json,
                                                                                QCResolution.get_all_members(),
                                                                                "resolutions")
    data_provider_support_markets = _get_download_specification_from_config(data_provider_config_json,
                                                                            [""], "markets")

    security_type = _get_user_input_or_prompt(security_type, data_provider_support_security_types,
                                              data_provider_historical, "Select a Ticker's security type")
    data_type = _get_user_input_or_prompt(data_type, data_provider_support_data_types,
                                          data_provider_historical, "Select a Data type")
    resolution = _get_user_input_or_prompt(resolution, data_provider_support_resolutions,
                                           data_provider_historical, "Select a Resolution")
    market = _get_user_input_or_prompt(market, data_provider_support_markets,
                                       data_provider_historical, "Select a Market", True)

    if not ticker:
        ticker = ','.join(DatasetTextOption(id="id",
                                            label="Enter comma separated list of tickers to use for historical data request.",
                                            description="description",
                                            transform=DatasetTextOptionTransform.Uppercase,
                                            multiple=True).configure_interactive().value)
    else:
        split_tickers = ticker.split(',')
        # don't trust user provider tickers without spaces in between
        ticker = ','.join([a_ticker.strip().upper() for a_ticker in split_tickers])

    start = _configure_date_option(start, "start", "Please enter a Start Date in the format")
    end = _configure_date_option(end, "end", "Please enter a End Date in the format")

    if start.value >= end.value:
        raise ValueError("Historical start date cannot be greater than or equal to historical end date.")

    logger = container.logger
    lean_config = container.lean_config_manager.get_complete_lean_config(None, None, None)

    engine_image, _ = container.manage_docker_image(image, update, no_update)

    data_downloader_provider = config_build_for_name(lean_config, data_downloader_provider.get_name(),
                                                     _downloaders, kwargs, logger, interactive=True)
    container.lean_config_manager.set_properties(data_downloader_provider.get_settings())
    # mounting additional data_downloader config files
    paths_to_mount = data_downloader_provider.get_paths_to_mount()

    downloader_data_provider_path_dll = "/Lean/DownloaderDataProvider/bin/Debug"

    run_options = container.lean_runner.get_basic_docker_config_without_algo(lean_config,
                                                                             debugging_method=None,
                                                                             detach=False,
                                                                             paths_to_mount=paths_to_mount)

    config_path = container.temp_manager.create_temporary_directory() / "config.json"
    with config_path.open("w+", encoding="utf-8") as file:
        dump(lean_config, file)

    run_options["working_dir"] = downloader_data_provider_path_dll

    dll_arguments = ["dotnet", "QuantConnect.DownloaderDataProvider.Launcher.dll",
                     "--data-type", data_type,
                     "--start-date", start.value.strftime("%Y%m%d"),
                     "--end-date", end.value.strftime("%Y%m%d"),
                     "--security-type", security_type,
                     "--resolution", resolution,
                     "--tickers", ticker]
    # If no market is specified, Lean will use a default market value based on the SecurityType
    if market != "":
        dll_arguments.extend(["--market", market])

    # Tickers such as future option contracts ('ESH25 C5000') contain spaces the shell must not split
    from shlex import quote
    run_options["commands"].append(' '.join(quote(argument) for argument in dll_arguments))

    # mount our created above config with work directory
    run_options["mounts"].append(
        Mount(target=f"{downloader_data_provider_path_dll}/config.json",
              source=str(config_path),
              type="bind",
              read_only=True)
    )

    success = container.docker_manager.run_image(engine_image, **run_options)

    if not success:
        raise RuntimeError(
            "Something went wrong while running the downloader data provider, see the logs above for more information")
