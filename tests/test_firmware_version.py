"""Test that the firmware config version matches the release version."""

import re
import tomllib
from pathlib import Path

REPO: Path = Path(__file__).parent.parent


def test_firmware_version_matches_release() -> None:
    """The newest firmware config must carry the pyproject.toml version."""
    pyproject = tomllib.loads((REPO / "pyproject.toml").read_text())
    release: str = pyproject["tool"]["poetry"]["version"]
    newest: Path = max(
        (REPO / "esphome-configs").glob("*/no-current-input.yaml"),
        key=lambda p: [int(x) for x in p.parent.name.split(".")],
    )
    match = re.search(
        r'^  project:\n    name: .*\n    version: "(.+)"$',
        newest.read_text(),
        re.MULTILINE,
    )
    assert match is not None
    assert match.group(1) == release
