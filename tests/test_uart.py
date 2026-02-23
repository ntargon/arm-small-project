import pytest

from tests.qemu.uart import UartReader


class TestUartOutput:
    def test_hello_world_output(self, uart_reader: UartReader) -> None:
        output = uart_reader.read_all(timeout=0.1)
        assert output.contains("Hello World")

    def test_uart_output_lines(self, uart_reader: UartReader) -> None:
        output = uart_reader.read_all(timeout=0.1)
        assert len(output.lines) >= 1

    def test_uart_output_not_empty(self, uart_reader: UartReader) -> None:
        output = uart_reader.read_all(timeout=0.1)
        assert output.raw.strip() != ""
