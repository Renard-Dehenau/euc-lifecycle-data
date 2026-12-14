"""Offline tests for SQL reconciliation sidecars."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import release_contract as rc

def test_reconciliation_counts_and_history(tmp_path, monkeypatch):
    paths = rc.output_paths(tmp_path, "sample")
    old = [{"RecordId": "a", "ContentHash": "1"}, {"RecordId": "b", "ContentHash": "1"}, {"RecordId": "c", "ContentHash": "1"}]
    new = [{"RecordId": "a", "ContentHash": "2"}, {"RecordId": "b", "ContentHash": "1"}, {"RecordId": "d", "ContentHash": "1"}]
    monkeypatch.setenv("GITHUB_RUN_ID", "100")
    monkeypatch.setenv("GITHUB_RUN_ATTEMPT", "1")
    rc.write_reconciliation(paths, "S", old, new, 2, 4)
    current = paths.STATISTICS_FILE.with_name("sample-reconciliation.csv")
    history = paths.STATISTICS_FILE.with_name("sample-reconciliation-history.csv")
    row = rc.read_csv(current, rc.RECONCILIATION_COLUMNS)[0]
    assert row["InsertedRecords"] == "1"
    assert row["UpdatedRecords"] == "1"
    assert row["UnchangedRecords"] == "1"
    assert row["RemovedFromSnapshotRecords"] == "1"
    assert row["WithdrawnRecords"] == ""
    assert row["RejectedRecords"] == "2"
    assert row["PublishedRecords"] == "3"
    rc.write_reconciliation(paths, "S", old, new, 2, 4)
    assert len(rc.read_csv(history, rc.RECONCILIATION_COLUMNS)) == 1
    monkeypatch.setenv("GITHUB_RUN_ID", "101")
    rc.write_reconciliation(paths, "S", None, new, 0, 4)
    row = rc.read_csv(current, rc.RECONCILIATION_COLUMNS)[0]
    assert row["BaselineStatus"] == "SCHEMA_MISMATCH"
    assert row["InsertedRecords"] == ""
    assert len(rc.read_csv(history, rc.RECONCILIATION_COLUMNS)) == 2


def test_incomplete_and_failed_reconciliation_counts_are_unknown(tmp_path, monkeypatch):
    paths = rc.output_paths(tmp_path, "sample")
    old = [{"RecordId": "a", "ContentHash": "1"}, {"RecordId": "b", "ContentHash": "1"}]
    new = [{"RecordId": "a", "ContentHash": "1"}]
    monkeypatch.setenv("GITHUB_RUN_ID", "200")
    rc.write_reconciliation(paths, "S", old, new, 1, 2,
                            baseline_status="INCOMPLETE_EXTRACTION", extraction_complete=False)
    current = paths.STATISTICS_FILE.with_name("sample-reconciliation.csv")
    row = rc.read_csv(current, rc.RECONCILIATION_COLUMNS)[0]
    assert row["RemovedFromSnapshotRecords"] == ""
    assert row["InsertedRecords"] == ""
    monkeypatch.setenv("GITHUB_RUN_ID", "201")
    rc.write_reconciliation(paths, "S", old, new, 1, None,
                            status="FAILED", extraction_complete=False)
    row = rc.read_csv(current, rc.RECONCILIATION_COLUMNS)[0]
    assert row["RunStatus"] == "FAILED"
    assert row["PublishedRecords"] == ""
    assert row["UpdatedRecords"] == ""
