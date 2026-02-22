import pytest

from tests.qemu.cmd_client import CmdClient


class TestEchoCommand:
    def test_echo_returns_same_text(self, cmd_client_fast: CmdClient) -> None:
        response = cmd_client_fast.send_command("ECHO hello")
        assert response == "hello"

    def test_echo_with_spaces(self, cmd_client_fast: CmdClient) -> None:
        response = cmd_client_fast.send_command("ECHO hello world")
        assert response == "hello world"

    def test_echo_empty(self, cmd_client_fast: CmdClient) -> None:
        response = cmd_client_fast.send_command("ECHO")
        assert response == ""


class TestSetGetCommand:
    def test_set_and_get_single_variable(self, cmd_client_fast: CmdClient) -> None:
        cmd_client_fast.send_command("SET foo=bar")
        response = cmd_client_fast.send_command("GET foo")
        assert response == "foo=bar"

    def test_set_overwrites_value(self, cmd_client_fast: CmdClient) -> None:
        cmd_client_fast.send_command("SET key=value1")
        cmd_client_fast.send_command("SET key=value2")
        response = cmd_client_fast.send_command("GET key")
        assert response == "key=value2"

    def test_get_nonexistent_returns_error(self, cmd_client_fast: CmdClient) -> None:
        response = cmd_client_fast.send_command("GET nonexistent")
        assert "ERROR" in response


class TestHelpCommand:
    def test_help_returns_command_list(self, cmd_client_fast: CmdClient) -> None:
        response = cmd_client_fast.send_command("HELP")
        assert "ECHO" in response
        assert "SET" in response
        assert "GET" in response
        assert "HELP" in response
        assert "Commands:" in response


class TestCountCommand:
    def test_count_returns_1_on_first_call(self, cmd_client_fast: CmdClient) -> None:
        response = cmd_client_fast.send_command("COUNT")
        assert response == "1"

    def test_count_increments_on_each_call(self, cmd_client_fast: CmdClient) -> None:
        assert cmd_client_fast.send_command("COUNT") == "1"
        assert cmd_client_fast.send_command("COUNT") == "2"
        assert cmd_client_fast.send_command("COUNT") == "3"

    def test_count_resets_to_0_after_10(self, cmd_client_fast: CmdClient) -> None:
        for _ in range(9):
            cmd_client_fast.send_command("COUNT")
        assert cmd_client_fast.send_command("COUNT") == "10"
        assert cmd_client_fast.send_command("COUNT") == "0"


class TestInvalidCommand:
    def test_unknown_command_returns_error(self, cmd_client_fast: CmdClient) -> None:
        response = cmd_client_fast.send_command("UNKNOWN")
        assert "ERROR" in response

    def test_malformed_set_returns_error(self, cmd_client_fast: CmdClient) -> None:
        response = cmd_client_fast.send_command("SET invalid")
        assert "ERROR" in response
