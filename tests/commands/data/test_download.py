import sys
from unittest import mock

import pytest

from typing import Any, Dict, List
from lean.container import container
from click.testing import CliRunner
from lean.commands import lean
from tests.test_helpers import create_fake_lean_cli_directory
from tests.conftest import initialize_container


def _get_data_provider_config(is_crypto_configs: bool = False) -> Dict[str, Any]:
    """
    Retrieve the configuration settings for a financial data provider.

    This method encapsulates the configuration settings typically found in a data provider config JSON file,
    as referenced by a file named <provider_name>.json in an example from a GitHub repository.

    Returns:
        Dict[str, Any]: Configuration settings including supported data types, resolutions, and asset classes.
    """

    if is_crypto_configs:
        return {
            "module-specification": {
                "download": {
                    "data-types": ["Trade", "Quote"],
                    "resolutions": ["Minute", "Hour", "Daily"],
                    "security-types": ["Crypto", "CryptoFuture"],
                    "markets": ["Binance", "Kraken"]
                }
            }
        }

    data_provider_config_file_json: Dict[str, Any] = {
        "module-specification": {
            "download": {
                "data-types": ["Trade", "Quote"],
                "resolutions": ["Second", "Minute", "Hour", "Daily"],
                "security-types": ["Equity", "Option", "Index", "IndexOption"],
                "markets": ["NYSE", "USA"]
            }
        }
    }

    return data_provider_config_file_json


def _create_lean_data_download(data_provider_name: str,
                               data_type: str,
                               resolution: str,
                               security_type: str,
                               tickers: List[str],
                               start_date: str,
                               end_date: str,
                               data_provider_config_file_json: Dict[str, Any],
                               market: str = None,
                               extra_run_command: List[str] = None):
    """
    Create a data download command for the Lean algorithmic trading engine.

    This method constructs and invokes a Lean CLI command to download historical data from a specified data provider.
    It utilizes a mock data provider configuration JSON and may include extra run commands if provided.

    Args:
    data_provider_name (str): Name of the data provider.
    data_type (str): Type of data to download (e.g., Trade, Quote).
    resolution (str): Time resolution of the data (e.g., Second, Minute).
    security_type (str): Type of security (e.g., Equity, Equity Options).
    tickers (List[str]): List of tickers to download data for.
    start_date (str): Start date of the data download in YYYY-MM-DD format.
    end_date (str): End date of the data download in YYYY-MM-DD format.
    data_provider_config_file_json (Dict[str, Any]): Mock data provider configuration JSON.
    extra_run_command (List[str], optional): Extra run commands to be included in the Lean CLI command.

    Returns:
    CompletedProcess: Result of the Lean CLI command execution.
    """
    create_fake_lean_cli_directory()
    container = initialize_container()

    with mock.patch.object(container.lean_runner, "get_basic_docker_config_without_algo",
                           return_value={"commands": [], "mounts": []}):
        with mock.patch.object(container.http_client, "get") as get:
            get.return_value.json.return_value = data_provider_config_file_json
            run_parameters = [
                "data", "download",
                "--data-provider-historical", data_provider_name,
                "--data-type", data_type,
                "--resolution", resolution,
                "--security-type", security_type,
                "--ticker", ','.join(tickers),
                "--start", start_date,
                "--end", end_date,
            ]
            if market:
                run_parameters.extend(["--market", market])
            if extra_run_command:
                run_parameters += extra_run_command

            return CliRunner().invoke(lean, run_parameters, input="\n")


@pytest.mark.parametrize("data_provider,market,is_crypto,security_type,ticker,data_provider_parameters",
                         [("Polygon", "NYSE", False, "Equity", ["AAPL"], ["--polygon-api-key", "123"]),
                          ("Binance", "Binance", True, "CryptoFuture", ["BTCUSDT"],
                           ["--binance-exchange-name", "BinanceUS", "--binanceus-api-key", "123",
                            "--binanceus-api-secret", "123"]),
                          ("CoinApi", "Kraken", True, "Crypto", ["BTCUSDC", "ETHUSD"],
                           ["--coinapi-api-key", "123", "--coinapi-product", "Free"]),
                          ("Interactive Brokers", "USA", False, "Index", ["INTL", "NVDA"],
                           ["--ib-user-name", "123", "--ib-account", "Individual", "--ib-password", "123"])])
def test_download_data_non_interactive(data_provider: str, market: str, is_crypto: bool, security_type: str,
                                       ticker: List[str], data_provider_parameters: List[str]):
    if (data_provider == "Interactive Brokers" and sys.platform == "darwin"):
        pytest.skip("MacOS does not support IB tests")

    run_data_download = _create_lean_data_download(
        data_provider, "Trade", "Minute", security_type, ticker, "20240101", "20240202",
        _get_data_provider_config(is_crypto), market, data_provider_parameters)
    assert run_data_download.exit_code == 0


@pytest.mark.parametrize("data_type,resolution",
                         [("Trade", "Hour"), ("trade", "hour"), ("TRADE", "HOUR"), ("TrAdE", "HoUr")])
def test_download_data_non_interactive_insensitive_input_param(data_type: str, resolution: str):
    run_data_download = _create_lean_data_download(
        "Polygon", data_type, resolution, "Equity", ["AAPL"], "20240101", "20240202",
        _get_data_provider_config(False), "NYSE", ["--polygon-api-key", "123"])
    assert run_data_download.exit_code == 0


def test_download_data_non_interactive_passes_tickers_with_spaces_as_one_argument():
    data_provider_config = _get_data_provider_config(False)
    data_provider_config["module-specification"]["download"]["security-types"].append("FutureOption")
    data_provider_config["module-specification"]["download"]["markets"].append("CME")

    run_data_download = _create_lean_data_download(
        "Polygon", "Trade", "Minute", "FutureOption", ["ESH25 C5000", "NQH25 P20000"], "20240101", "20240202",
        data_provider_config, "CME", ["--polygon-api-key", "123"])
    assert run_data_download.exit_code == 0

    command = container.docker_manager.run_image.call_args[1]["commands"][-1]
    assert "--tickers 'ESH25 C5000,NQH25 P20000'" in command
    assert "--security-type FutureOption" in command


@pytest.mark.parametrize("data_provider,wrong_security_type",
                         [("Polygon", "Future"), ("Polygon", "Crypto"), ("Polygon", "Forex")])
def test_download_data_non_interactive_wrong_security_type(data_provider: str, wrong_security_type: str):
    run_data_download = _create_lean_data_download(data_provider, "Trade", "Hour", wrong_security_type, ["AAPL"],
                                                   "20240101", "20240202", _get_data_provider_config(),
                                                   extra_run_command=["--polygon-api-key", "123"])
    assert run_data_download.exit_code == 1

    error_msg = str(run_data_download.exc_info[1])
    assert data_provider in error_msg
    assert wrong_security_type in error_msg


@pytest.mark.parametrize("data_provider,start,end",
                         [("Polygon", "20240101", "20230202"), ("Polygon", "2024-01-01", "2023-02-02")])
def test_download_data_non_interactive_wrong_start_end_date(data_provider: str, start: str, end: str):
    run_data_download = _create_lean_data_download(data_provider, "Trade", "Hour", "Equity", ["AAPL"], start,
                                                   end, _get_data_provider_config(), "USA",
                                                   extra_run_command=["--polygon-api-key", "123"])
    assert run_data_download.exit_code == 1

    error_msg = str(run_data_download.exc_info[1])
    assert f"Historical start date cannot be greater than or equal to historical end date." in error_msg


@pytest.mark.parametrize("wrong_data_type", ["OpenInterest"])
def test_download_data_non_interactive_wrong_data_type(wrong_data_type: str):
    run_data_download = _create_lean_data_download("Polygon", wrong_data_type, "Hour", "Equity", ["AAPL"], "20240101",
                                                   "20240202", _get_data_provider_config(),
                                                   extra_run_command=["--polygon-api-key", "123"])
    assert run_data_download.exit_code == 1

    error_msg = str(run_data_download.exc_info[1])
    assert wrong_data_type in error_msg
