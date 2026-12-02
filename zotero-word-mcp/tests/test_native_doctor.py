import json
import sqlite3

import pytest

from zotero_word_mcp.native_bridge import (
    citation_item_key,
    compact_identity_report,
    installed_style_path,
    local_item_identities,
    repair_citation_code,
)
from zotero_word_mcp.word_bridge import BridgeError


def make_library(path):
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE items (itemID INTEGER PRIMARY KEY, libraryID INTEGER NOT NULL, key TEXT NOT NULL);
        CREATE TABLE deletedItems (itemID INTEGER PRIMARY KEY);
        INSERT INTO items(itemID, libraryID, key) VALUES (1, 1, 'ABCD1234');
        INSERT INTO items(itemID, libraryID, key) VALUES (2, 7, 'DELETED1');
        INSERT INTO deletedItems(itemID) VALUES (2);
        """
    )
    conn.commit()
    conn.close()


def test_citation_item_key_accepts_key_or_uri():
    assert citation_item_key({"key": "abcd1234"}) == "ABCD1234"
    assert citation_item_key({"uris": ["http://zotero.org/users/99/items/EFGH5678"]}) == "EFGH5678"
    assert citation_item_key({"itemData": {"id": 1}}) is None


def test_local_identity_ignores_wrong_web_id_and_deleted_items(tmp_path):
    db = tmp_path / "zotero.sqlite"
    make_library(db)
    assert local_item_identities(db, ["abcd1234"]) == {"ABCD1234": 1}
    with pytest.raises(BridgeError, match="找不到条目"):
        local_item_identities(db, ["DELETED1"])


def test_local_identity_uses_snapshot_when_live_database_is_locked(tmp_path):
    db = tmp_path / "zotero.sqlite"
    make_library(db)
    locker = sqlite3.connect(db)
    locker.execute("BEGIN EXCLUSIVE")
    locker.execute("UPDATE items SET key='TEMP9999' WHERE itemID=1")
    try:
        assert local_item_identities(db, ["ABCD1234"]) == {"ABCD1234": 1}
    finally:
        locker.rollback()
        locker.close()


def test_repair_citation_code_uses_local_library_identity():
    payload = {
        "citationID": "test",
        "citationItems": [
            {
                "libraryID": 17365633,
                "uris": ["http://zotero.org/users/17365633/items/ABCD1234"],
            }
        ],
    }
    code = "ITEM CSL_CITATION " + json.dumps(payload)
    repaired, changes = repair_citation_code(code, {"ABCD1234": 1})
    repaired_payload = json.loads(repaired[repaired.find("{") :])
    assert repaired_payload["citationItems"][0]["key"] == "ABCD1234"
    assert repaired_payload["citationItems"][0]["libraryID"] == 1
    assert changes == [{"key": "ABCD1234", "oldLibraryID": 17365633, "newLibraryID": 1}]


def test_installed_style_is_resolved_by_csl_id(tmp_path):
    styles = tmp_path / "styles"
    styles.mkdir()
    csl = styles / "renamed-file.csl"
    csl.write_text(
        '<?xml version="1.0"?><style xmlns="http://purl.org/net/xbiblio/csl"><info>'
        "<id>http://www.zotero.org/styles/experimental-eye-research</id>"
        "</info></style>",
        encoding="utf-8",
    )
    assert installed_style_path("http://www.zotero.org/styles/experimental-eye-research", tmp_path) == csl


def test_identity_report_is_compact_unless_verbose():
    identity = {
        "citationFieldCount": 3,
        "itemKeyCount": 7,
        "identityRepairCount": 8,
        "localLibraryIDs": [1],
        "identityRepairs": [{"key": "ABCD1234"}],
    }
    assert "identityRepairs" not in compact_identity_report(identity)
    assert compact_identity_report(identity, verbose=True)["identityRepairs"] == [{"key": "ABCD1234"}]
