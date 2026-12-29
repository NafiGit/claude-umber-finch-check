#!/usr/bin/env python3
"""Check a Claude Desktop version against the fixed version for its release channel.

Optionally list files whose name matches "Umber Finch". Standard library only,
no network access. Files are never opened, changed or deleted.
"""

import argparse
import json
import os
import re
import sys

FIXED_VERSIONS = {
    "stable": "20.3155.2",
    "latest": "20.9373.0",
    "staggered": "19.39161.8",
}
NAME_PATTERNS = ("umber-finch", "umber finch")
DEFAULT_MAX_FILES = 100_000
CAVEAT = (
    "A matching file name does not prove that the check ran or that data was "
    "collected. Not finding one does not prove the opposite."
)
VERSION_RE = re.compile(r"([0-9]{1,9})\.([0-9]{1,9})\.([0-9]{1,9})")


def parse_version(text):
    """Turn "20.3155.2" into (20, 3155, 2). Raise ValueError for anything else."""
    match = VERSION_RE.fullmatch(text.strip())
    if not match:
        raise ValueError(
            f"bad version {text!r}: expected three numbers such as 20.3155.2"
        )
    return tuple(int(part) for part in match.groups())


def is_fixed(version, channel):
    return parse_version(version) >= parse_version(FIXED_VERSIONS[channel])


def name_matches(name):
    folded = name.casefold()
    return any(pattern in folded for pattern in NAME_PATTERNS)


def scan(directories, max_files=DEFAULT_MAX_FILES):
    """Walk the directories and collect matching file names.

    Symlinked subdirectories are not followed, so link loops cannot occur.
    """
    matches = []
    errors = []
    examined = 0
    capped = False

    def record_error(error):
        errors.append(f"{error.filename}: {error.strerror}")

    for directory in directories:
        for root, dirs, files in os.walk(
            directory, onerror=record_error, followlinks=False
        ):
            dirs.sort()
            for name in sorted(files):
                if examined >= max_files:
                    capped = True
                    break
                examined += 1
                if name_matches(name):
                    matches.append(os.path.abspath(os.path.join(root, name)))
            if capped:
                break
        if capped:
            break

    return {
        "directories": [os.path.abspath(d) for d in directories],
        "files_examined": examined,
        "matches": list(dict.fromkeys(matches)),
        "errors": errors,
        "capped": capped,
        "complete": not capped and not errors,
    }


def printable(text):
    """Escape control characters and undecodable bytes found in file names."""
    return "".join(
        c if c.isprintable() else c.encode("unicode_escape").decode("ascii")
        for c in text
    )


def format_report(result):
    status = "FIXED" if result["fixed"] else "UPDATE NEEDED"
    lines = [
        f"Version: {result['version']} ({result['channel']} channel)",
        f"Fixed version for this channel: {result['fixed_version']} or higher",
        f"Result: {status}",
    ]
    found = result["scan"]
    if found is None:
        lines.append("File search: not run (use --scan DIR)")
    else:
        count = len(found["matches"])
        lines.append(
            f"File search: {count} matching file(s) found, "
            f"{found['files_examined']} file name(s) examined"
        )
        lines += [f"  {printable(path)}" for path in found["matches"]]
        if found["capped"]:
            lines.append(
                "WARNING: search stopped at the file cap. It is incomplete; "
                "raise --max-files or scan a narrower directory."
            )
        if found["errors"]:
            lines.append(
                f"WARNING: {len(found['errors'])} location(s) could not be read. "
                "The search is incomplete."
            )
            lines += [f"  {printable(e)}" for e in found["errors"][:5]]
    lines.append(f"Caveat: {CAVEAT}")
    return "\n".join(lines)


def positive_int(text):
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return value


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version", required=True, help="e.g. 20.3155.1")
    parser.add_argument("--channel", required=True, choices=sorted(FIXED_VERSIONS))
    parser.add_argument(
        "--scan",
        nargs="+",
        action="extend",
        metavar="DIR",
        help="directories to search by file name",
    )
    parser.add_argument(
        "--max-files",
        type=positive_int,
        default=DEFAULT_MAX_FILES,
        help=f"stop after this many files (default {DEFAULT_MAX_FILES})",
    )
    parser.add_argument("--json", action="store_true", help="print JSON")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)  # exits with code 2 on usage errors
    try:
        fixed = is_fixed(args.version, args.channel)
    except ValueError as error:
        parser.error(str(error))
    for directory in args.scan or []:
        if not os.path.isdir(directory):
            parser.error(f"not a directory: {printable(directory)}")

    found = scan(args.scan, args.max_files) if args.scan else None
    code = 1 if not fixed or (found and found["matches"]) else 0
    result = {
        "version": args.version.strip(),
        "channel": args.channel,
        "fixed_version": FIXED_VERSIONS[args.channel],
        "fixed": fixed,
        "scan": found,
        "caveat": CAVEAT,
        "exit_code": code,
    }
    print(json.dumps(result, indent=2) if args.json else format_report(result))
    return code


if __name__ == "__main__":
    sys.exit(main())
