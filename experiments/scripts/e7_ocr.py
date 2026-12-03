"""E7: OCR fallback check (image-only PDFs, CER, clause production).

Phase "build":   build image-only PDFs from 3 plain-text contracts.
                 The brief specifies soffice --convert-to pdf then PyMuPDF
                 rasterise; LibreOffice is NOT installed on this machine
                 (recorded deviation: PyMuPDF generates the intermediate
                 text PDF instead). Pages are rasterised to PNG at 200 DPI
                 and re-embedded into a fresh PDF with no text layer.
                 OCR text for CER is obtained via pytesseract (same engine
                 the pipeline uses). CER = levenshtein / len(source).
Phase "analyse": run analyse_path over the image-only PDFs and record
                 whether clauses were produced. Run once with
                 ENABLE_OCR_FALLBACK=true and once with =false.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

SOURCES = [
    "data/fake_contracts/nda/nda_contract_01.txt",
    "data/fake_contracts/nda/nda_contract_02.txt",
    "data/fake_contracts/nda/nda_contract_03.txt",
]
OUT_DIR = Path("experiments/results/raw/e7_pdfs")


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[-1]


def build() -> None:
    import textwrap

    import fitz
    import pytesseract
    from PIL import Image

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for src in SOURCES:
        text = Path(src).read_text(encoding="utf-8")
        name = Path(src).stem

        # intermediate text PDF (LibreOffice substitute - recorded deviation);
        # rendered line by line because insert_textbox renders nothing on overflow
        doc = fitz.open()
        page = doc.new_page(width=595, height=842)
        y = 50.0
        for para in text.splitlines():
            wrapped = textwrap.wrap(para, width=100) or [""]
            for line in wrapped:
                if y > 800:
                    page = doc.new_page(width=595, height=842)
                    y = 50.0
                page.insert_text((40, y), line, fontsize=9, fontname="helv")
                y += 12.5

        # image-only PDF: fresh doc embedding only the rasters
        img_doc = fitz.open()
        ocr_parts = []
        for page in doc:
            pix = page.get_pixmap(dpi=200)
            img_page = img_doc.new_page(width=595, height=842)
            img_page.insert_image(fitz.Rect(40, 40, 555, 802), pixmap=pix)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            ocr_parts.append(pytesseract.image_to_string(img))
        pdf_path = OUT_DIR / f"{name}_image_only.pdf"
        img_doc.save(pdf_path)
        img_doc.close()
        n_pages = doc.page_count
        doc.close()

        ocr_text = "\n".join(ocr_parts)
        dist = levenshtein(text, ocr_text)
        cer = dist / len(text) if text else math.nan
        src_norm = " ".join(text.split())
        dist_norm = levenshtein(src_norm, " ".join(ocr_text.split()))
        cer_norm = dist_norm / len(src_norm)
        rec = {
            "file": Path(src).name,
            "pdf": str(pdf_path),
            "source_chars": len(text),
            "ocr_chars": len(ocr_text),
            "levenshtein": dist,
            "cer": round(cer, 3),
            "cer_whitespace_normalized": round(cer_norm, 3),
            "pages": n_pages,
        }
        results.append(rec)
        print(json.dumps(rec), flush=True)

    Path("experiments/results/e7_cer.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 4))
    names = [r["file"] for r in results]
    ax.bar(names, [r["cer"] for r in results], color="#c44e52", label="CER (raw)")
    ax.bar(names, [r["cer_whitespace_normalized"] for r in results], color="#4c72b0",
           alpha=0.7, label="CER (whitespace-normalised, secondary)")
    ax.set_ylabel("character error rate")
    ax.set_title("E7: OCR character error rate on image-only PDFs (n=3)")
    ax.legend()
    fig.tight_layout()
    fig.savefig("experiments/results/charts/e7_ocr_cer.png", dpi=120)
    print("BUILD_DONE")


def analyse() -> None:
    from app.services.analyzer import analyse_path

    out = []
    for pdf in sorted(OUT_DIR.glob("*_image_only.pdf")):
        rec = {"file": pdf.name}
        try:
            res = analyse_path(pdf, contract_id=f"e7_{pdf.stem}")
            rec["produced_clauses"] = "yes" if len(res.clauses) > 0 else "no"
            rec["clause_count"] = len(res.clauses)
            rec["chars_in_clauses"] = sum(len(c.text or "") for c in res.clauses)
        except Exception as exc:
            rec["produced_clauses"] = "no"
            rec["error"] = f"{type(exc).__name__}: {exc}"
        out.append(rec)
        print(json.dumps(rec), flush=True)
    Path(f"experiments/results/raw/e7_analyse_{ARGS.ocr}.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("ANALYSE_DONE")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", choices=["build", "analyse"], required=True)
    ap.add_argument("--ocr", choices=["on", "off"], default="on")
    ARGS = ap.parse_args()
    if ARGS.phase == "build":
        build()
    else:
        analyse()
