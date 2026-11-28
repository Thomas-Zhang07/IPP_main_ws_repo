"""R2 regression: --drop-old must not delete without a verified receipt."""

import json
import runpy
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import MagicMock, patch

import pytest

PATH = Path(__file__).resolve().parent / "feishu_section2_pairs.py"
ROOT = "ZNyHdUaAdonejVxoiiNc9hsBngf"
DOC = "Fvdld3xEGo0UY9xfKszcxU6HnGc"
TITLE = "2. Layouts, measured vs ideal"


def _blocks(replacement_children, original_children):
    blocks = [{"block_id": ROOT, "block_type": 3, "children": []}]
    for name in ("replacement", "original"):
        blocks.append({
            "block_type": 4, "parent_id": ROOT, "block_id": name,
            "heading2": {"elements": [{"text_run": {"content": TITLE}}]},
        })
    for name, count in (("replacement", replacement_children),
                        ("original", original_children)):
        for i in range(count):
            blocks.append({
                "block_type": 2, "parent_id": name,
                "block_id": f"{name}-{i}",
            })
    return blocks


def _run(blocks, argv):
    api, http = ModuleType("feishu_inspect"), ModuleType("requests")
    session = MagicMock()
    http.Session = lambda: session
    api.BASE = "mock://offline"
    api.load_credentials = lambda: ("", "")
    api.get_tenant_token = lambda *_: ""
    api.check = lambda data, *_: data
    api.get_json = lambda *_, **__: {"items": blocks, "has_more": False}
    with patch.dict(sys.modules, feishu_inspect=api, requests=http):
        mod = runpy.run_path(str(PATH))
        session.delete.return_value.json.return_value = {"code": 0}
        with patch.object(sys, "argv", [str(PATH)] + argv):
            try:
                mod["main"]()
                code = 0
            except SystemExit as error:
                code = error.code
    return session, code


def _receipt(tmp_path, replacement, children):
    path = tmp_path / "receipt.json"
    path.write_text(json.dumps({
        "doc": DOC, "replacement": replacement, "children": children,
    }), encoding="utf-8")
    return path


def test_drop_old_without_receipt_refuses(tmp_path):
    session, code = _run(_blocks(0, 5), ["--drop-old"])
    assert not session.delete.called
    assert code != 0


def test_drop_old_refuses_an_empty_replacement(tmp_path):
    receipt = _receipt(tmp_path, "replacement", 5)
    session, code = _run(
        _blocks(0, 5), ["--drop-old", "--receipt", str(receipt)])
    assert not session.delete.called
    assert code != 0


def test_drop_old_deletes_the_original_after_verification(tmp_path):
    receipt = _receipt(tmp_path, "replacement", 2)
    session, code = _run(
        _blocks(2, 5), ["--drop-old", "--receipt", str(receipt)])
    assert code == 0
    assert session.delete.called
    assert session.delete.call_args.kwargs["json"] == {
        "start_index": 1, "end_index": 2,
    }
    assert not receipt.exists()
