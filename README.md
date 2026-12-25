# Pythoncodes-PA · Panorama address generator

[![Checks](https://github.com/Imakishankr/Pythoncodes-PA/actions/workflows/check.yml/badge.svg)](https://github.com/Imakishankr/Pythoncodes-PA/actions/workflows/check.yml) · [GPLv3](LICENSE) · [Report a bug](https://github.com/Imakishankr/Pythoncodes-PA/issues/new/choose)

Generate Palo Alto Networks Panorama CLI text from a list of fully qualified domain names (FQDNs). One Python command handles address objects, address groups and static memberships. It runs offline, needs no device credentials and never pushes or commits configuration.

## First run

Use Python 3.12 as tested on Windows and Linux. CSV input uses only the standard library. Download and extract the ZIP, or clone with Git.

```sh
git clone https://github.com/Imakishankr/Pythoncodes-PA.git
cd Pythoncodes-PA
python panorama.py examples/addresses.csv --device-group demo
```

Use `python3` if that is your Python executable. The [example CSV](examples/addresses.csv) places one object in two groups.

| Name | FQDN | Group |
| --- | --- | --- |
| web | web.example.com | sites |
| api | api.example.org | sites |
| web | web.example.com | frontend |

The [expected output](examples/expected.txt) defines each address once, followed by its memberships.

```text
set device-group demo address web fqdn web.example.com
set device-group demo address api fqdn api.example.org
set device-group demo address-group sites static web
set device-group demo address-group sites static api
set device-group demo address-group frontend static web
```

## Choose a workflow

The four original scripts are now modes of [panorama.py](panorama.py). Use the same file across modes or supply just the required columns.

| `--mode` | Required headers | Output |
| --- | --- | --- |
| `all` (default) | Name, FQDN, Group | Address definitions then static memberships |
| `addresses` | Name, FQDN | One definition per object name |
| `groups` | Group | One bare group declaration per group |
| `members` | Name, Group | One static membership per distinct pair |

```sh
python panorama.py examples/addresses.csv --device-group demo --mode addresses
python panorama.py examples/addresses.csv --device-group demo --mode groups
python panorama.py examples/addresses.csv --device-group demo --mode members
python panorama.py examples/addresses.csv --device-group demo --output review.txt
```

`--device-group` selects the target configuration scope. The `Group` column names an address group inside that scope. Without `--output`, the command prints a preview. File output uses UTF-8 and requires a new filename in an existing directory. Use `--help` for command syntax.

## Excel and test setup

Create a virtual environment in the project folder. On Windows PowerShell run:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m unittest -v
.\.venv\Scripts\python panorama.py sites.xlsx --device-group demo --output review.txt
```

On Linux or macOS run:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest -v
.venv/bin/python panorama.py sites.xlsx --device-group demo --output review.txt
```

For the last command, create your own trusted `sites.xlsx` with the sample headers and values in the first worksheet. Desktop Excel is optional. Select a fresh output name if you already saved the CSV example.

## Input rules and troubleshooting

- Use UTF-8 comma-separated CSV or XLSX. Put headers in row one. Order is flexible. Only `Name`, `Group` and `FQDN` are recognized, with exact spelling. Do not include extra columns, formulas or spreadsheet errors.
- Device group, object and group names must start with an ASCII letter or digit. Use up to 63 characters from letters, digits, dots, underscores and hyphens. Avoid names that differ only by case or overlap between groups and objects.
- Supply a hostname such as `api.example.org`. Omit schemes, paths, ports, wildcards and trailing dots. The tool lowercases domains and does no DNS lookup.
- A conflicting FQDN means one object name refers to different domains. Correct the rows or use distinct names. Identical memberships are emitted once.
- If a file already exists, choose a different output path. The program validates input before opening the output file.

## Review before use

The tests check generated text, input validation and file handling. No live Panorama device was tested. Check your PAN-OS version, device group, existing objects and membership changes in a lab. In particular, verify whether your version accepts empty group declarations before using `groups`. The default mode emits membership commands without separate empty declarations. Back up the target configuration before making changes.

## Project policies

See [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md). Keep operational data and generated files outside the repository. This independent project is unaffiliated with Palo Alto Networks.

Copyright © 2024–2026 Imakishankr. Distributed under the [GNU General Public License version 3 only](LICENSE), without warranty.
