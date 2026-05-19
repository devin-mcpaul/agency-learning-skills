"""Normalize markdown so ClickUp's strict parser accepts it.

ClickUp rejects markdown tables with mismatched column counts (HTTP 400).
This module fixes the common breakage patterns produced by upstream LLM
distillation:
  - Multi-line cell content that wraps onto subsequent lines (no leading `|`)
  - Rows with too few cells (LLM truncation)
  - Rows with stray `|` characters from embedded content
"""
import re


def normalize(md: str) -> str:
    lines = md.split("\n")
    out: list[str] = []
    in_table = False
    expected_cols = 0
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        # Detect table header: line starts with `|`, next line is `|---|...`
        if (
            not in_table
            and stripped.startswith("|")
            and i + 1 < len(lines)
            and re.match(r"^\s*\|[\s\-:|]+\|\s*$", lines[i + 1])
        ):
            in_table = True
            expected_cols = stripped.count("|") - 1
            out.append(line)
            i += 1
            continue
        if in_table:
            if stripped.startswith("|"):
                inner = stripped.strip("|")
                cells = inner.split("|")
                if len(cells) < expected_cols:
                    cells += [""] * (expected_cols - len(cells))
                elif len(cells) > expected_cols:
                    cells = cells[: expected_cols - 1] + [
                        "  ".join(cells[expected_cols - 1 :])
                    ]
                out.append("| " + " | ".join(c.strip() for c in cells) + " |")
                i += 1
                continue
            if stripped == "":
                in_table = False
                out.append(line)
                i += 1
                continue
            # Continuation line — merge into previous row's last cell.
            if out and out[-1].strip().startswith("|"):
                last = out[-1].rstrip()
                if last.endswith("|"):
                    last = last[:-1].rstrip()
                safe = stripped.replace("|", "\\|")
                out[-1] = last + " " + safe + " |"
            i += 1
            continue
        out.append(line)
        i += 1
    return "\n".join(out)
