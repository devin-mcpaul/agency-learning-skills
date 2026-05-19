#!/usr/bin/env python3
"""Publish a distilled course from knowledge-base/<slug>/ into a ClickUp doc.

Usage:
  python3 publish.py --kb <slug> --doc <clickup-doc-url> [--root-page <page_id>] [--dry-run]

Reads AGENCY_CLICKUP_API_KEY from environment. Auto-discovers KB layout.
Idempotent: re-running skips pages with matching names under the same root.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

import requests

sys.path.insert(0, str(Path(__file__).parent))
from lib.md_normalize import normalize  # noqa: E402

KB_ROOT = Path(os.environ.get("AGENCY_KB_ROOT", str(Path(__file__).resolve().parents[2] / "knowledge-base")))
API_BASE = "https://api.clickup.com/api/v3/workspaces/{ws}/docs/{doc}/pages"


# ---------- ClickUp client ----------

class ClickUp:
    def __init__(self, token: str, workspace: str, doc: str, dry_run: bool = False):
        self.token = token
        self.workspace = workspace
        self.doc = doc
        self.dry_run = dry_run
        self.base = API_BASE.format(ws=workspace, doc=doc)
        self.hdr = {"Authorization": token, "Content-Type": "application/json"}

    def list_pages(self) -> list[dict]:
        r = requests.get(f"{self.base}?max_page_depth=-1", headers=self.hdr)
        r.raise_for_status()
        data = r.json()
        return data if isinstance(data, list) else data.get("pages", [])

    def get_page(self, page_id: str) -> dict:
        r = requests.get(f"{self.base}/{page_id}", headers=self.hdr)
        r.raise_for_status()
        return r.json()

    def create(self, name: str, content: str, parent_id: str, sub_title: str = "") -> str:
        if self.dry_run:
            print(f"  [dry-run] create {name!r} under {parent_id} ({len(content)} chars)")
            return "DRY"
        body = {
            "name": name,
            "content": content,
            "content_format": "text/md",
            "parent_page_id": parent_id,
        }
        if sub_title:
            body["sub_title"] = sub_title
        for attempt in range(3):
            r = requests.post(self.base, headers=self.hdr, json=body)
            if r.status_code in (200, 201):
                pid = r.json().get("id")
                print(f"  ✓ {name[:60]} → {pid}")
                time.sleep(0.4)
                return pid
            print(f"  ⚠ {name[:60]} → {r.status_code} {r.text[:200]}")
            time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"Create failed after 3 tries: {name}")

    def update(self, page_id: str, **fields) -> None:
        if self.dry_run:
            print(f"  [dry-run] update {page_id}: {fields}")
            return
        r = requests.put(f"{self.base}/{page_id}", headers=self.hdr, json=fields)
        r.raise_for_status()


# ---------- KB discovery ----------

@dataclass
class PageSpec:
    name: str
    content: str
    sub_title: str = ""
    children: list["PageSpec"] = field(default_factory=list)


CHAPTER_RE = re.compile(r"^## Chapter\b", re.MULTILINE)
SKIP_FILES = {"distillation-haiku.md", "distillation-kimi.md", "distillation-sonnet.md"}


def slice_chapters(master_md: str) -> list[tuple[str, str]]:
    """Split a master note by `^## Chapter` headings. Returns [(title, content), ...]."""
    lines = master_md.split("\n")
    starts = [i for i, l in enumerate(lines) if CHAPTER_RE.match(l)]
    if not starts:
        return [("Field Guide", master_md)]
    intro = "\n".join(lines[: starts[0]]).strip()
    out: list[tuple[str, str]] = []
    if intro:
        out.append(("Intro", intro))
    starts.append(len(lines))
    for idx in range(len(starts) - 1):
        chunk = lines[starts[idx]: starts[idx + 1]]
        title = chunk[0].lstrip("# ").strip()
        out.append((title, "\n".join(chunk).strip()))
    # Also catch trailing appendix (level-2 heading not starting with "Chapter") inside the last chunk?
    return out


def discover(kb: Path) -> list[PageSpec]:
    """Walk the KB folder and return a tree of PageSpecs to create."""
    if not kb.exists():
        raise SystemExit(f"KB folder not found: {kb}")
    specs: list[PageSpec] = []

    briefing = (kb / "_briefing.md").read_text() if (kb / "_briefing.md").exists() else ""

    # 1) Master note → Field Guide with chapter sub-pages
    master_candidates = list(kb.glob("book-build/final/*master*.md"))
    if master_candidates:
        master = master_candidates[0].read_text()
        chapters = slice_chapters(master)
        intro_chunk = ""
        children = []
        for title, body in chapters:
            if title == "Intro":
                intro_chunk = body
                continue
            children.append(PageSpec(name=title, content=normalize(body)))
        fg_content = (intro_chunk + ("\n\n---\n\n## About\n\n" + briefing if briefing else "")).strip()
        specs.append(PageSpec(
            name="📖 00 — Field Guide",
            content=normalize(fg_content) if fg_content else "_See chapter sub-pages._",
            sub_title="Narrative read-through of the course",
            children=children,
        ))
    elif briefing:
        specs.append(PageSpec(
            name="📘 00 — Briefing",
            content=normalize(briefing),
            sub_title="Course briefing / shared context",
        ))

    # 2) skill-manifest → How to Apply
    sm = kb / "skill-manifest.md"
    if sm.exists():
        specs.append(PageSpec(
            name="🎯 00b — How to Apply (Skills)",
            content=normalize(sm.read_text()),
            sub_title="Pipeline + every skill with triggers, inputs, outputs — the action layer",
        ))

    # 3) final-methodology → Cross-Module Synthesis
    fm = kb / "final-methodology.md"
    if fm.exists():
        specs.append(PageSpec(
            name="🧭 00c — Cross-Module Methodology Synthesis",
            content=normalize(fm.read_text()),
            sub_title="How the modules fit into one coherent system",
        ))

    # 4a) module-synthesis/ + distillations/<slug>/ → richer module layout
    #     (produced by the course-intake → distillation pipeline)
    synth_dir = kb / "module-synthesis"
    dist_dir = kb / "distillations"
    if synth_dir.is_dir() and dist_dir.is_dir():
        synth_files = list(synth_dir.glob("*.md"))
        order = [
            "pre-training-library",
            "mim-week-1", "mim-week-2", "mim-week-3", "mim-week-4", "mim-week-5",
            "sales-masterclass", "tiktok-ads-playbook",
            "mastermind-2024", "mastermind-2025",
            "sops", "other",
        ]
        def sort_key(p: Path) -> tuple[int, str]:
            slug = p.stem
            return (order.index(slug) if slug in order else 999, slug)
        for synth in sorted(synth_files, key=sort_key):
            slug = synth.stem
            title = slug.replace("-", " ").title().replace("Mim", "MIM").replace("Sops", "SOPs").replace("Tiktok", "TikTok").replace("Pre Training", "Pre-Training")
            children: list[PageSpec] = []
            for lens in ("strategy", "execution", "reference"):
                lens_file = dist_dir / slug / f"{lens}.md"
                if lens_file.exists():
                    children.append(PageSpec(
                        name=f"{title} · {lens.title()}",
                        content=normalize(lens_file.read_text()),
                        sub_title=f"{lens.title()} lens distillation",
                    ))
            specs.append(PageSpec(
                name=title,
                content=normalize(synth.read_text()),
                sub_title="Module synthesis (cross-lens)",
                children=children,
            ))
        return specs

    # 4) modules/ → module pages with reference children
    mod_dir = kb / "modules"
    if mod_dir.is_dir():
        # Flat layout: modules/<NN>-<slug>-methodology.md + matching -reference.md
        meth_files = sorted(mod_dir.glob("*-methodology.md"))
        for meth in meth_files:
            stem = meth.name.replace("-methodology.md", "")
            ref = mod_dir / f"{stem}-reference.md"
            m = re.match(r"^(\d+)-(.+)$", stem)
            if m:
                num, slug = m.groups()
                title = f"{num} — " + slug.replace("-", " ").title()
            else:
                title = stem.replace("-", " ").title()
            children = []
            if ref.exists():
                children.append(PageSpec(
                    name=f"{title} · Reference",
                    content=normalize(ref.read_text()),
                    sub_title="Glossary + indexed examples for AI lookup",
                ))
            specs.append(PageSpec(
                name=title,
                content=normalize(meth.read_text()),
                sub_title=f"Module {num if m else ''} methodology".strip(),
                children=children,
            ))
        # Subfolder layout: modules/<NN>-<slug>/methodology.md + reference.md
        # Special case: casebook with calls/ subfolder
        for sub in sorted(mod_dir.iterdir()):
            if not sub.is_dir():
                continue
            meth = sub / "methodology.md"
            ref = sub / "reference.md"
            overview = sub / "_overview.md"
            mistakes = sub / "common-student-mistakes.md"
            calls_dir = sub / "calls"
            stem = sub.name
            m = re.match(r"^(\d+)-(.+)$", stem)
            if m:
                num, slug = m.groups()
                title = f"{num} — " + slug.replace("-", " ").title()
            else:
                title = stem.replace("-", " ").title()
            children: list[PageSpec] = []
            parent_content = ""
            parent_subtitle = ""
            if meth.exists():
                parent_content = normalize(meth.read_text())
                parent_subtitle = f"Module {num if m else ''} methodology".strip()
                if ref.exists():
                    children.append(PageSpec(
                        name=f"{title} · Reference",
                        content=normalize(ref.read_text()),
                        sub_title="Glossary + indexed examples for AI lookup",
                    ))
            elif overview.exists():
                # Casebook: _overview.md is the parent page
                parent_content = normalize(overview.read_text())
                parent_subtitle = "Coaching casebook overview + call index"
                if mistakes.exists():
                    children.append(PageSpec(
                        name=f"{title} · Common Student Mistakes",
                        content=normalize(mistakes.read_text()),
                        sub_title="Cross-cutting patterns from all calls",
                    ))
                if calls_dir.is_dir():
                    for call in sorted(calls_dir.glob("*.md")):
                        call_title = call.stem.replace("-", " ").title()
                        children.append(PageSpec(
                            name=call_title,
                            content=normalize(call.read_text()),
                            sub_title="Coaching call",
                        ))
            else:
                continue
            specs.append(PageSpec(
                name=title,
                content=parent_content,
                sub_title=parent_subtitle,
                children=children,
            ))
    else:
        # 5) Flat top-level *.md → one page per file
        flat = sorted(p for p in kb.glob("*.md") if p.name not in SKIP_FILES
                      and p.name not in {"_briefing.md", "skill-manifest.md", "final-methodology.md"})
        for p in flat:
            title = p.stem.replace("-", " ").title()
            specs.append(PageSpec(
                name=title,
                content=normalize(p.read_text()),
                sub_title=f"From {p.name}",
            ))

    # 6) sections/<NN>-<slug>/ → section parent + child page per .md
    sec_dir = kb / "sections"
    if sec_dir.is_dir():
        section_emoji = {
            "workbooks": "📋",
            "hiring": "👥",
            "team-building": "🏗️",
            "team": "🏗️",
            "agent-briefs": "🤖",
        }
        for sub in sorted(sec_dir.iterdir()):
            if not sub.is_dir():
                continue
            stem = sub.name
            m = re.match(r"^(\d+)-(.+)$", stem)
            if m:
                num, slug = m.groups()
                emoji = section_emoji.get(slug, "📚")
                title = f"{emoji} {num} — " + slug.replace("-", " ").title()
            else:
                title = stem.replace("-", " ").title()
            index_md = sub / "_index.md"
            parent_content = normalize(index_md.read_text()) if index_md.exists() else "_See child pages._"
            children: list[PageSpec] = []
            page_files = sorted(p for p in sub.glob("*.md") if p.name != "_index.md")
            for p in page_files:
                child_title = p.stem.replace("-", " ").title()
                children.append(PageSpec(
                    name=child_title,
                    content=normalize(p.read_text()),
                    sub_title=f"From {p.name}",
                ))
            specs.append(PageSpec(
                name=title,
                content=parent_content,
                sub_title=f"Section: {slug.replace('-', ' ')}".strip(),
                children=children,
            ))

    return specs


# ---------- Plan execution ----------

def execute(client: ClickUp, root_page: str, specs: list[PageSpec]) -> None:
    existing = {p["name"]: p for p in client.list_pages() if not client.dry_run} if not client.dry_run else {}
    # Top-level children of root
    if not client.dry_run:
        root_kids = next(
            (p.get("pages", []) for p in (existing.values() if isinstance(existing, dict) else [])
             if p["id"] == root_page),
            [],
        )
        existing_top = {k["name"]: k for k in root_kids}
    else:
        existing_top = {}

    for spec in specs:
        if spec.name in existing_top:
            parent_id = existing_top[spec.name]["id"]
            print(f"  · {spec.name} (exists, reusing {parent_id})")
        else:
            parent_id = client.create(spec.name, spec.content, root_page, spec.sub_title)
        existing_children = {c["name"]: c["id"] for c in existing_top.get(spec.name, {}).get("pages", [])}
        for child in spec.children:
            if child.name in existing_children:
                print(f"    · {child.name} (exists)")
                continue
            client.create(child.name, child.content, parent_id, child.sub_title)


def verify(client: ClickUp, root_page: str) -> None:
    """Catch orphaned/auto-archived pages from this run and reparent them.

    Skips any top-level doc page that isn't the configured root — those are
    sibling course parents, not orphans from this run.
    """
    if client.dry_run:
        return
    all_pages = client.list_pages()

    # Build set of valid top-level page ids (other course parents are NOT orphans).
    top_level_ids = {n["id"] for n in all_pages}
    for node in all_pages:
        meta = client.get_page(node["id"])
        if meta.get("archived"):
            continue
        if meta.get("parent_page_id") is None:
            # Top-level page in the doc — never reparent these (they're either
            # the doc root itself or sibling course parents).
            continue
        # Pages deeper than top level with no parent shouldn't really happen,
        # but if they do, only reparent if they belong to this course's tree.
        if node["id"] not in top_level_ids and node["id"] != root_page:
            print(f"  ⚙ orphan detected: {meta['name']} → reparenting to {root_page}")
            try:
                client.update(node["id"], parent_page_id=root_page)
            except Exception as e:
                print(f"    ⚠ reparent failed: {e}")


# ---------- CLI ----------

def parse_doc_url(url: str) -> tuple[str, str]:
    """`https://app.clickup.com/<ws>/docs/<doc>` → (ws, doc)."""
    parts = urlparse(url).path.strip("/").split("/")
    if len(parts) < 3 or parts[1] != "docs":
        raise SystemExit(f"Cannot parse doc URL: {url}")
    return parts[0], parts[2]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kb", required=True, help="Course slug under knowledge-base/")
    ap.add_argument("--doc", required=True, help="ClickUp doc URL")
    ap.add_argument("--root-page", help="Root page ID under doc (defaults to first page in doc)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    token = os.environ.get("AGENCY_CLICKUP_API_KEY")
    if not token:
        raise SystemExit("Set AGENCY_CLICKUP_API_KEY in env (e.g. source .env)")

    ws, doc = parse_doc_url(args.doc)
    kb = KB_ROOT / args.kb
    client = ClickUp(token, ws, doc, dry_run=args.dry_run)

    print(f"→ Discovering layout in {kb}")
    specs = discover(kb)
    print(f"  Found {len(specs)} top-level pages, {sum(len(s.children) for s in specs)} children")
    for s in specs:
        print(f"    • {s.name}" + (f"  ({len(s.children)} children)" if s.children else ""))

    if args.dry_run:
        print("\n(dry-run — no pages created)")
        return

    if not args.root_page:
        pages = client.list_pages()
        if not pages:
            raise SystemExit("Doc has no root page; create one in ClickUp first.")
        args.root_page = pages[0]["id"]
        print(f"→ Using root page {pages[0]['name']} ({args.root_page})")

    print("\n→ Creating pages")
    execute(client, args.root_page, specs)
    print("\n→ Verifying tree")
    verify(client, args.root_page)
    print(f"\n✅ Done. {args.doc}")


if __name__ == "__main__":
    main()
