"""Run the installed validator with collision-free nonsecret numeric fixtures."""

import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from conformance._vendor.aiosendspin import clock
from conformance.validator import cli

TIMESTAMP_US = 12345


def timestamps():
    return iter(range(TIMESTAMP_US, 100_000))


def run_directory(parent: Path, _client_name: str | None, _now: object) -> Path:
    directory = parent / "sendspin-validate-self-test"
    directory.mkdir(parents=True)
    return directory


if __name__ == "__main__":
    entrypoint = sys.argv.pop(1)
    with (
        mock.patch.object(clock, "_raw_now_us", side_effect=timestamps()),
        mock.patch.object(cli, "secrets", SimpleNamespace(randbelow=lambda _bound: 0)),
        mock.patch.object(cli, "run_directory", side_effect=run_directory),
    ):
        runpy.run_path(entrypoint, run_name="__main__")
