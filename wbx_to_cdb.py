#!/usr/bin/env python3

from __future__ import annotations

import argparse
import sys
from pathlib import Path


WBX_MAGIC = bytes.fromhex("0f10c0be")
CDB_MAGIC = bytes.fromhex("0df01dc0")
CDB_RECORD_PREFIX = b"M2\x07\x00\x00\x01\x01\x00\xfe\x09"
SUPPORTED_FIELDS = ("group", "host", "keep-pwd", "login", "note", "pwd", "secure-mode", "type")


def parse_wbx(path: Path) -> list[dict[str, str]]:
    data = path.read_bytes()
    if len(data) < 4 or data[:4] != WBX_MAGIC:
        raise ValueError(f"{path} does not look like a supported WinBox .wbx file")

    entries: list[dict[str, str]] = []
    current: dict[str, str] = {}
    offset = 4

    while offset < len(data):
        if offset + 2 > len(data):
            raise ValueError("truncated field length in .wbx")

        field_len = int.from_bytes(data[offset : offset + 2], "little")
        offset += 2

        if field_len == 0:
            if current:
                entries.append(current)
                current = {}
            continue

        field = data[offset : offset + field_len]
        offset += field_len
        if len(field) != field_len:
            raise ValueError("truncated field payload in .wbx")
        if not field:
            continue

        key_len = field[0]
        if key_len + 1 > len(field):
            raise ValueError("invalid key length in .wbx")

        key = field[1 : 1 + key_len].decode("utf-8", "replace")
        value = field[1 + key_len :].decode("utf-8", "replace")
        current[key] = value

    if current:
        entries.append(current)

    return entries


def validate_entries(entries: list[dict[str, str]]) -> None:
    if not entries:
        raise ValueError("no entries were found in the .wbx file")
    if len(entries) > 255:
        raise ValueError(
            f"found {len(entries)} entries; this encoder currently supports up to 255 entries per output file"
        )

    for index, entry in enumerate(entries, start=1):
        missing = [field for field in ("host", "login", "pwd") if not entry.get(field)]
        if missing:
            raise ValueError(f"entry #{index} is missing required fields: {', '.join(missing)}")


def encode_cdb_field(field_id: int, value: str, flag: int = 0x00) -> bytes:
    raw = value.encode("utf-8")
    if len(raw) > 255:
        raise ValueError(f"field {field_id} is too long for this encoder")
    return field_id.to_bytes(2, "little") + bytes([flag, 0x21, len(raw)]) + raw


def encode_cdb_record(index: int, entry: dict[str, str], field9_source: str) -> bytes:
    if not 1 <= index <= 255:
        raise ValueError("this encoder currently supports up to 255 entries")

    note = entry.get("note", "")
    group = entry.get("group", "")
    field9 = note if field9_source == "note" else (group or note)

    record = bytearray(CDB_RECORD_PREFIX + bytes([index]))
    record.extend(encode_cdb_field(1, entry.get("host", "")))
    record.extend(encode_cdb_field(2, entry.get("login", "")))
    record.extend(encode_cdb_field(3, entry.get("pwd", "")))
    record.extend(encode_cdb_field(4, note))
    record.extend(encode_cdb_field(9, field9, flag=0xFE))
    record.extend(encode_cdb_field(8, "mine"))
    record.extend(encode_cdb_field(12, "<own>"))
    record.extend(encode_cdb_field(11, ""))
    return len(record).to_bytes(4, "little") + record


def build_cdb(entries: list[dict[str, str]], field9_source: str) -> bytes:
    output = bytearray(CDB_MAGIC)
    for index, entry in enumerate(entries, start=1):
        output.extend(encode_cdb_record(index, entry, field9_source=field9_source))
    return bytes(output)


def summarize_entries(entries: list[dict[str, str]]) -> str:
    groups = sum(1 for entry in entries if entry.get("group"))
    notes = sum(1 for entry in entries if entry.get("note"))
    return f"entries={len(entries)}, entries_with_group={groups}, entries_with_note={notes}"


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert a WinBox .wbx export into a WinBox beta compatible .cdb file."
    )
    parser.add_argument(
        "input",
        type=Path,
        help="path to the source .wbx file",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="path for the generated .cdb file; defaults to the input path with a .cdb extension",
    )
    parser.add_argument(
        "--field9-source",
        choices=("note", "group"),
        default="note",
        help="use the WBX note or group field for CDB field 9; default: note",
    )
    parser.add_argument(
        "--stdout-summary",
        action="store_true",
        help="print a short conversion summary after writing the output file",
    )
    return parser


def main() -> None:
    parser = build_arg_parser()
    args = parser.parse_args()

    try:
        if not args.input.exists():
            raise ValueError(f"input file not found: {args.input}")
        if args.input.suffix.lower() != ".wbx":
            raise ValueError("input file must have a .wbx extension")

        entries = parse_wbx(args.input)
        validate_entries(entries)

        output = args.output or args.input.with_suffix(".cdb")
        if output.suffix.lower() != ".cdb":
            output = output.with_suffix(".cdb")

        output.write_bytes(build_cdb(entries, field9_source=args.field9_source))
        print(f"Created {output} from {args.input}")
        if args.stdout_summary:
            print(summarize_entries(entries))
            print(f"supported_wbx_fields={', '.join(SUPPORTED_FIELDS)}")
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
