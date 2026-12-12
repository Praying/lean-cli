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

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from lean.constants import PROJECT_CONFIG_FILE_NAME
from lean.models.api import QCLanguage


@dataclass
class UIProject:
    """A local project as shown in the UI."""

    name: str
    path: Path
    language: str = ""
    description: str = ""
    modified: Optional[datetime] = None

    @property
    def is_library(self) -> bool:
        return self.name.split("/")[0] == "Library"


def discover_local_projects(root: Path, skip_dirs: Optional[List[Path]] = None) -> List[UIProject]:
    """Finds all projects under the CLI root directory.

    A project is a directory containing a project config file. Project directories are not searched further,
    so backtest and live output folders inside a project are never mistaken for projects.

    :param root: the CLI root directory, the one containing the Lean config file
    :param skip_dirs: directories not to search, like the data directory
    :return: the local projects, sorted by name
    """
    from lean.container import container

    skip = {str(p.resolve()) for p in (skip_dirs or [])}
    projects = []

    from os import walk
    for current, dirs, files in walk(root):
        current_path = Path(current)
        if PROJECT_CONFIG_FILE_NAME in files and current_path != root:
            config = container.project_config_manager.get_project_config(current_path)
            # The project config names the language like the QCLanguage members, "Python" or "CSharp"
            language = config.get("algorithm-language", "")
            projects.append(UIProject(
                name=current_path.relative_to(root).as_posix(),
                path=current_path,
                language=QCLanguage[language].value if language in QCLanguage.__members__ else "",
                description=config.get("description", ""),
                modified=datetime.fromtimestamp(current_path.stat().st_mtime)
            ))
            dirs.clear()
            continue

        dirs[:] = sorted(d for d in dirs
                         if not d.startswith(".") and str((current_path / d).resolve()) not in skip)

    return sorted(projects, key=lambda p: p.name.casefold())


def filter_projects(projects: List[UIProject], query: str) -> List[UIProject]:
    """Returns the projects whose name contains every word of the query, ignoring case."""
    words = query.casefold().split()
    return [p for p in projects if all(w in p.name.casefold() for w in words)]
