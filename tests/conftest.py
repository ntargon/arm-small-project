from __future__ import annotations

import os
from pathlib import Path
from typing import Generator

import pytest
from dotenv import load_dotenv

from tests.qemu.cmd_client import CmdClient
from tests.qemu.runner import QemuRunner
from tests.qemu.snapshot_client import SnapshotClient
from tests.qemu.uart import UartReader


@pytest.fixture(scope="session", autouse=True)
def load_env() -> None:
    project_root = Path(__file__).parent.parent
    env_file = project_root / ".env"
    if env_file.exists():
        load_dotenv(env_file)


@pytest.fixture
def project_root() -> Path:
    return Path(__file__).parent.parent


@pytest.fixture
def elf_path(project_root: Path) -> Path:
    return project_root / "build" / "app.elf"


@pytest.fixture
def qemu_cmd() -> str:
    return os.environ.get("QEMU", "qemu-system-arm")


@pytest.fixture
def qemu_img() -> str:
    return os.environ.get("QEMU_IMG", "qemu-img")


@pytest.fixture
def qemu_runner(elf_path: Path, qemu_cmd: str) -> Generator[QemuRunner, None, None]:
    runner = QemuRunner(elf_path=elf_path, qemu_cmd=qemu_cmd)
    runner.start()
    yield runner
    runner.stop()


@pytest.fixture
def qemu_with_snapshots(
    elf_path: Path, qemu_cmd: str, qemu_img: str
) -> Generator[QemuRunner, None, None]:
    runner = QemuRunner(
        elf_path=elf_path, qemu_cmd=qemu_cmd, qemu_img=qemu_img, enable_snapshots=True
    )
    runner.start()
    yield runner
    runner.stop()


@pytest.fixture
def uart_reader(qemu_runner: QemuRunner) -> UartReader:
    return UartReader(runner=qemu_runner)


@pytest.fixture
def cmd_client(qemu_runner: QemuRunner) -> Generator[CmdClient, None, None]:
    client = CmdClient(port=qemu_runner.uart1_port)
    client.connect()
    yield client
    client.disconnect()


@pytest.fixture
def snapshot_client(
    qemu_with_snapshots: QemuRunner,
) -> Generator[SnapshotClient, None, None]:
    client = SnapshotClient(port=qemu_with_snapshots.monitor_port)
    client.connect()
    yield client
    client.disconnect()
