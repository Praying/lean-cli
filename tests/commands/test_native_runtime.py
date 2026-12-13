import json
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from lean.commands import lean
from lean.container import container
from lean.constants import DEFAULT_ENGINE_IMAGE
from tests.test_helpers import create_fake_lean_cli_directory


def checkout():
    root = Path.cwd().parent / "Lean"
    for file in ("Launcher/config.json", "Launcher/bin/Release/QuantConnect.Lean.Launcher.dll",
                 "Local/.venv/bin/python", "Local/build.sh", "Data/sample"):
        path = root / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    (root / "Launcher/config.json").write_text('{"data-folder": "../../../Data/"}')
    container.cli_config_manager.lean_root.set_value(str(root))
    return root


def test_init_uses_local_data():
    checkout()
    result = CliRunner().invoke(lean, ["init", "--language", "python"])
    assert result.exit_code == 0, result.output
    assert Path("data/sample").is_file()
    assert json.loads(Path("lean.json").read_text())["data-folder"] == "data"


def test_local_build_uses_configured_checkout():
    root = checkout()
    with patch("subprocess.run") as run:
        result = CliRunner().invoke(lean, ["build"])
        assert result.exit_code == 0, result.output
        assert run.call_args.args[0] == [str(root / "Local/build.sh"), "--images"]
    container.docker_manager.pull_image.assert_not_called()


@pytest.mark.parametrize("args", [[], ["--update"]])
def test_never_pull_missing_local_image(args):
    create_fake_lean_cli_directory()
    container.docker_manager.image_installed.return_value = False
    result = CliRunner().invoke(lean, ["backtest", "Python Project", "--image", DEFAULT_ENGINE_IMAGE, *args])
    assert result.exit_code != 0
    container.docker_manager.pull_image.assert_not_called()
    container.lean_runner.run_lean.assert_not_called()


def test_native_backtest_isolates_settings_and_ignores_legacy_credentials():
    create_fake_lean_cli_directory()
    root = checkout()
    captured = {}

    def launch(args, **kwargs):
        captured["path"] = Path(args[-1])
        captured["config"] = json.loads(captured["path"].read_text())
        assert args[:3] == ["dotnet", str(root / "Launcher/bin/Release/QuantConnect.Lean.Launcher.dll"), "--config"]

    with patch("subprocess.run", side_effect=launch), patch("shutil.which", return_value="/bin/dotnet"):
        result = CliRunner().invoke(lean, ["backtest", "Python Project", "--extra-config", "api-access-token", "old"])
    assert result.exit_code == 0, result.output
    assert not captured["path"].exists()
    assert "api-access-token" not in captured["config"]
    assert captured["config"]["algorithm-location"] == str(Path("Python Project/main.py").resolve())
    assert captured["config"]["data-folder"] == str(Path("data").resolve())
    container.docker_manager.image_installed.assert_not_called()
    container.lean_runner.run_lean.assert_not_called()


def test_local_image_compiles_csharp_on_host_without_sdk_mounts():
    from lean.constants import LEAN_ROOT_PATH
    from lean.components.native_runner import NativeRunner
    from unittest.mock import MagicMock

    create_fake_lean_cli_directory()
    container.initialize(docker_manager=MagicMock())
    checkout()
    project = Path.cwd() / "CSharp Project"
    with patch.object(NativeRunner, "compile_csharp", return_value=project / "bin/Debug/Algo.dll") as compile_cs:
        result = CliRunner().invoke(lean, ["backtest", project.name, "--image", DEFAULT_ENGINE_IMAGE])
    assert result.exit_code == 0, result.output
    compile_cs.assert_called_once_with(project, False)
    options = container.docker_manager.run_image.call_args.kwargs
    mount = next(m for m in options["mounts"] if m["Target"] == f"{LEAN_ROOT_PATH}/config.json")
    assert json.loads(Path(mount["Source"]).read_text())["algorithm-location"] == "/LeanCLI/bin/Debug/Algo.dll"
    assert all("dotnet build" not in cmd for cmd in options["commands"])


@pytest.mark.parametrize('name,fork', [('Bybit', 'ByBit'), ('Coinbase Advanced Trade', 'Coinbase'),
                                      ('dYdX', 'dYdX'), ('Kraken', 'Kraken'), ('Oanda', 'OANDA'),
                                      ('Binance', 'Binance')])
def test_download_validates_against_local_brokerage_spec(name, fork):
    create_fake_lean_cli_directory()
    root = checkout()
    spec = root.parent / f'Lean.Brokerages.{fork}' / f'{fork.lower()}.json'
    spec.parent.mkdir(exist_ok=True)
    spec.write_text(json.dumps({'module-specification': {'download': {'security-types': ['LocalOnly']}}}),
                    encoding='utf-8-sig')
    with patch.object(container.http_client, 'get') as get:
        result = CliRunner().invoke(lean, ['data', 'download', '--data-provider-historical', name,
                                           '--security-type', 'Equity'])
    get.assert_not_called()
    assert 'LocalOnly' in str(result.exception), result.output
