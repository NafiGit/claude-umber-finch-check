# Umber Finch version check

## The problem

Anthropic ran a fraud-prevention test in Claude Desktop from December 15 to 27,
2026, on fewer than 10% of Free, Pro, Max and Ultra accounts. The test is now off
and its data is being deleted. Fixed versions of the app are available:

| Release channel | Fixed version       |
|-----------------|---------------------|
| stable          | 20.3155.2 or higher |
| latest          | 20.9373.0 or higher |
| staggered       | 19.39161.8 or higher |

Two questions are easy to mix up:

1. **Is my installed version fixed?** Comparing version numbers answers this.
2. **Did the test run on my account, and was data collected?** This tool cannot
   answer that. A file named `Umber Finch` or `umber-finch.bin` on disk does not
   prove that the check ran or that data was collected.

## Screenshots

Sample version numbers only. These were not read from a real installation.

![Checker showing update needed for sample version 20.3155.1 on the stable channel](screenshot-update-needed.png)

![Checker showing fixed for sample version 20.3155.2 on the stable channel](screenshot-fixed.png)

## Usage

Needs Python 3.8 or newer. No packages to install.

```sh
python3 check.py --version 20.3155.1 --channel stable
python3 check.py --version 20.9373.0 --channel latest --scan DIR1 DIR2
python3 check.py --version 19.39161.8 --channel staggered --scan DIR --json
```

The version numbers above are examples. Use the version and channel of your own
installation.

`--scan` searches the directories you name, including subdirectories, for file
names containing `umber-finch` or `umber finch`, ignoring case. Choose the
directories yourself; the tool does not assume where such a file would be.
`--max-files` limits the search (default 100000).

For the browser version, open `index.html`. It compares version numbers only.

## Exit codes

| Code | Meaning |
|------|---------|
| 0    | Version is fixed and no matching file was found (or no search was requested) |
| 1    | Update needed, or a matching file was found |
| 2    | Bad input: malformed version, unknown channel, or a `--scan` path that is not a directory |

An incomplete search (file cap reached, or a location that could not be read)
does not change the exit code. Scripts should also check `scan.complete` in the
`--json` output.

## Limits

- It cannot tell whether the test ran on your account or whether data was
  collected.
- It does not detect your version or channel. You type them in.
- A version must be three dot-separated numbers.
- The search matches file names only. It does not open files, and it ignores
  directory names and renamed files.
- Symlinked subdirectories are not followed. A directory you pass to `--scan` is
  followed even if it is itself a symlink.
- It does not update or delete anything. No network access.
- The version thresholds are written into `check.py` and `index.html`. They do
  not update themselves.

## Tests

```sh
python3 -m unittest -v
```

## Source

<https://support.claude.com/en/articles/19289096-removing-a-fraud-prevention-test-from-claude>

The dates, account share and version numbers here were checked against that
page on December 29, 2026. This is not an Anthropic tool.
