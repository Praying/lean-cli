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

from json import loads
from pathlib import Path

from click import argument, Path as ClickPath

from lean.click import LeanCommand
from lean.commands import lean
from lean.constants import PROJECT_CONFIG_FILE_NAME
from lean.container import container


@lean.command(cls=LeanCommand, name="project-delete", aliases=["delete-project"])
@argument("project", type=ClickPath(exists=True, file_okay=False, path_type=Path))
def delete_project(project: Path) -> None:
    """Delete a local project by directory path."""
    config_path = project / PROJECT_CONFIG_FILE_NAME
    if project.is_symlink() or not config_path.is_file():
        raise RuntimeError(f"Not a local LEAN project directory: {project}")
    config = loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(config, dict) or "algorithm-language" not in config:
        raise RuntimeError(f"Not a LEAN project: {project}")
    container.project_manager.delete_project(project)
    container.logger.info(f"Successfully deleted project '{project}'")
