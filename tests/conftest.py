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


@pytest.fixture(scope="session")
def project_root() -> Path:
    return Path(__file__).parent.parent


@pytest.fixture(scope="session")
def elf_path(project_root: Path) -> Path:
    return project_root / "build" / "app.elf"


@pytest.fixture(scope="session")
def qemu_cmd() -> str:
    return os.environ.get("QEMU", "qemu-system-arm")


@pytest.fixture(scope="session")
def qemu_img() -> str:
    return os.environ.get("QEMU_IMG", "qemu-img")


@pytest.fixture(scope="session")
def worker_port_offset(request: pytest.FixtureRequest) -> int:
    workerinput = getattr(request.config, "workerinput", None)
    if workerinput:
        worker_id = workerinput.get("workerid", "master")
    else:
        worker_id = "master"

    if worker_id.startswith("gw"):
        return int(worker_id[2:])
    return 0


@pytest.fixture(scope="session")
def qemu_runner_ports(worker_port_offset: int) -> tuple[int, int]:
    return (40000 + worker_port_offset * 10, 40001 + worker_port_offset * 10)


@pytest.fixture(scope="session")
def qemu_snapshot_ports(worker_port_offset: int) -> tuple[int, int]:
    return (50000 + worker_port_offset * 10, 50001 + worker_port_offset * 10)


@pytest.fixture(scope="session")
def qemu_cmd_test_ports(worker_port_offset: int) -> tuple[int, int]:
    return (60000 + worker_port_offset * 10, 60001 + worker_port_offset * 10)


@pytest.fixture
def qemu_runner(
    elf_path: Path, qemu_cmd: str, qemu_runner_ports: tuple[int, int]
) -> Generator[QemuRunner, None, None]:
    uart_port, monitor_port = qemu_runner_ports
    runner = QemuRunner(
        elf_path=elf_path,
        qemu_cmd=qemu_cmd,
        uart1_port=uart_port,
        monitor_port=monitor_port,
    )
    runner.start()
    yield runner
    runner.stop()


@pytest.fixture
def qemu_with_snapshots(
    elf_path: Path, qemu_cmd: str, qemu_img: str, qemu_snapshot_ports: tuple[int, int]
) -> Generator[QemuRunner, None, None]:
    uart_port, monitor_port = qemu_snapshot_ports
    runner = QemuRunner(
        elf_path=elf_path,
        qemu_cmd=qemu_cmd,
        qemu_img=qemu_img,
        enable_snapshots=True,
        uart1_port=uart_port,
        monitor_port=monitor_port,
    )
    runner.start()
    yield runner
    runner.stop()


@pytest.fixture
def uart_reader(qemu_runner: QemuRunner) -> UartReader:
    return UartReader(runner=qemu_runner)


@pytest.fixture
def cmd_client_for_snapshot(
    qemu_with_snapshots: QemuRunner,
) -> Generator[CmdClient, None, None]:
    client = CmdClient(port=qemu_with_snapshots.uart1_port)
    client.connect()
    yield client
    client.disconnect()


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


@pytest.fixture(scope="session")
def qemu_for_cmd_tests(
    elf_path: Path, qemu_cmd: str, qemu_img: str, qemu_cmd_test_ports: tuple[int, int]
) -> Generator[QemuRunner, None, None]:
    uart_port, monitor_port = qemu_cmd_test_ports
    runner = QemuRunner(
        elf_path=elf_path,
        qemu_cmd=qemu_cmd,
        qemu_img=qemu_img,
        enable_snapshots=True,
        uart1_port=uart_port,
        monitor_port=monitor_port,
    )
    runner.start()
    yield runner
    runner.stop()


@pytest.fixture(scope="session")
def snapshot_client_for_cmd(
    qemu_for_cmd_tests: QemuRunner,
) -> Generator[SnapshotClient, None, None]:
    import time

    client = SnapshotClient(port=qemu_for_cmd_tests.monitor_port)
    client.connect()
    time.sleep(0.5)
    client.save_snapshot("init_state")
    yield client
    client.disconnect()


@pytest.fixture(scope="session")
def cmd_client_fast(
    qemu_for_cmd_tests: QemuRunner,
) -> Generator[CmdClient, None, None]:
    client = CmdClient(port=qemu_for_cmd_tests.uart1_port)
    client.connect()
    yield client
    client.disconnect()


@pytest.fixture(autouse=True)
def reset_cmd_state(request: pytest.FixtureRequest) -> Generator[None, None, None]:
    fixturenames = getattr(request.node, "fixturenames", [])
    if "cmd_client_fast" not in fixturenames:
        yield
        return
    snapshot_client = request.getfixturevalue("snapshot_client_for_cmd")
    snapshot_client.load_snapshot("init_state")
    snapshot_client.continue_execution()
    yield
