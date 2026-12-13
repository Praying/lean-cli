"""Run a built Lean checkout without Docker or shared, mutable launcher configs."""
import json
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Optional


class NativeRunner:
    @classmethod
    def resolve(cls, container, image, detach=False, update=False, extra_docker_config=None):
        root = container.cli_config_manager.lean_root.get_value()
        if image or not root:
            return None
        if detach or update or extra_docker_config:
            raise ValueError("--detach, --update and --extra-docker-config require an explicit --image")
        return cls(container, Path(root))

    def __init__(self, container, root: Path):
        self.container = container
        self.root = root
        self.bin = root / "Launcher/bin/Release"
        self.launcher = self.bin / "QuantConnect.Lean.Launcher.dll"
        self.venv = root / "Local/.venv"
        self.python = self.venv / "bin/python"
        if not self.launcher.is_file() or not self.python.is_file():
            raise RuntimeError(f"Build the native runtime first: {root}/Local/build.sh")

    def _env(self, binaries: Path) -> dict:
        env = os.environ.copy()
        dotnet = shutil.which("dotnet")
        if not dotnet:
            raise RuntimeError("dotnet 10 is required on PATH")
        env.update(DOTNET_ROOT=str(Path(dotnet).resolve().parent),
                   PYTHONNET_PYDLL=str(self.python.resolve().parents[1] / "lib/libpython3.12.so"),
                   PYTHONPATH=os.pathsep.join([str(binaries), str(self.venv / "lib/python3.12/site-packages")]),
                   PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1", MPLBACKEND="Agg",
                   PATH=str(self.venv / "bin") + os.pathsep + env["PATH"])
        return env

    @staticmethod
    def _write_config(directory: Path, config: dict) -> Path:
        # Only write private engine config (possibly including broker secrets) in a temporary 0700 directory.
        path = directory / "config.json"
        path.write_text(json.dumps(config), encoding="utf-8")
        return path

    def compile_csharp(self, project: Path, release: bool) -> Path:
        csproj = self.container.project_manager.get_csproj_file_path(project)
        if not csproj:
            raise ValueError(f"No .csproj in {project}")
        mode = "Release" if release else "Debug"
        output = project / "bin" / mode
        subprocess.run(["dotnet", "build", str(csproj), "-c", mode, "-o", str(output),
                        f"-p:CustomAfterMicrosoftCommonTargets={self.root / 'Local/Algorithm.targets'}"],
                       cwd=project, check=True)
        dll = output / (csproj.stem + ".dll")
        if not dll.is_file():
            raise RuntimeError(f"Missing compiled algorithm {dll}")
        return dll

    def _prepare(self, config: dict, algorithm: Path, output: Path, release: bool, research=False):
        manager = self.container.lean_config_manager
        workspace = manager.get_cli_root_directory()
        manager.configure_local_execution(config)
        storage = workspace / "storage"
        storage.mkdir(exist_ok=True)
        output.mkdir(parents=True, exist_ok=True)
        config.update({"composer-dll-directory": str(self.bin), "data-folder": str(manager.get_data_directory()),
                       "results-destination-folder": str(output), "object-store-root": str(storage),
                       "python-additional-paths": [str(workspace / p.lstrip("/")) if p.startswith("/Library") else p
                                                   for p in config.get("python-additional-paths", [])]})
        if not research:
            self.container.project_manager.copy_code(algorithm.parent, output / "code")
            if algorithm.suffix == ".cs":
                algorithm = self.compile_csharp(algorithm.parent, release)
        config["algorithm-location"] = str(algorithm)

    def run(self, config: dict, algorithm: Path, output: Path, release: bool, debugging_method=None):
        if debugging_method:
            raise ValueError("CLI debugger integrations require --image")
        self._prepare(config, algorithm, output, release)
        metadata = self.container.output_config_manager.get_output_config(output)
        if "backtest-name" in config:
            metadata.set("backtest-name", config["backtest-name"])
        environment = config["environments"][config["environment"]]
        with TemporaryDirectory() as work:
            path = self._write_config(Path(work), config)
            cwd = Path(work)
            if environment.get("live-mode"):
                metadata.set("brokerage", environment["live-mode-brokerage"].split(".")[-1])
                cwd = output / ".native"
                cwd.mkdir(mode=0o700)
                (cwd / "running").touch()
            try:
                subprocess.run(["dotnet", str(self.launcher), "--config", str(path)], cwd=cwd,
                               env=self._env(self.bin), check=True)
            finally:
                (cwd / "running").unlink(missing_ok=True)
        self.container.logger.info(f"LEAN results: {output}")

    def optimize(self, config: dict, algorithm: Path, output: Path, release: bool, settings: dict, estimate: bool):
        self._prepare(config, algorithm, output, release)
        with TemporaryDirectory() as work, TemporaryDirectory() as child:
            self._write_config(Path(child), config)
            self._write_config(Path(work), {**settings, "lean-binaries-location": str(self.launcher),
                                            "lean-working-directory": child, "composer-dll-directory": str(self.bin)})
            command = ["dotnet", str(self.bin / "QuantConnect.Optimizer.Launcher.dll")]
            subprocess.run(command + (["--estimate"] if estimate else []), cwd=work, env=self._env(self.bin), check=True)

    def report(self, config: dict, backtest: Path, live: Optional[Path], destination: Path,
               css: Optional[Path], html: Optional[Path], pdf: Path):
        binaries = self.root / "Report/bin/Release"
        destination.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory() as work:
            report = Path(work) / "report.html"
            (Path(work) / "css").symlink_to(binaries / "css", target_is_directory=True)
            (Path(work) / "template.html").symlink_to(binaries / "template.html")
            config.update({"composer-dll-directory": str(binaries), "close-automatically": True,
                           "data-folder": str(self.container.lean_config_manager.get_data_directory()),
                           "backtest-data-source-file": str(backtest), "live-data-source-file": str(live or ""),
                           "report-destination": str(report), "report-css-override-file": str(css or ""),
                           "report-html-custom-file": str(html or "")})
            self._write_config(Path(work), config)
            subprocess.run(["dotnet", str(binaries / "QuantConnect.Report.dll")], cwd=work,
                           env=self._env(binaries), check=True)
            if config["report-format"] == "pdf":
                shutil.copyfile(report.with_suffix(".pdf"), pdf)
            shutil.copyfile(report, destination)

    def research(self, config: dict, algorithm: Path, port: int, no_open: bool):
        with TemporaryDirectory() as temp:
            work = Path(temp)
            self._prepare(config, algorithm, work, False, research=True)
            startup = work / "profile_default/startup"
            startup.mkdir(parents=True)
            (startup / "start.py").symlink_to(self.bin / "start.py")
            env = self._env(self.bin)
            env.update(IPYTHONDIR=temp, LEAN_RESEARCH_CONFIG=str(self._write_config(work, config)))
            command = [str(self.python), "-m", "jupyterlab", "--ip=127.0.0.1", f"--port={port}",
                       "--ServerApp.port_retries=0"]
            subprocess.run(command + (["--no-browser"] if no_open else []), cwd=algorithm.parent, env=env, check=True)
