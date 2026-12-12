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

import asyncio
import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from textual.widgets import TabbedContent

from lean.ui import app as ui_app
from lean.ui.actions import ACTIONS, CommandProcess, format_command
from lean.ui.app import LeanApp, ProjectTable
from lean.ui.backtest_screen import BacktestPicker, BacktestScreen
from lean.ui.projects import UIProject, discover_local_projects, filter_projects
from tests.test_helpers import create_fake_lean_cli_directory
from tests.ui.test_results import create_local_backtest, create_result


def _discover() -> list:
    return discover_local_projects(Path.cwd(), [Path.cwd() / "data"])


def _action(key: str):
    return next(a for a in ACTIONS if a.key == key)


def test_discover_local_projects_finds_projects_and_libraries() -> None:
    create_fake_lean_cli_directory()

    names = [p.name for p in _discover()]

    assert names == ["CSharp Project", "Library/CSharp Library", "Library/Python Library", "Python Project"]


def test_discover_local_projects_skips_project_output_and_data_directories() -> None:
    create_fake_lean_cli_directory()
    for path in [Path.cwd() / "Python Project" / "backtests" / "2026-01-01_00-00-00" / "config.json",
                 Path.cwd() / "data" / "some-dataset" / "config.json",
                 Path.cwd() / ".hidden" / "config.json"]:
        path.parent.mkdir(parents=True)
        path.write_text("{}")

    names = [p.name for p in _discover()]

    assert names == ["CSharp Project", "Library/CSharp Library", "Library/Python Library", "Python Project"]


def test_discover_local_projects_reads_project_config() -> None:
    create_fake_lean_cli_directory()
    config_path = Path.cwd() / "Python Project" / "config.json"
    config_path.write_text(json.dumps({"algorithm-language": "Python", "cloud-id": 7, "description": "Momentum"}))

    project = next(p for p in _discover() if p.name == "Python Project")

    assert project.language == "Py"
    assert project.description == "Momentum"
    assert project.path == Path.cwd() / "Python Project"


def test_filter_projects_matches_every_word_ignoring_case() -> None:
    projects = [UIProject("Momentum Strategy", Path("Momentum Strategy")), UIProject("Mean Reversion", Path("Mean Reversion")), UIProject("Library/Momentum Utils", Path("Library/Momentum Utils"))]

    assert [p.name for p in filter_projects(projects, "momentum strat")] == ["Momentum Strategy"]
    assert [p.name for p in filter_projects(projects, "MOMENTUM")] == ["Momentum Strategy", "Library/Momentum Utils"]
    assert len(filter_projects(projects, "")) == 3


def test_only_local_actions_are_available() -> None:
    project = UIProject("My Project", Path("My Project"))
    assert [action.key for action in ACTIONS] == ["b", "v"]
    assert format_command(_action("b").build_args(project)) == "lean backtest 'My Project'"
    assert _action("v").unavailable_reason(project) == "no backtests yet"
    create_local_backtest(project.path, "2026-10-08_16-00-57", create_result())
    assert _action("v").unavailable_reason(project) is None


def test_command_process_runs_the_cli_as_a_child_process(monkeypatch) -> None:
    import lean
    from lean import __version__
    from lean.ui.actions import CommandProcess

    # The child imports lean from the installed packages, which may hold another version than the one under test
    source = str(Path(lean.__file__).parent.parent)
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(filter(None, [source, os.environ.get("PYTHONPATH")])))

    lines = []
    exit_code = CommandProcess(["--version"], Path(__file__).parent).run(lines.append)

    assert exit_code == 0
    assert lines == [f"lean {__version__}"]


def test_command_process_honors_a_stop_asked_before_it_started() -> None:
    process = CommandProcess(["--version"], Path.cwd())
    process.stop()

    with mock.patch("subprocess.Popen") as popen:
        popen.return_value.stdout = iter(["lean 0.0.0\n"])
        popen.return_value.poll.return_value = None
        popen.return_value.wait.return_value = 1
        exit_code = process.run(lambda line: None)

    popen.return_value.send_signal.assert_called_once()
    assert exit_code == 1


def test_command_process_interrupts_twice_then_kills() -> None:
    process = CommandProcess(["--version"], Path.cwd())

    with mock.patch("subprocess.Popen") as popen:
        popen.return_value.stdout = iter([])
        popen.return_value.poll.return_value = None
        popen.return_value.wait.return_value = 0
        process.run(lambda line: None)
        for _ in range(3):
            process.stop()

    assert popen.return_value.send_signal.call_count == 2
    popen.return_value.kill.assert_called_once()


def test_command_process_wait_kills_a_command_that_does_not_stop() -> None:
    from subprocess import TimeoutExpired
    process = CommandProcess(["--version"], Path.cwd())

    with mock.patch("subprocess.Popen") as popen:
        popen.return_value.stdout = iter([])
        popen.return_value.wait.side_effect = [0, TimeoutExpired("lean", 1)]
        process.run(lambda line: None)
        process.wait(1)

    popen.return_value.kill.assert_called_once()


def _run_app(test) -> None:
    """Runs a test coroutine against the app with the fake Lean CLI directory."""
    create_fake_lean_cli_directory()

    async def run() -> None:
        app = LeanApp(Path.cwd(), Path.cwd() / "data")
        async with app.run_test(size=(140, 40)) as pilot:
            await _settle(app, pilot)
            await test(app, pilot)

    asyncio.run(run())


async def _settle(app: LeanApp, pilot) -> None:
    for _ in range(3):
        await app.workers.wait_for_complete()
        await pilot.pause()


async def _settle_results(app: LeanApp, pilot) -> None:
    """Waits for the results screen to load, while the command it runs is still going."""
    for _ in range(3):
        # An empty list makes wait_for_complete wait for every worker, including the command's
        result_workers = [w for w in app.workers if w.group == "result"]
        if result_workers:
            await app.workers.wait_for_complete(result_workers)
        await pilot.pause()


def test_app_lists_local_projects_and_filters_them() -> None:
    async def test(app: LeanApp, pilot) -> None:
        table = app.query_one(ProjectTable)
        assert table.row_count == 4

        await pilot.press("slash", *"python")
        assert table.row_count == 2
        assert [p.name for p in app._visible] == ["Library/Python Library", "Python Project"]

        await pilot.press("escape")
        assert table.row_count == 4
        assert table.has_focus

    _run_app(test)


def test_app_shows_it_is_loading_until_the_projects_arrive() -> None:
    create_fake_lean_cli_directory()
    release = threading.Event()

    def slow_discover(root, skip_dirs):
        release.wait(5)
        return discover_local_projects(root, skip_dirs)

    async def run() -> None:
        with mock.patch.object(ui_app, "discover_local_projects", side_effect=slow_discover):
            app = LeanApp(Path.cwd(), Path.cwd() / "data")
            async with app.run_test(size=(140, 40)) as pilot:
                await pilot.pause()
                table = app.query_one(ProjectTable)
                assert table.loading
                assert table.border_subtitle == "loading projects..."

                release.set()
                await _settle(app, pilot)
                assert not table.loading
                assert table.has_focus
                assert table.row_count == 4

                await pilot.press("r")
                assert not table.loading

    asyncio.run(run())


def test_app_moves_through_projects_with_the_keyboard() -> None:
    async def test(app: LeanApp, pilot) -> None:
        assert app.selected_project.name == "CSharp Project"

        await pilot.press("j", "j", "j")
        assert app.selected_project.name == "Python Project"

        await pilot.press("k")
        assert app.selected_project.name == "Library/Python Library"

    _run_app(test)


def test_app_does_not_run_unavailable_actions() -> None:
    async def test(app: LeanApp, pilot) -> None:
        with mock.patch.object(ui_app, "CommandProcess") as command_process:
            await pilot.press("v")
            assert not isinstance(app.screen, BacktestScreen)
            command_process.assert_not_called()

    _run_app(test)


def test_quitting_waits_for_the_running_command_to_stop() -> None:
    async def test(app: LeanApp, pilot) -> None:
        finish = threading.Event()

        def fake_run(on_line):
            finish.wait(5)
            return 0

        with mock.patch.object(ui_app, "CommandProcess") as command_process:
            command_process.return_value.run.side_effect = fake_run
            command_process.return_value.stop_requested = False
            command_process.return_value.wait.side_effect = lambda timeout: finish.set()
            await pilot.press("b", "q")
            await _settle(app, pilot)

        command_process.return_value.stop.assert_called_once_with()
        command_process.return_value.wait.assert_called_once_with(ui_app.QUIT_TIMEOUT_SECONDS)
        assert not app.is_running

    _run_app(test)


def test_quitting_does_not_force_a_command_that_is_already_stopping() -> None:
    async def test(app: LeanApp, pilot) -> None:
        finish = threading.Event()

        def fake_run(on_line):
            finish.wait(5)
            return 0

        with mock.patch.object(ui_app, "CommandProcess") as command_process:
            command_process.return_value.run.side_effect = fake_run
            command_process.return_value.stop_requested = True
            command_process.return_value.wait.side_effect = lambda timeout: finish.set()
            await pilot.press("b", "q")
            await _settle(app, pilot)

        command_process.return_value.stop.assert_not_called()
        command_process.return_value.wait.assert_called_once_with(ui_app.QUIT_TIMEOUT_SECONDS)

    _run_app(test)


def test_app_runs_one_command_at_a_time() -> None:
    async def test(app: LeanApp, pilot) -> None:
        finish = threading.Event()

        def fake_run(on_line):
            finish.wait(5)
            return 0

        with mock.patch.object(ui_app, "CommandProcess") as command_process:
            command_process.return_value.run.side_effect = fake_run
            await pilot.press("b", "escape", "b")
            assert app._process is not None
            finish.set()
            await _settle(app, pilot)

        command_process.assert_called_once()
        assert app._process is None

    _run_app(test)


def test_backtesting_locally_opens_the_results_while_the_backtest_runs() -> None:
    async def test(app: LeanApp, pilot) -> None:
        screen_loaded = threading.Event()

        def fake_run(on_line):
            output_dir = Path(command_process.call_args.args[0][3])
            on_line("Starting LEAN")
            # LEAN writes the result file after the results screen has opened without one
            screen_loaded.wait(5)
            create_local_backtest(output_dir.parent.parent, output_dir.name, create_result())
            return 0

        with mock.patch.object(ui_app, "CommandProcess") as command_process:
            command_process.return_value.run.side_effect = fake_run
            await pilot.press("b")
            assert isinstance(app.screen, BacktestScreen)
            await _settle_results(app, pilot)
            screen_loaded.set()
            await _settle(app, pilot)

        args = command_process.call_args.args[0]
        assert args[:3] == ["backtest", "CSharp Project", "--output"]
        assert Path(args[3]).parent == Path.cwd() / "CSharp Project" / "backtests"

        screen = app.screen
        assert screen.query_one("#summary").border_title.endswith("(local): Completed")
        assert len(screen.query_one("#equity").points) == 5
        assert screen.query_one(TabbedContent).active == "logs"
        assert "Starting LEAN" in [line.text for line in screen.query_one("#log").lines]

    _run_app(test)


def test_results_screen_keys_do_not_reach_the_projects_screen() -> None:
    async def test(app: LeanApp, pilot) -> None:
        project_dir = Path.cwd() / "CSharp Project"
        create_local_backtest(project_dir, "2026-10-08_16-00-57", create_result())

        await pilot.press("v")
        await _settle(app, pilot)
        screen = app.screen
        assert isinstance(screen, BacktestScreen)

        with mock.patch.object(app, "_show_project") as show_project:
            await pilot.press("2")
            await _settle(app, pilot)
            await pilot.press("down", "enter")
            await _settle(app, pilot)

        show_project.assert_not_called()
        assert app.screen is screen

    _run_app(test)


def test_viewing_results_shows_the_newest_backtest() -> None:
    async def test(app: LeanApp, pilot) -> None:
        project_dir = Path.cwd() / "CSharp Project"
        create_local_backtest(project_dir, "2026-10-08_16-00-57", create_result())
        create_local_backtest(project_dir, "2026-10-09_09-30-00", create_result())

        await pilot.press("v")
        await _settle(app, pilot)

        screen = app.screen
        assert isinstance(screen, BacktestScreen)
        assert screen.query_one("#summary").border_title == "2026-10-09_09-30-00 (local): Completed"

        await pilot.press("2")
        await _settle(app, pilot)
        assert screen.query_one("#orders-table").row_count == 2

        await pilot.press("right_square_bracket")
        await _settle(app, pilot)
        assert screen.query_one("#summary").border_title == "2026-10-08_16-00-57 (local): Completed"

        await pilot.press("escape")
        assert not isinstance(app.screen, BacktestScreen)

    _run_app(test)


def test_backtest_picker_filters_and_opens_a_backtest() -> None:
    async def test(app: LeanApp, pilot) -> None:
        project_dir = Path.cwd() / "CSharp Project"
        create_local_backtest(project_dir, "2026-10-08_16-00-57", create_result())
        create_local_backtest(project_dir, "2026-10-09_09-30-00", create_result())

        await pilot.press("v")
        await _settle(app, pilot)
        await pilot.press("o")
        assert isinstance(app.screen, BacktestPicker)

        await pilot.press(*"10-08", "enter")
        await _settle(app, pilot)

        assert isinstance(app.screen, BacktestScreen)
        assert app.screen.query_one("#summary").border_title == "2026-10-08_16-00-57 (local): Completed"

    _run_app(test)


def test_results_of_a_running_backtest_refresh_until_it_finishes() -> None:
    async def test(app: LeanApp, pilot) -> None:
        running = create_result(status="Running", equity_points=5)
        equity = running["charts"]["Strategy Equity"]["series"]["Equity"]
        equity["values"] = equity["values"][:3]
        output_dir = create_local_backtest(Path.cwd() / "CSharp Project", "2026-10-08_16-00-57", running)

        await pilot.press("v")
        await _settle(app, pilot)
        screen = app.screen
        assert screen.query_one("#summary").border_title.startswith("2026-10-08_16-00-57 (local): Running ")
        assert screen._poll_timer is not None

        # The chart spans the whole backtest, so the partial equity only fills part of it
        chart = screen.query_one("#equity")
        period = (datetime(2013, 10, 7, tzinfo=timezone.utc).timestamp(),
                  datetime(2013, 10, 11, 23, 59, 59, tzinfo=timezone.utc).timestamp())
        assert chart.x_range == period
        assert chart.points[-1][0] < (period[0] + period[1]) / 2 + 3600

        (output_dir / "1121419604.json").write_text(json.dumps(create_result()))
        screen._poll()
        await _settle(app, pilot)

        assert screen.query_one("#summary").border_title == "2026-10-08_16-00-57 (local): Completed"
        assert screen._poll_timer is None

    _run_app(test)


def test_project_keys_do_not_run_actions_on_other_screens() -> None:
    async def test(app: LeanApp, pilot) -> None:
        create_local_backtest(Path.cwd() / "CSharp Project", "2026-10-08_16-00-57", create_result())
        await pilot.press("v")
        await _settle(app, pilot)

        with mock.patch.object(ui_app, "CommandProcess") as command_process:
            await pilot.press("b")
            assert isinstance(app.screen, BacktestScreen)
            command_process.assert_not_called()

    _run_app(test)


def test_projects_can_update_while_another_screen_is_shown() -> None:
    async def test(app: LeanApp, pilot) -> None:
        create_local_backtest(Path.cwd() / "CSharp Project", "2026-10-08_16-00-57", create_result())
        await pilot.press("v")
        assert isinstance(app.screen, BacktestScreen)
        app._set_projects(app._projects[:1])
        await pilot.pause()

        assert app.screen_stack[0].query_one(ProjectTable).row_count == 1

    _run_app(test)
