"""Compile docs/whitepaper.typ into docs/Diffgolf_Proposal_Shenzhen.pdf using Typst."""

from __future__ import annotations

from pathlib import Path

import typst

ROOT = Path(__file__).resolve().parent
TYP_SRC = ROOT / "whitepaper.typ"
OUT_PDF = ROOT / "Diffgolf_Proposal_Shenzhen.pdf"


def main() -> None:
    pdf_bytes = typst.compile(str(TYP_SRC), root=str(ROOT.parent))
    OUT_PDF.write_bytes(pdf_bytes)
    print(f"Compiled {OUT_PDF} ({len(pdf_bytes):,} bytes)")


if __name__ == "__main__":
    main()
