from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from tests.qemu.runner import QemuRunner


@dataclass
class UartOutput:
    raw: str
    lines: list[str]

    def contains(self, pattern: str) -> bool:
        return pattern in self.raw

    def matches(self, pattern: str) -> list[re.Match]:
        return list(re.finditer(pattern, self.raw))

    def get_lines_with(self, text: str) -> list[str]:
        return [line for line in self.lines if text in line]


class UartReader:
    def __init__(self, runner: QemuRunner):
        self.runner = runner

    def read_all(self, timeout: float = 5.0) -> UartOutput:
        import time

        start = time.time()
        while time.time() - start < timeout:
            if not self.runner.is_running:
                break
            time.sleep(0.1)
        raw = self.runner.get_output()
        lines = [line for line in raw.split("\n") if line.strip()]
        return UartOutput(raw=raw, lines=lines)

    def read_until_pattern(self, pattern: str, timeout: float = 5.0) -> UartOutput:
        raw = self.runner.read_until(pattern, timeout=timeout)
        lines = [line for line in raw.split("\n") if line.strip()]
        return UartOutput(raw=raw, lines=lines)

    def wait_for_line(self, expected: str, timeout: float = 5.0) -> Optional[str]:
        import time

        start = time.time()
        while time.time() - start < timeout:
            output = self.read_all(timeout=0.5)
            for line in output.lines:
                if expected in line:
                    return line
        return None
