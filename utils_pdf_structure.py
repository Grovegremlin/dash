# ---------------------------------------------
# utils_pdf_structure.py  (new helper module)
# ---------------------------------------------
import re
from collections import defaultdict
import pdfplumber
import io

# Improved regex to handle Title-Case, punctuation, and numbering
SECTION_HEAD_RE = re.compile(r"""
^\s*
(?:                                      # either:
  [A-Z][A-Z\s]{3,80}                     # ALL CAPS block
 |
  (?:\d+\s*[\.\)]\s*)?                   # optional numbered prefix: "2." or "2)"
  [A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,8}     # Title Case words (<=9 words)
)
\s*[:\-\u2013\u2014.,;!?]*\s*$           # optional whitespace, punctuation, whitespace
""", re.X)

TARGET_SECTIONS  = {"RESULTS", "DISCUSSION", "CONCLUSION"}   # tweak as needed
CAPTION_RE       = re.compile(r"^(figure|table)\s+\d+", re.I)

# Canonical mapping for section normalization
CANON_MAP = {
    "RESULTS": "RESULTS",
    "PATIENTS": "RESULTS",
    "SAFETY OUTCOMES": "RESULTS",
    "EFFICACY OUTCOMES": "RESULTS",
    "SAFETY": "RESULTS",
    "EFFICACY": "RESULTS",
    "OUTCOMES": "RESULTS",
    "FINDINGS": "RESULTS",
    "DISCUSSION": "DISCUSSION",
    "CONCLUSIONS": "CONCLUSION",
    "CONCLUSION": "CONCLUSION",
    "SUMMARY": "CONCLUSION",
    "INTERPRETATION": "DISCUSSION"
}

def normalize_heading(h: str) -> str:
    """Normalize heading to canonical section name"""
    key = re.sub(r"[^A-Za-z ]", "", h).upper().strip()
    
    # Exact match first
    if key in CANON_MAP: 
        return CANON_MAP[key]
    
    # Fuzzy matching for common variants
    if "RESULT" in key: 
        return "RESULTS"
    if "DISCUSS" in key: 
        return "DISCUSSION"
    if "CONCLUSION" in key or "SUMMARY" in key: 
        return "CONCLUSION"
    if "PATIENT" in key or "SAFETY" in key or "EFFICACY" in key or "OUTCOME" in key:
        return "RESULTS"
    
    return key  # leave as-is (may be METHODS, INTRODUCTION, etc.)

def extract_structured_sentences(pdf_bytes: bytes):
    """
    Returns a list of dicts:
        {
          "sentence": str,
          "page": int,
          "section": str,    # INTRO, METHODS, RESULTS, ...
          "y0": float,       # baseline Y‑coord on the page
          "size": float      # average font size for the line
        }
    """
    rows = []
    all_sizes = []  # Collect all font sizes for percentile calculation
    
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for pnum, page in enumerate(pdf.pages, start=1):
            words = page.extract_words(x_tolerance=1.5, keep_blank_chars=True, extra_attrs=["size", "fontname"])
            # pdfplumber gives you one word per item; stitch back by line_id
            by_line = defaultdict(list)
            for w in words:
                by_line[w["top"]].append(w)
                all_sizes.append(w.get("size", 12))  # default size if missing
            
            # Sort lines top‑to‑bottom
            for top in sorted(by_line.keys()):
                ws = sorted(by_line[top], key=lambda x: x["x0"])
                line_text = " ".join(w["text"] for w in ws).strip()
                
                # Calculate average font size for the line
                sizes = [w.get("size", 12) for w in ws]
                avg_size = sum(sizes) / len(sizes) if sizes else 12
                
                # Check if any words are bold (heuristic: contains "Bold" in fontname)
                is_bold = any("bold" in w.get("fontname", "").lower() for w in ws)
                
                rows.append({
                    "page": pnum, 
                    "y0": top, 
                    "text": line_text, 
                    "size": avg_size,
                    "is_bold": is_bold
                })

    # Calculate size threshold for heading detection (90th percentile)
    size_p90 = 0
    if all_sizes:
        sorted_sizes = sorted(all_sizes)
        idx = int(0.9 * len(sorted_sizes))
        size_p90 = sorted_sizes[min(idx, len(sorted_sizes) - 1)]

    # Pass 2 – assign sections and tag captions
    current_sec = "UNKNOWN"
    captions_y = []          # (page, y) of every Table/Figure caption
    
    for r in rows:
        txt = r["text"]
        is_caption = CAPTION_RE.match(txt)
        
        # Improved heading detection: regex OR font size + short line + bold
        is_heading_regex = SECTION_HEAD_RE.match(txt)
        is_heading_font = (
            r["size"] >= size_p90 and 
            len(txt.split()) <= 12 and
            r["is_bold"] and
            len(txt.strip()) > 0
        )
        
        if is_heading_regex or is_heading_font:
            current_sec = normalize_heading(txt)
        elif is_caption:
            captions_y.append((r["page"], r["y0"]))
        
        r["section"] = current_sec

    # Pass 3 – explode into sentences with improved sentence splitting
    sentences = []
    for r in rows:
        # Improved sentence splitting to avoid breaking on abbreviations
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", r["text"]):
            if sent.strip():
                sentences.append({**r, "sentence": sent.strip()})

    # Pass 4 – flag proximity to captions (±25 pt vertically on same page)
    for s in sentences:
        near = any(
            s["page"] == pg and abs(s["y0"] - y) <= 25
            for pg, y in captions_y
        )
        s["near_caption"] = near
    
    return sentences
