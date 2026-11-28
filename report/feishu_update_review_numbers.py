#!/usr/bin/env python3
"""Patch only the two review numbers in the live §4.5/§4.6 tables.

This is intentionally narrow: it finds the robustness table's "3-board
triple" Worst cell and the winners table's "V 135°" SRANGE₀ cell, and
replaces those text runs.  It does not rebuild or reorder any section.

    python feishu_update_review_numbers.py --dry-run
    python feishu_update_review_numbers.py
"""
from __future__ import annotations

import argparse
import sys
import time

import requests

from feishu_inspect import BASE, check, get_json, get_tenant_token, load_credentials

DOC = "Fvdld3xEGo0UY9xfKszcxU6HnGc"

TARGETS = (
    # (header marker, row marker, column header, new text)
    ("Candidate", "3-board triple", "Worst", "+0.21 dB"),
    ("Rank", "V 135° / y 5.25 mm", "SRANGE₀", "26°"),
)


def text_of(block):
    for value in block.values():
        if isinstance(value, dict) and "elements" in value:
            return "".join(
                element.get("text_run", {}).get("content", "")
                for element in value["elements"]
            )
    return ""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    app_id, app_secret = load_credentials()
    session = requests.Session()
    session.headers.update(
        {"Authorization": f"Bearer {get_tenant_token(app_id, app_secret)}"})

    items, token = [], None
    while True:
        params = {"page_size": 500}
        if token:
            params["page_token"] = token
        data = check(get_json(
            session, f"/docx/v1/documents/{DOC}/blocks", params), "list")
        items += data["items"]
        token = data.get("page_token")
        if not data.get("has_more"):
            break

    blocks = items
    children = {}
    for block in blocks:
        children.setdefault(block.get("parent_id"), []).append(block)

    def cells_of(table):
        ids = table.get("children") or [
            b["block_id"] for b in children.get(table["block_id"], [])]
        return ids

    def grid_of(table):
        prop = (table.get("table") or {}).get("property") or {}
        cols = int(prop.get("column_size") or 0)
        if cols <= 0:
            return []
        cells = cells_of(table)
        grid = []
        for index, cell_id in enumerate(cells):
            kids = children.get(cell_id, [])
            text_block = next((k for k in kids if text_of(k)), None)
            grid.append({
                "cell": cell_id,
                "block": text_block["block_id"] if text_block else None,
                "text": text_of(text_block) if text_block else "",
                "row": index // cols,
                "col": index % cols,
            })
        return grid

    changes = []
    for table in (b for b in blocks if b.get("block_type") == 31):
        grid = grid_of(table)
        if not grid:
            continue
        rows = {}
        for cell in grid:
            rows.setdefault(cell["row"], {})[cell["col"]] = cell
        for header_marker, row_marker, column_header, new_text in TARGETS:
            header = next(
                (r for r in rows.values()
                 if any(c["text"] == header_marker for c in r.values())),
                None,
            )
            if header is None:
                continue
            col = next(
                (c["col"] for c in header.values()
                 if c["text"] == column_header), None)
            if col is None:
                continue
            target_row = next(
                (r for r in rows.values()
                 if any(c["text"] == row_marker for c in r.values())),
                None,
            )
            if target_row is None or col not in target_row:
                continue
            cell = target_row[col]
            if cell["block"] and cell["text"] != new_text:
                changes.append((table["block_id"], cell, new_text, column_header))

    if not changes:
        print("no matching cells found; nothing to do")
        return 1

    for table_id, cell, new_text, label in changes:
        print(
            f"table {table_id} cell {cell['cell']} ({label}): "
            f"{cell['text']!r} -> {new_text!r}"
        )
    if args.dry_run:
        print("[dry run] no writes")
        return 0

    for table_id, cell, new_text, label in changes:
        response = session.patch(
            f"{BASE}/docx/v1/documents/{DOC}/blocks/{cell['block']}",
            json={"update_text_elements": {
                "elements": [{"text_run": {"content": new_text}}]}},
            timeout=60,
        ).json()
        print(f"patch {cell['block']}: code {response.get('code')} "
              f"{response.get('msg')}")
        if response.get("code") != 0:
            return 2
        time.sleep(0.3)
    print("done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
