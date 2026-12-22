#!/usr/bin/env python3
"""mock-reaper — Zero-dependency scanner for leftover mocks, stubs, and dummy data.

Part of the Reaper Suite (github.com/720-AB).
Detects hardcoded fake payloads, placeholder domains, lorem ipsum, stubbed
functions, and mock API endpoints left behind in production source files.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Iterator

VERSION = "2.0.0"

IGNORE_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    ".next",
    ".nuxt",
    ".pytest_cache",
    ".mypy_cache",
    "coverage",
    ".terraform",
}

TEST_DIRS = {
    "test",
    "tests",
    "__tests__",
    "__mocks__",
    "spec",
    "specs",
    "fixtures",
    "mocks",
    "e2e",
}

SOURCE_EXTS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".rb",
    ".php",
    ".cs",
    ".swift",
    ".json",
    ".yaml",
    ".yml",
    ".html",
    ".vue",
    ".svelte",
}

IGNORE_EXTS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".svg",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".woff",
    ".woff2",
    ".ttf",
    ".mp4",
    ".mp3",
    ".pyc",
    ".so",
    ".dylib",
    ".exe",
    ".lock",
    ".sqlite",
    ".db",
}

TEST_FILE_RE = re.compile(
    r"(?:^test_.*\.py$|_test\.(?:py|go)$\vert{}\.(?:test\vert{}spec\vert{}mock\vert{}fixture)\.[a-z]+$)",
    re.IGNORECASE,
)

INLINE_IGNORE_RE = re.compile(r"mock-reaper:\s*ignore", re.IGNORECASE)

# (rule_id, severity, description, compiled_pattern)
PATTERNS: tuple[tuple[str, str, str, re.Pattern[str]], ...] = (
    (
        "MOCK_API_ENDPOINT",
        "HIGH",
        "External fake/mock API endpoint left in source",
        re.compile(
            r"https?://(?:jsonplaceholder\.typicode\.com|reqres\.in|mockapi\.io|httpbin\.org|fakerapi\.it)[^\s'\"]*",
            re.IGNORECASE,
        ),
    ),
    (
        "LOREM_IPSUM",
        "MEDIUM",
        "Hardcoded Lorem Ipsum placeholder text",
        re.compile(r"\blorem\s+ipsum\b", re.IGNORECASE),
    ),
    (
        "MOCK_IDENTIFIER",
        "MEDIUM",
        "Variable/constant named as mock, fake, or dummy data",
        re.compile(
            r"\b(?:const|let|var|export\s+(?:const|let))?\s*(?:mock|fake|dummy|stub)[A-Z_][A-Za-z0-9_]*\s*[:=]\s*[\[{]",
        ),
    ),
    (
        "PLACEHOLDER_EMAIL",
        "LOW",
        "Placeholder email address (@example.com / test@test.com)",
        re.compile(
            r"\b(?:test@test\.com|user@example\.com|admin@example\.com|john\.?doe@example\.com|foo@bar\.com)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "NOT_IMPLEMENTED_STUB",
        "HIGH",
        "Unimplemented stub left in production path",
        re.compile(
            r"(?:\braise\s+NotImplementedError\b|\bthrow\s+new\s+Error\s*\(\s*['\"]not\s+implemented['\"]|\bpanic\s*\(\s*['\"]not\s+implemented['\"])",
            re.IGNORECASE,
        ),
    ),
    (
        "HARDCODED_MOCK_FLAG",
        "HIGH",
        "Mock mode toggle enabled in code",
        re.compile(
            r"\b(?:USE_MOCK(?:_DATA|_API)?|MOCK_MODE|ENABLE_MOCKS?|IS_MOCK)\s*[:=]\s*(?:true|True|1)\b"
        ),
    ),
    (
        "STUB_TODO",
        "LOW",
        "TODO/FIXME marker indicating temporary mock or stub",
        re.compile(
            r"(?:#|//|/\*)\s*(?:TODO|FIXME|HACK)\b.*\b(?:mock|fake|dummy|stub|hardcod|replace\s+with\s+real)\b",
            re.IGNORECASE,
        ),
    ),
)

ANSI_RED = "\033[91m"
ANSI_YELLOW = "\033[93m"
ANSI_CYAN = "\033[96m"
ANSI_GREEN = "\033[92m"
ANSI_DIM = "\033[2m"
ANSI_BOLD = "\033[1m"
ANSI_RESET = "\033[0m"


@dataclasses.dataclass(frozen=True)
class Finding:
    file: str
    line: int
    rule_id: str
    severity: str
    description: str
    snippet: str


def is_binary_file(path: Path) -> bool:
    """Inspect only the first 1 KB for null bytes to skip binary files fast."""
    try:
        with path.open("rb") as fh:
            return b"\x00" in fh.read(1024)
    except OSError:
        return True


def iter_source_files(
    root: Path, extra_ignores: set[str], include_tests: bool
) -> Iterator[Path]:
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d
            for d in dirnames
            if d not in IGNORE_DIRS
            and d not in extra_ignores
            and (include_tests or d.lower() not in TEST_DIRS)
        ]
        for fname in filenames:
            if fname in extra_ignores:
                continue
            if not include_tests and TEST_FILE_RE.search(fname):
                continue
            fpath = Path(dirpath) / fname
            ext = fpath.suffix.lower()
            if ext in IGNORE_EXTS or ext not in SOURCE_EXTS:
                continue
            if not is_binary_file(fpath):
                yield fpath


def scan_lines(rel_path: str, lines: list[str]) -> list[Finding]:
    findings: list[Finding] = []
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or INLINE_IGNORE_RE.search(stripped):
            continue

        for rule_id, severity, desc, pattern in PATTERNS:
            if pattern.search(line):
                snippet = stripped if len(stripped) <= 90 else stripped[:87] + "..."
                findings.append(
                    Finding(
                        file=rel_path,
                        line=idx,
                        rule_id=rule_id,
                        severity=severity,
                        description=desc,
                        snippet=snippet,
                    )
                )
    return findings


def run_demo() -> int:
    with tempfile.TemporaryDirectory(prefix="mock-reaper-demo-") as tmp:
        demo = Path(tmp)
        (demo / "api.ts").write_text(
            "\n".join(
                [
                    "export const USE_MOCK_DATA = true;",
                    'const endpoint = "https://jsonplaceholder.typicode.com/users";',
                    "const mockUsers = [{ id: 1, email: 'user@example.com' }];",
                    "// TODO: replace with real API call instead of mock",
                    'const bio = "Lorem ipsum dolor sit amet";',
                    'const safe = "real"; // mock-reaper: ignore',
                ]
            ),
            encoding="utf-8",
        )
        (demo / "service.py").write_text(
            "\n".join(
                [
                    "def fetch_balance():",
                    '    raise NotImplementedError("wire up billing")',
                ]
            ),
            encoding="utf-8",
        )
        (demo / "api.test.ts").write_text(
            'const mockUsers = [{ id: 1 }];\n',
            encoding="utf-8",
        )

        print(
            f"{ANSI_CYAN}{ANSI_BOLD}mock-reaper --demo{ANSI_RESET} "
            "(scanning synthetic files; skipping api.test.ts)\n"
        )
        findings: list[Finding] = []
        for fpath in iter_source_files(demo, set(), include_tests=False):
            rel = str(fpath.relative_to(demo))
            lines = fpath.read_text(encoding="utf-8", errors="ignore").splitlines()
            findings.extend(scan_lines(rel, lines))
        print_human_report(findings, use_color=sys.stdout.isatty())
        return 0


def print_human_report(findings: list[Finding], use_color: bool) -> None:
    def c(code: str, text: str) -> str:
        return f"{code}{text}{ANSI_RESET}" if use_color else text

    if not findings:
        print(c(ANSI_GREEN, "✔ mock-reaper: no leftover mocks or stubs detected."))
        return

    sev_color = {"HIGH": ANSI_RED, "MEDIUM": ANSI_YELLOW, "LOW": ANSI_CYAN}
    print(c(ANSI_BOLD, f"✖ mock-reaper found {len(findings)} leftover mock/stub item(s):\n"))
    for f in findings:
        color = sev_color.get(f.severity, ANSI_YELLOW)
        print(
            f"  {c(color, f'[{f.severity}]')} {c(ANSI_CYAN, f'{f.file}:{f.line}')}  "
            f"{c(ANSI_BOLD, f.rule_id)}"
        )
        print(f"       {f.description}")
        print(f"       {c(ANSI_DIM, f.snippet)}\n")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="mock-reaper",
        description="Zero-dependency scanner for leftover mocks, stubs, and dummy data.",
    )
    parser.add_argument("path", nargs="?", default=".", help="Directory or file to scan (default: .)")
    parser.add_argument("--include-tests", action="store_true", help="Scan test directories and *.test.* files too")
    parser.add_argument("--json", action="store_true", help="Output findings as JSON")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 if any finding is detected")
    parser.add_argument("--ignore", action="append", default=[], help="Extra file or directory name to ignore (repeatable)")
    parser.add_argument("--demo", action="store_true", help="Run a safe demo against synthetic mock files")
    parser.add_argument("--version", action="version", version=f"mock-reaper {VERSION}")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if args.demo:
        return run_demo()

    root = Path(args.path).resolve()
    if not root.exists():
        print(f"mock-reaper: path not found: {root}", file=sys.stderr)
        return 2

    findings: list[Finding] = []
    if root.is_file():
        lines = root.read_text(encoding="utf-8", errors="ignore").splitlines()
        findings = scan_lines(root.name, lines)
    else:
        extra_ignores = set(args.ignore)
        for fpath in iter_source_files(root, extra_ignores, include_tests=args.include_tests):
            try:
                text = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            rel = str(fpath.relative_to(root))
            findings.extend(scan_lines(rel, text.splitlines()))

    if args.json:
        print(json.dumps([dataclasses.asdict(f) for f in findings], indent=2))
    else:
        print_human_report(findings, use_color=sys.stdout.isatty())

    if args.strict and findings:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
