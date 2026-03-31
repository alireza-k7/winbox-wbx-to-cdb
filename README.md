# WinBox WBX to CDB Converter

Small Python script to convert a WinBox `.wbx` export into a WinBox beta compatible `.cdb` file.

The converter was built by reverse engineering a working `test.cdb` sample and validating the result with a real WinBox beta import.

## Requirements

- Python 3.9 or newer

## Usage

Convert a `.wbx` file and create a `.cdb` file next to it:

```bash
python3 wbx_to_cdb.py /path/to/your-file.wbx
```

Write the output to a custom file:

```bash
python3 wbx_to_cdb.py /path/to/your-file.wbx -o /path/to/output.cdb
```

Print a short summary after conversion:

```bash
python3 wbx_to_cdb.py /path/to/your-file.wbx --stdout-summary
```

## Notes

- The output file defaults to the same name as the input file with a `.cdb` extension.
- The converter currently supports up to `255` entries per output file.
- The script expects the input file to be a WinBox `.wbx` export.
- For the tested sample, mapping CDB field `9` from the WBX `note` field worked correctly in WinBox beta.

## Example

```bash
python3 wbx_to_cdb.py ./winbox-my.wbx --stdout-summary
```

Expected output:

```text
Created winbox-my.cdb from winbox-my.wbx
entries=90, entries_with_group=9, entries_with_note=90
supported_wbx_fields=group, host, keep-pwd, login, note, pwd, secure-mode, type
```

## Disclaimer

This project is based on observed file patterns rather than official MikroTik documentation. It is intended for interoperability and migration of your own saved WinBox entries.
