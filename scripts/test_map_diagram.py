#!/usr/bin/env python3
"""Unit tests for skills/coding-principles/scripts/map-diagram.py."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "skills" / "coding-principles" / "scripts" / "map-diagram.py"
MAP_REF_PATH = REPO_ROOT / "skills" / "coding-principles" / "references" / "map.md"


def load_generator():
    spec = importlib.util.spec_from_file_location("map_diagram", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["map_diagram"] = module
    spec.loader.exec_module(module)
    return module


def extract_template_markdown() -> str:
    content = MAP_REF_PATH.read_text(encoding="utf-8")
    m = re.search(r"````markdown\n(.*?)\n````", content, flags=re.S)
    assert m is not None, "Could not locate markdown template block in map.md"
    return m.group(1) + "\n"


class HtmlInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: List[Tuple[str, Dict[str, str]]] = []
        self.script_tags: List[Dict[str, str]] = []
        self.event_attrs: List[Tuple[str, str]] = []
        self.text_chunks: List[str] = []
        self._in_json_script = False
        self.json_chunks: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        self.tags.append((tag.lower(), attr_map))
        if tag.lower() == "script":
            self.script_tags.append(attr_map)
            if attr_map.get("id") == "map-data":
                self._in_json_script = True
        for k in attr_map:
            if k.startswith("on"):
                self.event_attrs.append((tag.lower(), k))

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self._in_json_script:
            self._in_json_script = False

    def handle_data(self, data: str) -> None:
        if self._in_json_script:
            self.json_chunks.append(data)
        else:
            self.text_chunks.append(data)


class MapDiagramTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.gen = load_generator()
        cls.template_md = extract_template_markdown()

    def _run_cli(self, args: List[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            cwd=str(cwd or REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )

    def test_parses_template_example(self) -> None:
        parsed = self.gen.parse_markdown(self.template_md)
        self.assertEqual(parsed.title, "Architecture Map")
        self.assertEqual(parsed.warnings, [])
        by_name = {m.name: m for m in parsed.modules}
        self.assertEqual(list(by_name.keys()), ["Api", "Notifications", "Storage"])
        self.assertEqual(by_name["Api"].depends_on, ["Notifications"])
        self.assertEqual(by_name["Notifications"].depends_on, ["Storage"])
        self.assertEqual(by_name["Storage"].depends_on, [])
        self.assertIn("HTTP endpoints", by_name["Api"].owns)

        section_titles = [s.title for s in parsed.sections]
        self.assertEqual(
            section_titles,
            ["Extension points", "Patterns in use", "Shared helpers", "House style", "Known debt"],
        )
        ext = parsed.sections[0]
        self.assertTrue(any("NotificationSender" in r for r in ext.recipes))

        raw = self.template_md.encode("utf-8")
        page, _, edge_count = self.gen.render_html(raw, "docs/architecture/MAP.md", "skills/coding-principles/scripts/map-diagram.py")
        self.assertEqual(edge_count, 2)
        expected_sha = hashlib.sha256(raw).hexdigest()
        self.assertIn(f'<meta name="map-sha256" content="{expected_sha}">', page)
        self.assertIn(f"sha256 {expected_sha[:12]}", page)
        self.assertIn('aria-label="Api, depends on 1 modules, used by 0"', page)
        self.assertIn('aria-label="Notifications, depends on 1 modules, used by 1"', page)
        self.assertIn('aria-label="Storage, depends on 0 modules, used by 1"', page)

    def test_deterministic_output(self) -> None:
        raw = self.template_md.encode("utf-8")
        page1, _, _ = self.gen.render_html(raw, "docs/architecture/MAP.md", "map-diagram.py")
        page2, _, _ = self.gen.render_html(raw, "docs/architecture/MAP.md", "map-diagram.py")
        self.assertEqual(page1, page2)
        self.assertNotIn("\r", page1)
        self.assertTrue(page1.endswith("\n"))

    def _check_modes(self, root: Path, map_file: Path, expected: int, warning: str = "") -> None:

        def snapshot():
            return {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in map_file.parent.iterdir()}

        before = snapshot()
        for flags in ([], ["--strict"]):
            with self.subTest(flags=flags):
                result = self._run_cli([str(map_file.relative_to(root)), "--check", *flags], cwd=root)
                self.assertEqual(result.returncode, 1 if flags and warning else expected, result.stderr)
                if warning:
                    self.assertIn(warning, result.stderr)
                elif expected == 1:
                    self.assertIn("stale:", result.stderr)
                elif expected == 0:
                    self.assertEqual(result.stderr, "")
                self.assertEqual(snapshot(), before)

    def test_cli_write_and_check_and_missing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            map_dir = root / "docs" / "architecture"
            map_dir.mkdir(parents=True)
            map_file = map_dir / "MAP.md"
            out_file = map_dir / "MAP.html"
            self._check_modes(root, map_file, 2)
            map_file.write_text(self.template_md, encoding="utf-8")
            self.assertEqual(self._run_cli([map_file.name, "--strict"], cwd=map_dir).returncode, 2)
            self._check_modes(root, map_file, 1)

            res_missing_out = self._run_cli(["docs/architecture/MAP.md", "--check"], cwd=root)
            self.assertEqual(res_missing_out.returncode, 1)
            self.assertIn("stale:", res_missing_out.stderr)
            self.assertFalse(out_file.exists())

            res_write = self._run_cli(["docs/architecture/MAP.md"], cwd=root)
            self.assertEqual(res_write.returncode, 0, res_write.stderr)
            self.assertEqual(res_write.stdout.strip(), "wrote docs/architecture/MAP.html (3 modules, 2 dependencies)")
            self.assertTrue(out_file.is_file())
            first_bytes = out_file.read_bytes()

            self._check_modes(root, map_file, 0)
            res_check_ok = self._run_cli(["docs/architecture/MAP.md", "--check"], cwd=root)
            self.assertEqual(res_check_ok.returncode, 0, res_check_ok.stderr)

            map_file.write_text(self.template_md + "\n## Extra\n- Added item.\n", encoding="utf-8")
            self._check_modes(root, map_file, 1)
            res_check_stale = self._run_cli(["docs/architecture/MAP.md", "--check"], cwd=root)
            self.assertEqual(res_check_stale.returncode, 1)
            self.assertIn("stale: docs/architecture/MAP.html does not match docs/architecture/MAP.md", res_check_stale.stderr)
            self.assertEqual(out_file.read_bytes(), first_bytes)

            res_missing_map = self._run_cli(["does-not-exist/MAP.md"], cwd=root)
            self.assertEqual(res_missing_map.returncode, 2)
            self.assertTrue(res_missing_map.stderr.strip())

    def test_cycle_handled(self) -> None:
        md = (
            "# Cycle Map\n\n"
            "## Layers and dependency direction\n"
            "- Alpha: first service. Depends on: Beta.\n"
            "- Beta: second service. Depends on: Alpha, Gamma.\n"
            "- Gamma: leaf storage. Depends on: nothing.\n"
            "- Loop: self loop. Depends on: Loop.\n"
        )
        parsed = self.gen.parse_markdown(md)
        layout = self.gen.compute_layout(parsed.modules)
        self.assertTrue(layout.nodes["Alpha"].in_cycle)
        self.assertTrue(layout.nodes["Beta"].in_cycle)
        self.assertFalse(layout.nodes["Gamma"].in_cycle)
        self.assertTrue(layout.nodes["Loop"].in_cycle)

        back_edges = [(e.src, e.dst) for e in layout.edges if e.is_back]
        self.assertIn(("Beta", "Alpha"), back_edges)
        self.assertIn(("Loop", "Loop"), back_edges)

        page, _, _ = self.gen.render_html(md.encode("utf-8"), "MAP.md", "map-diagram.py")
        self.assertIn("edge-cycle", page)
        self.assertIn("node-cycle", page)
        self.assertIn("cycle-badge", page)

    def test_unlisted_dependency_becomes_external_with_warning(self) -> None:
        md = (
            "# External Test\n\n"
            "## Layers and dependency direction\n"
            "- Web: handles HTTP. Depends on: GhostDB.\n"
        )
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            map_file = root / "MAP.md"
            out_file = root / "MAP.html"
            map_file.write_text(md, encoding="utf-8")
            res = self._run_cli(["MAP.md", "-o", "MAP.html"], cwd=root)
            self.assertEqual(res.returncode, 0)
            self.assertIn("warning:", res.stderr.lower())
            self.assertIn("GhostDB", res.stderr)
            self._check_modes(root, map_file, 0, "warning: unlisted dependency")
            page = out_file.read_text(encoding="utf-8")
            self.assertIn("node-external", page)
            self.assertIn("GhostDB", page)

    def test_mermaid_vs_list_mismatch_warns(self) -> None:
        md = (
            "# Mismatch Map\n\n"
            "## Layers and dependency direction\n"
            "```mermaid\n"
            "flowchart TD\n"
            "    Api --> Storage\n"
            "```\n"
            "- Api: endpoints. Depends on: Worker.\n"
            "- Worker: jobs. Depends on: Storage.\n"
            "- Storage: db. Depends on: none.\n"
        )
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            map_file = root / "MAP.md"
            out_file = root / "MAP.html"
            map_file.write_text(md, encoding="utf-8")
            res = self._run_cli(["MAP.md", "-o", "MAP.html"], cwd=root)
            self.assertEqual(res.returncode, 0)
            self._check_modes(root, map_file, 0, "warning: mermaid diagram")
            self.assertIn('warning: mermaid diagram and "Depends on" list disagree:', res.stderr)
            self.assertTrue(out_file.is_file())
            page = out_file.read_text(encoding="utf-8")
            self.assertIn('data-src="Api" data-dst="Worker"', page)

    def test_no_modules_page_and_extra_sections(self) -> None:
        md = (
            "# Empty Modules Map\n\n"
            "## Layers and dependency direction\n"
            "No modules defined yet.\n\n"
            "## Deployment\n"
            "- Runs in containers.\n\n"
            "## Known debt\n"
            "- Needs split.\n\n"
            "## Messaging\n"
            "- Uses queue.\n"
        )
        page, parsed, edge_count = self.gen.render_html(md.encode("utf-8"), "MAP.md", "map-diagram.py")
        self.assertEqual(len(parsed.modules), 0)
        self.assertEqual(edge_count, 0)
        self.assertIn("No modules are listed", page)
        self.assertEqual([s.title for s in parsed.sections], ["Known debt", "Deployment", "Messaging"])
        idx_debt = page.index("<h2>Known debt</h2>")
        idx_dep = page.index("<h2>Deployment</h2>")
        idx_msg = page.index("<h2>Messaging</h2>")
        self.assertLess(idx_debt, idx_dep)
        self.assertLess(idx_dep, idx_msg)

    def test_html_and_script_injection_escaped(self) -> None:
        evil_img = "<img src=x onerror=alert(1)>"
        evil_script = "</script><script>alert(2)</script>"
        md = (
            f"# {evil_img}\n\n"
            "## Layers and dependency direction\n"
            f"- {evil_img}: owns {evil_script} & \u2028\u2029. Depends on: {evil_script}.\n"
            f"- {evil_script}: leaf. Depends on: -.\n\n"
            "## Known debt\n"
            f"- {evil_img} is untrusted.\n"
        )
        page, _, _ = self.gen.render_html(md.encode("utf-8"), "MAP.md", "map-diagram.py")
        self.assertNotIn("onerror=", page)
        self.assertNotIn("<img", page)
        self.assertNotIn("\u2028", page)
        self.assertNotIn("\u2029", page)
        self.assertEqual(page.lower().count("<script"), 2)

        inspector = HtmlInspector()
        inspector.feed(page)
        self.assertEqual(len(inspector.script_tags), 2)
        self.assertEqual(inspector.event_attrs, [])
        self.assertIn(evil_img, "".join(inspector.text_chunks))

        raw_json = "".join(inspector.json_chunks)
        for seq in ("\\u003c", "\\u003e", "\\u0026", "\\u2028", "\\u2029"):
            self.assertIn(seq, raw_json)
        payload = json.loads(raw_json)
        self.assertIn(evil_img, payload["modules"])
        self.assertIn(evil_script, payload["modules"])

    def test_no_http_urls_or_absolute_paths_or_username(self) -> None:
        raw = self.template_md.encode("utf-8")
        page, _, _ = self.gen.render_html(
            raw,
            self.gen.display_path("/tmp/nonexistent-dir/MAP.md"),
            self.gen.display_path(str(SCRIPT_PATH)),
        )
        self.assertNotIn("http://", page.lower())
        self.assertNotIn("https://", page.lower())
        self.assertIn(
            '<meta http-equiv="Content-Security-Policy" '
            "content=\"default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:\">",
            page,
        )
        self.assertNotIn(str(REPO_ROOT), page)
        user = os.environ.get("USER") or os.environ.get("USERNAME") or ""
        if user and len(user) >= 3:
            self.assertNotIn(user, page)

    def test_layout_puts_dependency_below_dependent(self) -> None:
        md = (
            "# Layered Map\n\n"
            "## Layers and dependency direction\n"
            "* `web/api`: routes. Depends on: `core.service`, `auth-lib`\n"
            "* `core.service`: domain logic. Depends on: `data/store`\n"
            "* `auth-lib`: token checks. Depends on: `data/store`\n"
            "* `data/store`: persistence. Depends on: nothing\n"
            "* standalone tool: helper cli. Depends on: none\n"
        )
        parsed = self.gen.parse_markdown(md)
        layout = self.gen.compute_layout(parsed.modules)
        for mod in parsed.modules:
            for dep in mod.depends_on:
                self.assertLess(
                    layout.nodes[mod.name].y,
                    layout.nodes[dep].y,
                    f"{mod.name} should sit above {dep}",
                )
        max_y = max(n.y for n in layout.nodes.values())
        self.assertEqual(layout.nodes["data/store"].y, max_y)
        self.assertEqual(layout.nodes["standalone tool"].y, max_y)

    def test_performance_60_chain_and_wide_fanout(self) -> None:
        chain_lines = ["# Chain 60", "", "## Layers and dependency direction"]
        for i in range(60):
            dep = f"Mod{i + 1:02d}" if i < 59 else "nothing"
            chain_lines.append(f"- Mod{i:02d}: stage {i}. Depends on: {dep}.")
        chain_md = "\n".join(chain_lines) + "\n"

        t0 = time.monotonic()
        chain_html, chain_parsed, chain_edges = self.gen.render_html(chain_md.encode("utf-8"), "MAP.md", "map-diagram.py")
        chain_dt = time.monotonic() - t0
        self.assertLess(chain_dt, 2.0)
        self.assertEqual(len(chain_parsed.modules), 60)
        self.assertEqual(chain_edges, 59)
        self.assertIn("Mod59", chain_html)
        chain_layout = self.gen.compute_layout(chain_parsed.modules)
        for i in range(59):
            self.assertLess(chain_layout.nodes[f"Mod{i:02d}"].y, chain_layout.nodes[f"Mod{i + 1:02d}"].y)

        fanout_lines = ["# Fanout 60", "", "## Layers and dependency direction"]
        leaves = [f"Leaf{i:02d}" for i in range(59)]
        fanout_lines.append(f"- Hub: coordinates all. Depends on: {', '.join(leaves)}.")
        for leaf in leaves:
            fanout_lines.append(f"- {leaf}: worker. Depends on: nothing.")
        fanout_md = "\n".join(fanout_lines) + "\n"

        t1 = time.monotonic()
        fanout_html, fanout_parsed, fanout_edges = self.gen.render_html(fanout_md.encode("utf-8"), "MAP.md", "map-diagram.py")
        fanout_dt = time.monotonic() - t1
        self.assertLess(fanout_dt, 2.0)
        self.assertEqual(len(fanout_parsed.modules), 60)
        self.assertEqual(fanout_edges, 59)
        self.assertIn("Leaf58", fanout_html)


if __name__ == "__main__":
    unittest.main()
