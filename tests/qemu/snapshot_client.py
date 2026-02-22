from __future__ import annotations

import json
import socket
import time
from dataclasses import dataclass
from typing import Optional


@dataclass
class SnapshotInfo:
    tag: str
    vm_size: str
    date: str
    vm_clock: str
    icount: str = ""


class SnapshotClient:
    def __init__(
        self, host: str = "localhost", port: int = 4444, timeout: float = 30.0
    ):
        self.host = host
        self.port = port
        self.timeout = timeout
        self._socket: Optional[socket.socket] = None

    def connect(self, max_retries: int = 10, retry_delay: float = 0.5) -> None:
        for _ in range(max_retries):
            try:
                self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self._socket.settimeout(self.timeout)
                self._socket.connect((self.host, self.port))
                self._negotiate_capabilities()
                return
            except (ConnectionRefusedError, OSError):
                if self._socket:
                    self._socket.close()
                time.sleep(retry_delay)
        raise ConnectionError(f"Could not connect to {self.host}:{self.port}")

    def disconnect(self) -> None:
        if self._socket:
            try:
                self._socket.close()
            except Exception:
                pass
            self._socket = None

    def _recv_response(self, wait_time: float = 0.5) -> dict:
        if not self._socket:
            raise RuntimeError("Not connected")

        self._socket.settimeout(0.1)
        data = b""
        start = time.time()

        while time.time() - start < wait_time:
            try:
                chunk = self._socket.recv(4096)
                if not chunk:
                    break
                data += chunk
            except socket.timeout:
                if data:
                    break
                continue
            except Exception:
                break

        lines = data.decode().strip().split("\n")
        for line in reversed(lines):
            line = line.strip()
            if line:
                try:
                    return json.loads(line)
                except json.JSONDecodeError:
                    continue
        return {}

    def _negotiate_capabilities(self) -> None:
        greeting = self._recv_response()
        if "QMP" not in greeting:
            raise RuntimeError("Invalid QMP greeting")

        self._socket.sendall(b'{"execute": "qmp_capabilities"}\n')
        response = self._recv_response()
        if "error" in response:
            raise RuntimeError(f"Failed to negotiate capabilities: {response}")

    def _execute(
        self, command: str, arguments: Optional[dict] = None, wait_time: float = 0.5
    ) -> dict:
        if not self._socket:
            raise RuntimeError("Not connected")

        cmd = {"execute": command}
        if arguments:
            cmd["arguments"] = arguments

        self._socket.sendall((json.dumps(cmd) + "\n").encode())
        return self._recv_response(wait_time=wait_time)

    def _execute_hmp(self, command_line: str, wait_time: float = 0.5) -> str:
        response = self._execute(
            "human-monitor-command", {"command-line": command_line}, wait_time=wait_time
        )
        return response.get("return", "")

    def save_snapshot(self, tag: str) -> bool:
        self._execute_hmp(f"savevm {tag}", wait_time=2.0)
        return True

    def load_snapshot(self, tag: str) -> bool:
        response = self._execute_hmp(f"loadvm {tag}")
        return (
            "error" not in response.lower() and "does not exist" not in response.lower()
        )

    def delete_snapshot(self, tag: str) -> bool:
        response = self._execute_hmp(f"delvm {tag}")
        return True

    def list_snapshots(self) -> list[SnapshotInfo]:
        output = self._execute_hmp("info snapshots")
        snapshots: list[SnapshotInfo] = []

        for line in output.split("\n"):
            line = line.strip()
            if (
                not line
                or line.startswith("List of snapshots")
                or line.startswith("ID")
            ):
                continue
            parts = line.split()
            if len(parts) >= 5 and parts[0] == "--":
                snapshots.append(
                    SnapshotInfo(
                        tag=parts[1],
                        vm_size=parts[2],
                        date=parts[3],
                        vm_clock=parts[4] if len(parts) > 4 else "",
                        icount=parts[5] if len(parts) > 5 else "",
                    )
                )

        return snapshots

    def has_snapshot(self, tag: str) -> bool:
        snapshots = self.list_snapshots()
        return any(s.tag == tag for s in snapshots)

    def continue_execution(self) -> bool:
        response = self._execute("cont")
        return "return" in response

    def pause_execution(self) -> bool:
        response = self._execute("stop")
        return "return" in response

    def quit(self) -> None:
        try:
            self._execute("quit")
        except Exception:
            pass

    def __enter__(self) -> "SnapshotClient":
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.disconnect()
