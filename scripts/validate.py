#!/usr/bin/env python3
"""Validate skill invocation policies, maintained Markdown, configs, links, and sync invariants."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from collections import Counter
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

MAINTAINED_TOP_LEVEL = ("README.md", "AGENTS.md")
MAINTAINED_DIRS = ("repo-disclosure", "agent-permissions")

NON_HARNESS_REFERENCES = {"controls.md", "checklist.md", "secret-scan.md"}

DATA_CLASS_LABELS = ("PUBLIC", "PRIVATE-OWNED", "CONFIDENTIAL", "RESTRICTED")

FENCE_RE = re.compile(
    r"^([ \t]*)(`{3,})([^\n]*)\n(.*?)^\1\2[ \t]*$",
    re.DOTALL | re.MULTILINE,
)
FRONTMATTER_RE = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", re.DOTALL)
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
IGNORED_LINK_PREFIXES = ("http://", "https://", "mailto:", "t3-thread://")
HEADING_RE = re.compile(r"^#{1,6}[ \t]+(.+)$", re.MULTILINE)
VERIFIED_DATE_RE = re.compile(r"^Verified against:.*\b\d{4}-\d{2}-\d{2}\b", re.MULTILINE)


class SkillLoader(yaml.SafeLoader):
    """Reject ambiguous skill metadata without changing vendor config parsing."""

    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep=deep)
        if len(result) != len(node.value):
            raise yaml.YAMLError(f"duplicate key in mapping at line {node.start_mark.line + 1}")
        return result

    def construct_scalar(self, node):
        if node.tag == "tag:yaml.org,2002:bool" and node.value.lower() not in ("true", "false"):
            raise yaml.YAMLError(f"use true or false for boolean at line {node.start_mark.line + 1}")
        return super().construct_scalar(node)


def strip_jsonc(text: str) -> str:
    """Remove // and /* */ comments and trailing commas outside JSON strings."""
    out: list[str] = []
    i = 0
    n = len(text)
    in_string = False

    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
        elif ch == '"':
            in_string = True
            out.append(ch)
            i += 1
        elif text[i : i + 2] == "//":
            i += 2
            while i < n and text[i] != "\n":
                i += 1
        elif text[i : i + 2] == "/*":
            i += 2
            while i < n and text[i : i + 2] != "*/":
                if text[i] == "\n":
                    out.append("\n")
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1

    # Remove trailing commas before } or ] outside strings.
    cleaned = "".join(out)
    result: list[str] = []
    i = 0
    n = len(cleaned)
    in_string = False
    while i < n:
        ch = cleaned[i]
        if in_string:
            result.append(ch)
            if ch == "\\" and i + 1 < n:
                result.append(cleaned[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
        elif ch == '"':
            in_string = True
            result.append(ch)
            i += 1
        elif ch == ",":
            j = i + 1
            while j < n and cleaned[j] in " \t\r\n":
                j += 1
            if j < n and cleaned[j] in "}]":
                i += 1
                continue
            result.append(ch)
            i += 1
        else:
            result.append(ch)
            i += 1

    return "".join(result)


def iter_maintained_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for name in MAINTAINED_TOP_LEVEL:
        path = root / name
        if path.is_file():
            files.append(path)
    for dirname in MAINTAINED_DIRS:
        base = root / dirname
        if base.is_dir():
            files.extend(sorted(base.rglob("*.md")))
    return files


class Validator:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.failures: list[str] = []
        self.counts: Counter[str] = Counter()
        self.node_path = shutil.which("node")

    def fail(self, msg: str) -> None:
        self.failures.append(msg)
        print(f"FAIL: {msg}")

    def rel(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def check_js_syntax(self, rel: str, line: int, body: str) -> None:
        if not self.node_path:
            self.fail(f"{rel}:{line}: Node.js is required to check JavaScript syntax")
            return

        suffix = ".mjs" if re.search(r"^\s*(?:import|export)\b", body, re.MULTILINE) else ".js"
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=suffix, encoding="utf-8", newline="\n", delete=False
        ) as tmp:
            tmp.write(body)
            tmp_path = Path(tmp.name)

        try:
            proc = subprocess.run(
                [self.node_path, "--check", str(tmp_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode != 0:
                err = (proc.stderr or proc.stdout).strip().splitlines()
                detail = err[-1] if err else f"exit code {proc.returncode}"
                self.fail(f"{rel}:{line} js: {detail}")
            else:
                self.counts["js"] += 1
        finally:
            tmp_path.unlink(missing_ok=True)

    def check_skill_frontmatter(self, path: Path, text: str) -> None:
        rel = self.rel(path)
        m = FRONTMATTER_RE.match(text)
        if not m:
            self.fail(f"{rel}: missing YAML frontmatter")
            return
        try:
            data = yaml.load(m.group(1), Loader=SkillLoader)
        except Exception as exc:
            self.fail(f"{rel}: invalid YAML frontmatter: {exc}")
            return
        if not isinstance(data, dict):
            self.fail(f"{rel}: frontmatter must be a YAML mapping")
            return
        if data.get("name") != path.parent.name:
            self.fail(f"{rel}: skill name must match directory '{path.parent.name}'")
        if not isinstance(data.get("description"), str) or not data["description"].strip():
            self.fail(f"{rel}: frontmatter missing non-empty 'description'")
        if data.get("disable-model-invocation") is not True:
            self.fail(f"{rel}: frontmatter must set 'disable-model-invocation: true'")
        self.counts["frontmatter"] += 1

    def check_codex_policy(self, skill: Path) -> None:
        path = skill / "agents" / "openai.yaml"
        try:
            data = yaml.load(path.read_text(encoding="utf-8"), Loader=SkillLoader)
        except (OSError, UnicodeError, yaml.YAMLError) as exc:
            self.fail(f"{self.rel(path)}: cannot load Codex policy: {exc}")
            return

        policy = data.get("policy") if isinstance(data, dict) else None
        if not isinstance(policy, dict) or policy.get("allow_implicit_invocation") is not False:
            self.fail(f"{self.rel(path)}: policy.allow_implicit_invocation must be false")
            return
        self.counts["codex_policies"] += 1

    def check_fenced_blocks(self, path: Path, text: str) -> None:
        rel = self.rel(path)
        for m in FENCE_RE.finditer(text):
            indent, _fence, info, raw_body = m.groups()
            lang = info.strip().split()[0].lower() if info.strip() else ""
            line = text[: m.start()].count("\n") + 1
            body = "\n".join(
                ln.removeprefix(indent) if indent else ln for ln in raw_body.split("\n")
            )

            if lang == "json":
                try:
                    json.loads(body)
                    self.counts["json"] += 1
                except Exception as exc:
                    self.fail(f"{rel}:{line} json: {exc}")
            elif lang == "jsonc":
                try:
                    json.loads(strip_jsonc(body))
                    self.counts["jsonc"] += 1
                except Exception as exc:
                    self.fail(f"{rel}:{line} jsonc: {exc}")
            elif lang == "toml":
                try:
                    tomllib.loads(body)
                    self.counts["toml"] += 1
                except Exception as exc:
                    self.fail(f"{rel}:{line} toml: {exc}")
            elif lang in ("yaml", "yml"):
                try:
                    list(yaml.safe_load_all(body))
                    self.counts["yaml"] += 1
                except Exception as exc:
                    self.fail(f"{rel}:{line} {lang}: {exc}")
            elif lang in ("markdown", "md"):
                fm = FRONTMATTER_RE.match(body)
                if fm:
                    try:
                        parsed = yaml.safe_load(fm.group(1))
                        if not isinstance(parsed, dict):
                            self.fail(f"{rel}:{line} markdown frontmatter: expected YAML mapping")
                        else:
                            self.counts["frontmatter"] += 1
                    except Exception as exc:
                        self.fail(f"{rel}:{line} markdown frontmatter: {exc}")
            elif lang in ("js", "javascript"):
                self.check_js_syntax(rel, line, body)

    def check_links(self, path: Path, text: str) -> None:
        rel = self.rel(path)
        # Strip fenced code blocks so code examples are not checked as Markdown links.
        prose = FENCE_RE.sub(lambda m: "\n" * m.group(0).count("\n"), text)
        for m in LINK_RE.finditer(prose):
            raw_target = m.group(1).strip("<>")
            if any(raw_target.startswith(prefix) for prefix in IGNORED_LINK_PREFIXES):
                continue
            target, _, fragment = raw_target.partition("#")
            resolved = (path.parent / target).resolve() if target else path
            line = prose[: m.start()].count("\n") + 1
            self.counts["links"] += 1
            if not resolved.exists():
                self.fail(f"{rel}:{line}: broken relative link '{raw_target}'")
            elif fragment and resolved.suffix == ".md" and resolved.is_relative_to(self.root):
                # Local links use plain Markdown headings. Ignore headings in report templates.
                body = prose
                if resolved != path:
                    body = FENCE_RE.sub("", resolved.read_text(encoding="utf-8"))
                anchors = {
                    re.sub(r"[^\w -]", "", title.strip().lower()).replace(" ", "-")
                    for title in HEADING_RE.findall(body)
                }
                if fragment not in anchors:
                    self.fail(f"{rel}:{line}: missing heading for '{raw_target}'")
                self.counts["anchors"] += 1

    def check_subagent_parity(self) -> None:
        skill_path = self.root / "repo-disclosure" / "SKILL.md"
        brief_path = self.root / "repo-disclosure" / "references" / "subagent-briefs.md"
        if not skill_path.is_file() or not brief_path.is_file():
            self.fail("missing repo-disclosure/SKILL.md or references/subagent-briefs.md")
            return

        skill_text = skill_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        brief_text = brief_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        brief_lines = {
            ln[2:] if ln.startswith("> ") else ln for ln in brief_text.splitlines()
        }

        # Data classes parity
        found_classes: list[str] = []
        for label in DATA_CLASS_LABELS:
            prefix = f"- **{label}**."
            matches = [ln for ln in skill_text.splitlines() if ln.startswith(prefix)]
            if len(matches) != 1:
                self.fail(
                    f"repo-disclosure/SKILL.md: expected 1 line starting with '{prefix}', found {len(matches)}"
                )
                continue
            found_classes.append(matches[0])
            if matches[0] not in brief_lines:
                self.fail(
                    f"data class out of sync in subagent-briefs.md: {matches[0][:60]}"
                )
            else:
                self.counts["parity_checks"] += 1

        # Reach bullets parity
        if "## Reach" not in skill_text:
            self.fail("repo-disclosure/SKILL.md: missing '## Reach' section")
            return
        reach_section = skill_text.split("## Reach", 1)[1].split("\n## ", 1)[0]
        reach_bullets = [ln for ln in reach_section.splitlines() if ln.startswith("- ")]
        if not reach_bullets:
            self.fail("repo-disclosure/SKILL.md: no bullet lines under '## Reach'")
            return
        for bullet in reach_bullets:
            if bullet not in brief_lines:
                self.fail(
                    f"reach bullet out of sync in subagent-briefs.md: {bullet[:60]}"
                )
            else:
                self.counts["parity_checks"] += 1

    def check_harness_verified_dates(self) -> None:
        refs_dir = self.root / "agent-permissions" / "references"
        if not refs_dir.is_dir():
            self.fail("missing agent-permissions/references/")
            return
        for path in sorted(refs_dir.glob("*.md")):
            if path.name in NON_HARNESS_REFERENCES:
                continue
            text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
            if VERIFIED_DATE_RE.search(text):
                self.counts["verified_headers"] += 1
            else:
                self.fail(
                    f"{self.rel(path)}: missing 'Verified against:' line with ISO date (YYYY-MM-DD)"
                )

    def run(self) -> int:
        for dirname in MAINTAINED_DIRS:
            skill = self.root / dirname
            if not (skill / "SKILL.md").is_file():
                self.fail(f"{dirname}/SKILL.md: missing skill")
            self.check_codex_policy(skill)

        files = iter_maintained_files(self.root)
        self.counts["files"] = len(files)

        for path in files:
            text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
            if path.name == "SKILL.md":
                self.check_skill_frontmatter(path, text)
            self.check_fenced_blocks(path, text)
            self.check_links(path, text)

        self.check_subagent_parity()
        self.check_harness_verified_dates()

        summary = ", ".join(f"{k}={self.counts[k]}" for k in sorted(self.counts))
        print(f"Validated ({summary}) | failures: {len(self.failures)}")
        return 1 if self.failures else 0


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else REPO_ROOT
    return Validator(root).run()


if __name__ == "__main__":
    raise SystemExit(main())
