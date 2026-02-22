from __future__ import annotations

import socket
import time
from typing import Optional


class CmdClient:
    def __init__(self, host: str = "localhost", port: int = 5555, timeout: float = 5.0):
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
                return
            except (ConnectionRefusedError, OSError):
                if self._socket:
                    self._socket.close()
                time.sleep(retry_delay)
        raise ConnectionError(f"Could not connect to {self.host}:{self.port}")

    def disconnect(self) -> None:
        if self._socket:
            self._socket.close()
            self._socket = None

    def send_command(self, cmd: str) -> str:
        if not self._socket:
            raise RuntimeError("Not connected")
        self._socket.sendall((cmd + "\r").encode())
        response = b""
        while True:
            chunk = self._socket.recv(1024)
            if not chunk:
                break
            response += chunk
            if b"\n" in response:
                break
        return response.decode().strip()

    def __enter__(self) -> "CmdClient":
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.disconnect()
