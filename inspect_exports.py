"""Inspect a bounded export tree. Log positions and counts, never workbook text."""
import os
from pathlib import Path
import sys

MAX_FILES = 100
MAX_ENTRIES = 10000


def workbooks(root, raw):
    path = Path(raw)
    if not raw.strip() or path.is_absolute() or '..' in path.parts:
        raise ValueError
    start = root
    for part in path.parts:
        start = start / part
        if start.is_symlink():
            raise ValueError
    if start.is_file() and start.suffix.lower() == '.xlsx':
        return [start]
    if not start.is_dir():
        raise ValueError
    pending, files, count = [start], [], 0
    while pending:
        for entry in pending.pop().iterdir():
            count += 1
            if count > MAX_ENTRIES or entry.is_symlink():
                raise ValueError
            if entry.is_dir():
                pending.append(entry)
            elif entry.suffix.lower() == '.xlsx':
                if not entry.is_file() or len(files) >= MAX_FILES:
                    raise ValueError
                files.append(entry)
    if not files:
        raise ValueError
    return sorted(files)


def main():
    sys.path.insert(0, sys.argv[1])
    from dasta_excel_inspector import inspect_xlsx, UnsupportedWorkbook
    inspected = findings = errors = 0
    try:
        paths = workbooks(Path(os.environ['GITHUB_WORKSPACE']).resolve(strict=True),
                          os.environ['INSPECT_PATH'])
    except (OSError, ValueError):
        print('::error::Invalid, inaccessible or empty export selection. Check the path, links and limits.')
        paths, errors = [], 1
    for index, path in enumerate(paths, 1):
        try:
            report = inspect_xlsx(path)
        except (UnsupportedWorkbook, OSError):
            errors += 1
            print(f'::error::Workbook {index}: inspection incomplete. Check XLSX format and size.')
            continue
        inspected += 1
        items = report['findings']
        findings += len(items)
        print(f'Workbook {index}: {len(items)} findings')
        for item in items[:10]:
            print(f"  Sheet {item['sheet']} | {item['kind']} | {item['location']}")
        if len(items) > 10:
            print(f'  {len(items)-10} more findings. Review locally.')
    status = 'incomplete' if errors else 'findings' if findings else 'clean'
    results = dict(status=status, inspected=inspected, findings=findings, errors=errors)
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
        for key, value in results.items():
            print(f'{key}={value}', file=out)
    print(f'{status}: {inspected} inspected, {findings} findings, {errors} errors')
    if findings:
        print('::error::Review hidden areas or notes before sharing the export.')
    return 2 if errors else int(bool(findings))


if __name__ == '__main__':
    sys.exit(main())
