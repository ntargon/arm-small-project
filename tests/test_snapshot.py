import pytest

from tests.qemu.cmd_client import CmdClient
from tests.qemu.snapshot_client import SnapshotClient


class TestSnapshot:
    def test_save_snapshot(self, snapshot_client: SnapshotClient) -> None:
        assert snapshot_client.save_snapshot("test_snap")
        assert snapshot_client.has_snapshot("test_snap")

    def test_list_snapshots(self, snapshot_client: SnapshotClient) -> None:
        snapshot_client.save_snapshot("list_test")
        snapshots = snapshot_client.list_snapshots()
        assert len(snapshots) >= 1
        assert any(s.tag == "list_test" for s in snapshots)

    def test_load_snapshot(self, snapshot_client: SnapshotClient) -> None:
        snapshot_client.save_snapshot("load_test")
        assert snapshot_client.load_snapshot("load_test")

    def test_delete_snapshot(self, snapshot_client: SnapshotClient) -> None:
        snapshot_client.save_snapshot("delete_test")
        assert snapshot_client.has_snapshot("delete_test")
        assert snapshot_client.delete_snapshot("delete_test")
        assert not snapshot_client.has_snapshot("delete_test")

    def test_pause_continue(self, snapshot_client: SnapshotClient) -> None:
        assert snapshot_client.pause_execution()
        assert snapshot_client.continue_execution()

    def test_snapshot_preserves_state(
        self,
        snapshot_client: SnapshotClient,
        cmd_client_for_snapshot: CmdClient,
    ) -> None:
        cmd_client_for_snapshot.send_command("SET snap_test=original")
        assert (
            cmd_client_for_snapshot.send_command("GET snap_test")
            == "snap_test=original"
        )

        snapshot_client.save_snapshot("state_test")

        cmd_client_for_snapshot.send_command("SET snap_test=changed")
        assert (
            cmd_client_for_snapshot.send_command("GET snap_test") == "snap_test=changed"
        )

        snapshot_client.load_snapshot("state_test")
        snapshot_client.continue_execution()

        assert (
            cmd_client_for_snapshot.send_command("GET snap_test")
            == "snap_test=original"
        )
