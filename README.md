# DASTA Excel Inspector

Check the **generated XLSX files** before uploading an artifact or sending a price list.
A workbook can look ready while a hidden column, a filtered row or an old cell
note is still in the file. This GitHub Action inspects the actual exports on the runner.

[Try the sample files](https://www.dasta-gmbh.de/en/insights/excel-inspector/) ·
[Praxisbeispiel auf Deutsch](https://www.dasta-gmbh.de/wissen/excel-inspector/)

## Inspect an export

Add the following step after creating the files and before distribution.
Use the normal success condition for the distribution step. For production, pin
third-party actions to the reviewed full commit SHA.

```yaml
name: Inspect exports
on: workflow_dispatch
permissions:
  contents: read
jobs:
  inspect:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
        with:
          persist-credentials: false
      # Generate your exports here, or use committed sample files.
      - uses: DASTA-GmbH/excel-inspector-action@v0.1.0
        id: excel
        with:
          path: exports
```

The required input `path` is one file or directory relative to the workspace.
Directories are scanned recursively for `.xlsx` (case-insensitive). Other formats
are outside the check. Supply a literal path, not a glob. Use a dedicated export
directory. Absolute paths, parent traversal, symbolic links, empty selections,
trees above 10,000 entries and batches above 100 workbooks fail the check.

| Result | Step | Meaning |
| --- | --- | --- |
| clean | success | All selected files were inspected with zero findings in scope. |
| findings | failure | Review the reported positions before sharing. |
| incomplete | failure | At least one file or the selection could not be inspected. Previously found issues still count. |

For a completed inspection, outputs are `status`, `inspected`, `findings` and
`errors`. A runner or installation failure can stop the step before outputs exist.
The log identifies workbooks by sorted relative path order (starting at 1) and shows
up to ten positions per workbook, using sheet numbers, categories and locations.
The inspector omits workbook names, sheet names, cell values and note contents.
GitHub may log the supplied path. Use a neutral directory name for sensitive exports.

## Reproduce the three outcomes

Copy this project to `.github/actions/excel-inspector-action` in a test repository
and use `uses: ./.github/actions/excel-inspector-action` after checkout.
Only use synthetic data for this exercise.

1. Copy `test/data/values.xlsx` into an empty `exports` folder. Expect success.
2. Add `test/data/example.xlsx` under `exports/test/`. Expect four findings.
   Sheet 1 has column C and row 4 hidden and a note at B2. Sheet 2 is very hidden.
3. Replace the second file with an empty file named `broken.xlsx`. Expect an
   incomplete check, even though the first file is readable.

Run `python3 test/check.py -v` from the action repository to test the runner command.

## Requirements and limits

Test on Ubuntu with Bash, Python 3.10+ and pip. The action installs pinned,
hash-checked wheels of [DASTA Excel Inspector](https://github.com/DASTA-GmbH/excel-inspector/tree/v0.1.0)
and defusedxml in a temporary directory. It requires package-index access.
Workbook analysis runs locally on the runner. Use a runner appropriate for your data.

The inspector checks sheet visibility, hidden rows and column ranges, and classic
notes in conventional XLSX files up to 10 MiB. Other limits apply to ZIP entries
and expanded sizes. Unsupported structures, encrypted workbooks and threaded
comments can cause an incomplete inspection. Visible data, formulas, charts,
metadata and the absence of sensitive data require separate review. The action
does not edit files or authorize distribution.

## Kurzfassung

Prüfen Sie die fertigen XLSX-Exporte vor der Weitergabe. Der Schritt stoppt bei
ausgeblendeten Blättern, Zeilen, Spaltenbereichen und klassischen Zellnotizen.
Bei einer unlesbaren Arbeitsmappe lautet der Status `incomplete`. Auch ein
leerer Ordner stoppt den Ablauf. Verwenden Sie für die erste Probe ausschließlich
die mitgelieferten Beispieldateien.

Apache-2.0. The sample workbooks are from DASTA Excel Inspector 0.1.0.
