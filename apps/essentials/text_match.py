from __future__ import annotations
import re
from typing import Iterable

def normalize_text(s: str) -> str:
    """
    Text Normalization for matching:
    - lowercase
    - remove interfering symbols
    - clean up whitespace
    """
    s = (s or "").lower()
    s = s.replace("&", " dan ")
    s = re.sub(r"[^a-z0-9\s\-]", " ", s)  # keep alnum, space, dash
    s = re.sub(r"\s+", " ", s).strip()
    return s

def contains_any(text: str, keywords: Iterable[str]) -> bool:
    t = normalize_text(text)
    for kw in keywords:
        if not kw:
            continue
        if normalize_text(kw) in t:
            return True
    return False

def count_hits(text: str, keywords: Iterable[str]) -> int:
    t = normalize_text(text)
    hits = 0
    for kw in keywords:
        k = normalize_text(kw)
        if k and k in t:
            hits += 1
    return hits