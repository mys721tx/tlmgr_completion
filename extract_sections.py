#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Split the output of `tlmgr help` into sections and outline their nesting.

Writes to the output directory:
    outline.txt           every heading, indented by its depth
    <section>.txt         each main section other than ACTIONS
    actions/<action>.txt  each entry of the ACTIONS section

Usage:
    tlmgr help | uv run extract_sections.py [OUTPUT_DIR]
"""

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "help_sections"

ACTION_NAME = re.compile(r"\w[\w-]*")
NUMBERED_ITEM = re.compile(r"\d+\.\s")


@dataclass
class Heading:
    line: int  # index into the lines of the help
    depth: int  # 0 for main sections
    title: str


def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip())


def find_heading_lines(lines: list[str]) -> dict[int, int]:
    """Map each line that looks like a heading to the indent of its body.

    A heading starts a block and is followed, without a blank line, by a deeper
    line. Several headings in a row may share one body.
    """
    bodies: dict[int, int] = {}
    for i in range(len(lines) - 2, -1, -1):
        if not lines[i].strip() or not lines[i + 1].strip():
            continue
        indent, following = indent_of(lines[i]), indent_of(lines[i + 1])
        if following > indent:
            bodies[i] = following
        elif following == indent and i + 1 in bodies:
            bodies[i] = bodies[i + 1]

    headings: dict[int, int] = {}
    for i in sorted(bodies):
        if i == 0 or not lines[i - 1].strip() or i - 1 in headings:
            headings[i] = bodies[i]
    return headings


def find_headings(lines: list[str]) -> list[Heading]:
    """Find all headings and work out how they nest."""
    headings: list[Heading] = []
    parents: list[tuple[int, int]] = []  # indents of the headings and bodies

    for i, body in find_heading_lines(lines).items():
        indent, title = indent_of(lines[i]), lines[i].strip()
        if NUMBERED_ITEM.match(title):
            continue

        # The end of a wrapped heading, such as the one of `conf`
        if headings and headings[-1].line == i - 1:
            previous = headings[-1].title
            if previous.count("[") > previous.count("]"):
                headings[-1].title += f" {title}"
                headings[-1].line = i
                continue

        while parents and parents[-1][0] >= indent:
            parents.pop()
        # Subsections are indented by two or three spaces. Any other heading
        # lines up with the body of its parent, or it is example code.
        if parents and indent not in (2, 3, parents[-1][1]):
            continue

        # Short items have their text on the same line, after a wide gap.
        title = re.split(r"\s{3,}", title)[0]
        headings.append(Heading(i, len(parents), title))
        parents.append((indent, body))

    return headings


def file_name(title: str) -> str:
    return re.sub(r"[^\w-]+", "_", title.lower()) + ".txt"


def split_sections(lines: list[str], headings: list[Heading]) -> dict[str, str]:
    """Map output file names to the contents of their sections."""
    starts: list[tuple[int, str | None]] = []
    in_actions = False
    for heading in headings:
        if heading.depth == 0:
            in_actions = heading.title == "ACTIONS"
            name = None if in_actions else file_name(heading.title)
            starts.append((heading.line, name))
        elif in_actions and heading.depth == 1:
            if match := ACTION_NAME.match(heading.title):
                starts.append((heading.line, f"actions/{match[0]}.txt"))

    ends = [line for line, _ in starts[1:]] + [len(lines)]
    return {
        name: "\n".join(lines[start:end]).rstrip() + "\n"
        for (start, name), end in zip(starts, ends)
        if name
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Split the output of `tlmgr help`, read from stdin, into sections."
    )
    parser.add_argument(
        "output_dir",
        nargs="?",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="where to write the sections (default: %(default)s)",
    )
    args = parser.parse_args()

    if sys.stdin.isatty():
        parser.error("pipe the output of `tlmgr help` into this script")

    lines = sys.stdin.read().splitlines()
    headings = find_headings(lines)
    files = split_sections(lines, headings)
    if "options.txt" not in files or not any(n.startswith("actions/") for n in files):
        sys.exit("error: no OPTIONS or ACTIONS section in the input")
    files["outline.txt"] = "".join(f"{'    ' * h.depth}{h.title}\n" for h in headings)

    (args.output_dir / "actions").mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (args.output_dir / name).write_text(content, encoding="utf-8")

    print(f"Wrote {len(files)} files to {args.output_dir}")


if __name__ == "__main__":
    main()
