from __future__ import annotations

import subprocess
import threading
import time
from pathlib import Path
from typing import Optional


class QemuRunner:
    def __init__(
        self,
        elf_path: Path,
        qemu_cmd: str = "qemu-system-arm",
        machine: str = "xilinx-zynq-a9",
        timeout: float = 10.0,
        uart1_port: int = 5555,
    ):
        self.elf_path = Path(elf_path)
        self.qemu_cmd = qemu_cmd
        self.machine = machine
        self.timeout = timeout
        self.uart1_port = uart1_port
        self._process: Optional[subprocess.Popen] = None
        self._output_buffer: list[str] = []
        self._reader_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

    @property
    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def _read_stdout(self) -> None:
        if not self._process or not self._process.stdout:
            return
        while not self._stop_event.is_set() and self.is_running:
            try:
                char = self._process.stdout.read(1)
                if char:
                    self._output_buffer.append(char)
                else:
                    break
            except Exception:
                break

    def start(self) -> None:
        if self.is_running:
            return

        cmd = [
            self.qemu_cmd,
            "-M",
            self.machine,
            "-kernel",
            str(self.elf_path),
            "-nographic",
            "-serial",
            "stdio",
            "-serial",
            f"tcp::{self.uart1_port},server,nowait",
            "-monitor",
            "none",
        ]

        self._process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=0,
        )

        self._output_buffer = []
        self._stop_event.clear()
        self._reader_thread = threading.Thread(target=self._read_stdout, daemon=True)
        self._reader_thread.start()

        time.sleep(0.2)

    def stop(self) -> None:
        self._stop_event.set()
        if self._process:
            self._process.terminate()
            try:
                self._process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait()
            self._process = None
        if self._reader_thread:
            self._reader_thread.join(timeout=1)
            self._reader_thread = None

    def get_output(self) -> str:
        return "".join(self._output_buffer)

    def read_until(self, pattern: str, timeout: Optional[float] = None) -> str:
        timeout = timeout or self.timeout
        start_time = time.time()

        while time.time() - start_time < timeout:
            output = self.get_output()
            if pattern in output:
                return output
            if not self.is_running:
                time.sleep(0.1)
                return self.get_output()
            time.sleep(0.05)

        return self.get_output()

    def __enter__(self) -> "QemuRunner":
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.stop()
