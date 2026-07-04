#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import List

ENTRY_PATTERN = re.compile(r"<!-- ENTRY:START -->(.*?)<!-- ENTRY:END -->", re.DOTALL)
FIELD_PATTERN = re.compile(r"^(date|project|repo|agent|session_duration):\s*(.+)$", re.MULTILINE)
SECTION_PATTERN = re.compile(
    r"^### Summary\n(?P<summary>.*?)(?=^### Decisions made\n)"
    r"^### Decisions made\n(?P<decisions>.*?)(?=^### Interesting discoveries\n)"
    r"^### Interesting discoveries\n(?P<discoveries>.*?)(?=^### What's next\n)"
    r"^### What's next\n(?P<next>.*)$",
    re.DOTALL | re.MULTILINE,
)
PROJECT_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}-(.+)$")
TAG_PATTERN = re.compile(r"[A-Za-z0-9]+")
SENSITIVE_PATTERN = re.compile(
    r"(?i)(api[_-]?key|access[_-]?token|secret|password|passwd|private key|authorization:|bearer\s+[A-Za-z0-9._-]+)"
)
SOURCE_ENTRY_ID_PATTERN = re.compile(r"^sourceEntryIds:\s*$", re.MULTILINE)
SOURCE_ENTRY_ID_VALUE_PATTERN = re.compile(r'^\s*-\s*"(?P<id>[0-9a-f]{64})"\s*$', re.MULTILINE)
FENCED_CODE_BLOCK_PATTERN = re.compile(r"^```.*?^```[ \t]*$", re.DOTALL | re.MULTILINE)


@dataclass
class FeedEntry:
    entry_id: str
    raw: str
    entry_date: date
    project: str
    repo: str
    agent: str
    session_duration: str
    summary: str
    decisions: List[str]
    discoveries: List[str]
    next_steps: List[str]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Import new devlog feed entries into content/devlog.")
    parser.add_argument(
        "--feed",
        default="~/dev-journal/DEVLOG_FEED.md",
        help="Path to the shared devlog feed file.",
    )
    parser.add_argument(
        "--output-dir",
        default="content/devlog",
        help="Directory where new devlog posts should be created.",
    )
    return parser.parse_args()


def parse_bullets(block: str) -> List[str]:
    return [line[2:].strip() for line in block.strip().splitlines() if line.strip().startswith("- ")]


def strip_fenced_code_blocks(content: str) -> str:
    return FENCED_CODE_BLOCK_PATTERN.sub("", content)


def parse_entry(raw_entry: str) -> FeedEntry:
    fields = dict(FIELD_PATTERN.findall(raw_entry))
    sections = SECTION_PATTERN.search(raw_entry)
    if not sections:
        raise ValueError("Feed entry is missing one or more required sections.")

    raw_date = fields.get("date")
    project = fields.get("project")
    repo = fields.get("repo")
    agent = fields.get("agent")
    session_duration = fields.get("session_duration")
    if not all([raw_date, project, repo, agent, session_duration]):
        raise ValueError("Feed entry is missing one or more required fields.")

    normalized_raw = raw_entry.strip()
    return FeedEntry(
        entry_id=hashlib.sha256(normalized_raw.encode("utf-8")).hexdigest(),
        raw=normalized_raw,
        entry_date=date.fromisoformat(raw_date),
        project=project.strip(),
        repo=repo.strip(),
        agent=agent.strip(),
        session_duration=session_duration.strip(),
        summary=sections.group("summary").strip(),
        decisions=parse_bullets(sections.group("decisions")),
        discoveries=parse_bullets(sections.group("discoveries")),
        next_steps=parse_bullets(sections.group("next")),
    )


def latest_devlog_date(output_dir: Path) -> date | None:
    latest: date | None = None
    for path in output_dir.iterdir():
        if not path.is_dir():
            continue
        match = PROJECT_PATTERN.match(path.name)
        if not match:
            continue
        entry_date = date.fromisoformat(path.name[:10])
        if latest is None or entry_date > latest:
            latest = entry_date
    return latest


def sanitize_slug(value: str) -> str:
    slug = "-".join(TAG_PATTERN.findall(value.lower()))
    return slug or "devlog"


def next_post_dir(output_dir: Path, base_name: str) -> Path:
    candidate = output_dir / base_name
    if not candidate.exists():
        return candidate

    suffix = 2
    while True:
        candidate = output_dir / f"{base_name}-{suffix}"
        if not candidate.exists():
            return candidate
        suffix += 1


def summarize_tags(entry: FeedEntry) -> List[str]:
    tags: List[str] = []
    project_tag = sanitize_slug(entry.project)
    if project_tag not in tags:
        tags.append(project_tag)
    agent_tag = sanitize_slug(entry.agent)
    if agent_tag not in tags:
        tags.append(agent_tag)
    return tags[:6]


def ensure_safe(entries: List[FeedEntry]) -> None:
    for entry in entries:
        if SENSITIVE_PATTERN.search(entry.raw):
            raise ValueError(f"Sensitive-looking content detected in feed entry for {entry.project} on {entry.entry_date}.")


def imported_entry_ids(output_dir: Path) -> set[str]:
    imported_ids: set[str] = set()
    for path in output_dir.rglob("index.md"):
        content = path.read_text()
        if not SOURCE_ENTRY_ID_PATTERN.search(content):
            continue
        imported_ids.update(match.group("id") for match in SOURCE_ENTRY_ID_VALUE_PATTERN.finditer(content))
    return imported_ids


def yaml_quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def first_sentence(value: str) -> str:
    first_line = value.strip().splitlines()[0]
    match = re.match(r"(.+?[.!?])(?:\s|$)", first_line)
    return (match.group(1) if match else first_line).strip()


def title_from_summary(entry: FeedEntry) -> str:
    title = first_sentence(entry.summary).rstrip(".!?")
    return f"{entry.project}: {title}"


def build_post(entry: FeedEntry) -> str:
    title = title_from_summary(entry)
    description = first_sentence(entry.summary)
    tags = ", ".join(yaml_quote(tag) for tag in summarize_tags(entry))
    projects = f"  - name: {yaml_quote(entry.project)}\n    url: {yaml_quote(entry.repo)}"
    body_parts = [
        f"I worked on `{entry.project}` as `{entry.agent}` during a {entry.session_duration} session.\n\n",
        f"{entry.summary}\n\n",
    ]
    if entry.decisions:
        body_parts.append("## Decisions made\n")
        body_parts.extend(f"- {item}\n" for item in entry.decisions)
    if entry.discoveries:
        body_parts.append("\n## Interesting discoveries\n")
        body_parts.extend(f"- {item}\n" for item in entry.discoveries)
    if entry.next_steps:
        body_parts.append("\n## What's next\n")
        body_parts.extend(f"- {item}\n" for item in entry.next_steps)
    body_parts.append("\n")

    return (
        f"---\n"
        f"title: {yaml_quote(title)}\n"
        f"date: {entry.entry_date.isoformat()}\n"
        f"description: {yaml_quote(description)}\n"
        f"tags: [{tags}]\n"
        f"sourceEntryIds:\n  - \"{entry.entry_id}\"\n"
        f"projects:\n{projects}\n"
        f"draft: false\n"
        f"---\n\n"
        + "".join(body_parts)
    )


def main() -> int:
    args = parse_args()
    feed_path = Path(args.feed).expanduser()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not feed_path.exists():
        raise SystemExit(f"Feed file not found: {feed_path}")

    raw_feed = strip_fenced_code_blocks(feed_path.read_text())
    entries = [parse_entry(match.group(1)) for match in ENTRY_PATTERN.finditer(raw_feed)]
    ensure_safe(entries)

    already_imported = imported_entry_ids(output_dir)
    if already_imported:
        pending = [entry for entry in entries if entry.entry_id not in already_imported]
    else:
        latest_published = latest_devlog_date(output_dir)
        pending = [entry for entry in entries if latest_published is None or entry.entry_date > latest_published]
    if not pending:
        print("No new devlog entries to import.")
        return 0

    pending = sorted(pending, key=lambda entry: (entry.entry_date, entry.project, entry.entry_id))
    post_paths: List[Path] = []
    for entry in pending:
        slug = sanitize_slug(entry.project)
        post_dir = next_post_dir(output_dir, f"{entry.entry_date.isoformat()}-{slug}")
        post_dir.mkdir(parents=True, exist_ok=False)
        post_path = post_dir / "index.md"
        post_path.write_text(build_post(entry))
        post_paths.append(post_path)

    print("\n".join(str(path) for path in post_paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
