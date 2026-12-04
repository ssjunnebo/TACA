import os
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest import mock

from taca.illumina.Runs import Run
from taca.utils import misc


def test_get_boot_time_parses_proc_stat():
    proc_stat = "cpu  1 2 3\nbtime 1700000000\nprocesses 42\n"
    with mock.patch("builtins.open", mock.mock_open(read_data=proc_stat)):
        assert misc.get_boot_time() == datetime.fromtimestamp(1700000000)


def test_get_boot_time_unavailable():
    with mock.patch("builtins.open", side_effect=OSError):
        assert misc.get_boot_time() is None


def test_created_before_last_boot(tmp_path):
    f = tmp_path / "transferring"
    f.touch()
    now = datetime.now()
    with mock.patch.object(
        misc, "get_boot_time", return_value=now + timedelta(hours=1)
    ):
        assert misc.created_before_last_boot(str(f))
    with mock.patch.object(
        misc, "get_boot_time", return_value=now - timedelta(hours=1)
    ):
        assert not misc.created_before_last_boot(str(f))
    with mock.patch.object(misc, "get_boot_time", return_value=None):
        assert not misc.created_before_last_boot(str(f))


def _fake_run(tmp_path):
    run_dir = tmp_path / "20261201_A00001_0001_AFCIDXX"
    run_dir.mkdir()
    (run_dir / "transferring").touch()
    transfer_file = tmp_path / "transfer.tsv"
    transfer_file.write_text("some_other_run\t2026-12-01\n")
    return SimpleNamespace(id=run_dir.name, run_dir=str(run_dir)), str(transfer_file)


def test_is_transferred_ongoing(tmp_path):
    run, transfer_file = _fake_run(tmp_path)
    with mock.patch.object(misc, "created_before_last_boot", return_value=False):
        assert Run.is_transferred(run, transfer_file)
    assert os.path.exists(os.path.join(run.run_dir, "transferring"))


def test_is_transferred_stale_after_reboot(tmp_path):
    run, transfer_file = _fake_run(tmp_path)
    with mock.patch.object(misc, "created_before_last_boot", return_value=True):
        assert not Run.is_transferred(run, transfer_file)
    assert not os.path.exists(os.path.join(run.run_dir, "transferring"))
