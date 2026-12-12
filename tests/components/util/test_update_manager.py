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

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Tuple
from unittest import mock

import pytest
from docker.errors import APIError

from lean.components.config.storage import Storage
from lean.components.util.update_manager import UpdateManager
from lean.models.docker import DockerImage

DOCKER_IMAGE = DockerImage(name="quantconnect/lean", tag="latest")


def create_objects() -> Tuple[mock.Mock, Storage, mock.Mock, UpdateManager]:
    logger = mock.Mock()
    storage = Storage(str(Path("~/.lean/cache").expanduser()))
    docker_manager = mock.Mock()

    update_manager = UpdateManager(logger, storage, docker_manager)

    return logger, storage, docker_manager, update_manager


def test_pull_docker_image_if_necessary_pulls_when_docker_hub_has_newer_version() -> None:
    logger, storage, docker_manager, update_manager = create_objects()

    docker_manager.image_installed.return_value = True
    docker_manager.get_local_digest.return_value = "abc"
    docker_manager.get_remote_digest.return_value = "def"

    update_manager.pull_docker_image_if_necessary(DOCKER_IMAGE, False)

    docker_manager.pull_image.assert_called_once_with(DOCKER_IMAGE)


def test_pull_docker_image_if_necessary_pulls_when_image_is_not_installed() -> None:
    logger, storage, docker_manager, update_manager = create_objects()

    docker_manager.image_installed.return_value = False
    docker_manager.get_local_digest.return_value = "abc"

    update_manager.pull_docker_image_if_necessary(DOCKER_IMAGE, False)

    docker_manager.pull_image.assert_called_once_with(DOCKER_IMAGE)


@pytest.mark.parametrize("hours,update_warning_expected", [(24 * 6, False), (24 * 7, True)])
def test_pull_docker_image_if_necessary_only_pulls_once_every_week(hours: int, update_warning_expected: bool) -> None:
    logger, storage, docker_manager, update_manager = create_objects()

    storage.set(f"last-update-check-{DOCKER_IMAGE}",
                (datetime.now(tz=timezone.utc) - timedelta(hours=hours)).timestamp())

    docker_manager.image_installed.return_value = True
    docker_manager.get_local_digest.return_value = "abc"
    docker_manager.get_remote_digest.return_value = "def"

    update_manager.pull_docker_image_if_necessary(DOCKER_IMAGE, False)

    if update_warning_expected:
        docker_manager.pull_image.assert_called_once_with(DOCKER_IMAGE)
    else:
        docker_manager.pull_image.assert_not_called()


def test_pull_docker_image_if_necessary_forces_pull_when_force_true() -> None:
    logger, storage, docker_manager, update_manager = create_objects()

    storage.set(f"last-update-check-{DOCKER_IMAGE}", datetime.now(tz=timezone.utc).timestamp())

    docker_manager.image_installed.return_value = True
    docker_manager.get_local_digest.return_value = "abc"
    docker_manager.get_remote_digest.return_value = "def"

    update_manager.pull_docker_image_if_necessary(DOCKER_IMAGE, True)

    docker_manager.pull_image.assert_called_once_with(DOCKER_IMAGE)


def test_pull_docker_image_if_necessary_does_nothing_when_api_responds_with_error() -> None:
    logger, storage, docker_manager, update_manager = create_objects()

    def get_remote_digest(image: DockerImage) -> str:
        raise APIError("oops")

    docker_manager.image_installed.return_value = True
    docker_manager.get_local_digest.return_value = "abc"
    docker_manager.get_remote_digest.side_effect = get_remote_digest

    update_manager.pull_docker_image_if_necessary(DOCKER_IMAGE, False)

    docker_manager.pull_image.assert_not_called()
