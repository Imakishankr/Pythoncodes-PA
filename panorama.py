# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2024-2026 Imakishankr
"""Render offline Panorama configuration text from a trusted CSV or XLSX file."""

import argparse
import csv
from contextlib import closing
import re
from pathlib import Path
from zipfile import BadZipFile

FIELDS = {
    "all": {"Name", "FQDN", "Group"},
    "addresses": {"Name", "FQDN"},
    "groups": {"Group"},
    "members": {"Name", "Group"},
}
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,62}")
LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")


def records(path):
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            yield from csv.reader(stream, strict=True)
    elif path.suffix.lower() == ".xlsx":
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise ValueError("For Excel, install requirements.txt first.") from exc
        book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
        try:
            sheet = book.worksheets[0]
            sheet.reset_dimensions()
            for row in sheet.iter_rows():
                if any(cell.data_type in ("f", "e") for cell in row):
                    raise ValueError("Use values only; formulas and errors are unsupported.")
                yield [cell.value for cell in row]
        finally:
            book.close()
    else:
        raise ValueError("Expected .csv or .xlsx input.")


def render(rows, device, mode="all"):
    if not NAME.fullmatch(device):
        raise ValueError("Invalid device group.")
    rows = iter(rows)
    header = next(rows, [])
    if (len(set(header)) != len(header) or not FIELDS[mode] <= set(header)
            or not set(header) <= FIELDS["all"]):
        raise ValueError("Check header names for the selected mode.")
    addresses, groups, members, names = {}, {}, {}, {}
    for number, row in enumerate(rows, 2):
        if not row or all(v in ("", None) for v in row):
            continue
        if len(row) != len(header):
            raise ValueError(f"Record {number}: wrong column count.")
        data = dict(zip(header, row))
        for key in sorted(FIELDS[mode]):
            value = data[key]
            if not isinstance(value, str):
                raise ValueError(f"Record {number}: expected text in {key}.")
            if key == "FQDN":
                labels = value.split(".")
                if (len(value) > 253 or len(labels) < 2 or labels[-1].isdigit()
                        or not all(LABEL.fullmatch(part) for part in labels)):
                    raise ValueError(f"Record {number}: invalid FQDN.")
            else:
                if not NAME.fullmatch(value):
                    raise ValueError(f"Record {number}: invalid {key}.")
                if names.setdefault(value.lower(), (key, value)) != (key, value):
                    raise ValueError(f"Record {number}: name collision.")
        if mode in ("addresses", "all"):
            name, domain = data["Name"], data["FQDN"].lower()
            if addresses.setdefault(name, domain) != domain:
                raise ValueError(f"Record {number}: conflicting FQDN for one name.")
        if mode == "groups":
            groups[data["Group"]] = None
        if mode in ("members", "all"):
            members[data["Group"], data["Name"]] = None
    prefix = f"set device-group {device}"
    lines = [f"{prefix} address {n} fqdn {d}" for n, d in addresses.items()]
    lines.extend(f"{prefix} address-group {g}" for g in groups)
    lines.extend(f"{prefix} address-group {g} static {n}" for g, n in members)
    if not lines:
        raise ValueError("No data records.")
    return "\n".join(lines) + "\n"


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--device-group", required=True)
    parser.add_argument("--mode", choices=FIELDS, default="all")
    parser.add_argument("--output", type=Path, help="New file; otherwise print to stdout")
    opts = parser.parse_args(args)
    try:
        with closing(records(opts.input)) as rows:
            text = render(rows, opts.device_group, opts.mode)
        if opts.output:
            with opts.output.open("x", encoding="utf-8", newline="\n") as output:
                output.write(text)
        else:
            print(text, end="")
    except (OSError, ValueError, csv.Error, BadZipFile, KeyError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
