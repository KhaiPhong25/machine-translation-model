from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Sequence

import pandas as pd


# Boundary-sensitive extractor for source-audit-compatible raw numbers.
# Digit-aware boundaries prevent partial tails (the 0 in IC50) from matching.
LEGACY_NUMBER_RE = re.compile(
    r"""
    (?<![a-zA-ZÀ-ỹ\d])-?(?:
        \d{1,3}(?:[.,]\s*\d{3})*(?:[.,]\s*\d+)?
        |\d+[.,]\s*\d+
        |\d+
    )(?:\s*[×x]\s*10\s*\^\s*\d+)?(?:\s*%)?(?![a-zA-ZÀ-ỹ\d])
    """,
    re.VERBOSE,
)

ALNUM_BOUNDARY_RE = re.compile(r"(?<=[^\W\d_])(?=\d)|(?<=\d)(?=[^\W\d_])", re.UNICODE)
RANGE_MINUS_RE = re.compile(r"(?<=\d)\s*[-‐‑‒–—]\s*(?=\d)")

MONTHS = {
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3,
    "april": 4, "apr": 4, "may": 5, "june": 6, "jun": 6, "july": 7,
    "jul": 7, "august": 8, "aug": 8, "september": 9, "sep": 9, "sept": 9,
    "october": 10, "oct": 10, "november": 11, "nov": 11,
    "december": 12, "dec": 12,
}
TEMPORAL_RE = re.compile(
    r"\b(?:date|day|week|month|year|hour|minute|second|decade|daily|weekly|monthly|"
    r"ngày|tuần|tháng|năm|giờ|phút|giây|thập\s+niên)\b",
    re.IGNORECASE,
)

# Conservative single-token dictionaries.  They intentionally cover common
# corpus language and ordinals, while avoiding context-sensitive words such as
# English article "a".  Compound phrases are handled by _replace_word_numbers.
EN_SMALL = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18,
    "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
    "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10,
}
EN_SCALES = {"hundred": 100, "thousand": 1_000, "million": 1_000_000,
             "billion": 1_000_000_000, "trillion": 1_000_000_000_000}
VI_SMALL = {
    "không": 0, "một": 1, "mốt": 1, "hai": 2, "ba": 3, "bốn": 4,
    "tư": 4, "năm": 5, "lăm": 5, "sáu": 6, "bảy": 7, "tám": 8,
    "chín": 9, "mười": 10,
}
VI_SCALES = {"trăm": 100, "nghìn": 1_000, "ngàn": 1_000,
             "triệu": 1_000_000, "tỷ": 1_000_000_000}
WORD_NUMBER_RE = re.compile(
    r"\b(?:" + "|".join(map(re.escape, sorted(
        set(EN_SMALL) | set(EN_SCALES) | set(VI_SMALL) | set(VI_SCALES),
        key=len, reverse=True))) + r")\b",
    re.IGNORECASE,
)

ROMAN_RE = re.compile(r"\b[IVXLCDMivxlcdm]{1,8}\b")
ROMAN_CONTEXT_RE = re.compile(
    r"\b(?:phase|stage|type|class|grade|factor|chapter|volume|trial|"
    r"giai\s+đoạn|pha|loại|nhóm|độ|yếu\s+tố|chương)\s+[IVXLCDM]+\b",
    re.IGNORECASE,
)

# factor converts a quantity to a shared SI-like base.  Ambiguous abbreviations
# (notably "in") require a preceding number and are only read by QUANTITY_RE.
UNIT_FACTORS = {
    "km": 1000.0, "kilometer": 1000.0, "kilometers": 1000.0, "kilometre": 1000.0,
    "m": 1.0, "meter": 1.0, "meters": 1.0, "metre": 1.0, "mét": 1.0,
    "cm": 0.01, "centimeter": 0.01, "centimeters": 0.01,
    "mm": 0.001, "millimeter": 0.001, "millimeters": 0.001,
    "ft": 0.3048, "foot": 0.3048, "feet": 0.3048,
    "in": 0.0254, "inch": 0.0254, "inches": 0.0254,
    "kg": 1000.0, "kilogram": 1000.0, "kilograms": 1000.0,
    "g": 1.0, "gram": 1.0, "grams": 1.0, "gam": 1.0,
    "mg": 0.001, "milligram": 0.001, "milligrams": 0.001,
    "lb": 453.59237, "lbs": 453.59237, "pound": 453.59237, "pounds": 453.59237,
    "l": 1.0, "liter": 1.0, "liters": 1.0, "litre": 1.0, "lít": 1.0,
    "ml": 0.001, "milliliter": 0.001, "milliliters": 0.001,
    "thousand": 1_000.0, "nghìn": 1_000.0, "ngàn": 1_000.0,
    "million": 1_000_000.0, "triệu": 1_000_000.0,
    "billion": 1_000_000_000.0, "tỷ": 1_000_000_000.0,
    "%": 0.01, "percent": 0.01, "phần trăm": 0.01,
}
UNIT_PATTERN = "|".join(map(re.escape, sorted(UNIT_FACTORS, key=len, reverse=True)))
QUANTITY_RE = re.compile(
    rf"(?<!\w)([-+]?\d+(?:[.,]\d+)?)\s*({UNIT_PATTERN})(?!\w)", re.IGNORECASE
)

GROUPS = {
    1: "Alphanumeric Tokenization Spacing",
    2: "Date/Time Format",
    3: "Word Numbers vs Digits",
    4: "Roman vs Arabic Numerals",
    5: "Punctuation & Separators",
    6: "Unit/Scale Conversion",
    7: "True Mistranslation / Missing / Hallucination",
    8: "Unclassified / Ambiguous",
}

DROP_GROUPS = frozenset({1, 7, 8})
NORMALIZE_GROUPS = frozenset({5, 6})
KEEP_GROUPS = frozenset({2, 3, 4})

_RANGE_SPACING_RE = re.compile(r"(?<=\d)\s*[-‐‑‒–—]\s*(?=\d)")
_NUMBER_WITH_SEPARATOR_RE = re.compile(
    r"""(?<![\w])(?<!\d[ ])[-+]?(?:
        [1-9]\d{0,2}(?:\s+\d{3})+[.,]\d+
        |[1-9]\d{0,2}(?:,\s*\d{3})+\.\s*\d+
        |[1-9]\d{0,2}(?:\.\s*\d{3})+,\s*\d+
        |[1-9]\d{0,2}(?:,\s*\d{3}){2,}
        |[1-9]\d{0,2}(?:\.\s*\d{3}){2,}
        |\d+[.,]\s*\d+
    )(?!\d)""",
    re.UNICODE | re.VERBOSE,
)
_UNIT_SPACING_RE = re.compile(
    r"(?<=\d)\s*(?=(?:µg|μg|ug|mcg|mg|kg|mmol|mol|mmHg|bpm|km|cm|mm|m|"
    r"ml|mL|dl|dL|l|L|g|ft|feet|foot|inch|inches)\b)",
    re.IGNORECASE,
)
_TEMPERATURE_SPACING_RE = re.compile(r"(?<=\d)\s*(?=°\s*[CF]\b)", re.IGNORECASE)


@dataclass
class Classification:
    group_id: int
    group_name: str
    confidence: str
    reason: str
    en_numbers_raw: list[str]
    vi_numbers_raw: list[str]
    en_numbers_normalized: list[str]
    vi_numbers_normalized: list[str]
    en_unmatched: list[str]
    vi_unmatched: list[str]
    detected_signals: list[str]


def extract_numbers(text: str) -> list[str]:
    return LEGACY_NUMBER_RE.findall(str(text))


def numeric_candidates(number: str) -> tuple[float, ...]:
    """Return plausible locale-aware values without guessing comma semantics."""
    text = re.sub(r"\s+", "", number.strip().rstrip("%").strip())
    scientific = re.search(r"\s*[×x]\s*10\s*\^\s*(\d+)", text)
    exponent = int(scientific.group(1)) if scientific else 0
    if scientific:
        text = text[:scientific.start()].strip()
    if not text:
        return ()
    values: set[float] = set()
    scale = 10 ** exponent
    try:
        if "." in text and "," in text:
            decimal = "." if text.rfind(".") > text.rfind(",") else ","
            thousands = "," if decimal == "." else "."
            values.add(float(text.replace(thousands, "").replace(decimal, ".")) * scale)
        elif "." in text or "," in text:
            sep = "." if "." in text else ","
            parts = text.split(sep)
            grouped = len(parts) > 1 and bool(parts[0].lstrip("+-")) and all(
                len(x) == 3 and x.isdigit() for x in parts[1:]
            )
            if grouped:
                values.add(float(text.replace(sep, "")) * scale)
            if len(parts) == 2:
                values.add(float(parts[0] + "." + parts[1]) * scale)
            elif not grouped:
                values.add(float("".join(parts[:-1]) + "." + parts[-1]) * scale)
        else:
            values.add(float(text) * scale)
    except ValueError:
        return ()
    return tuple(sorted(values))


def values_compatible(a: Sequence[float], b: Sequence[float], tolerance: float = 0.01) -> bool:
    return any(
        math.isclose(x, y, rel_tol=tolerance, abs_tol=1e-9)
        for x in a for y in b
    )


def compare_numbers(en: Sequence[str], vi: Sequence[str], tolerance: float = 0.01):
    left = [(x, numeric_candidates(x)) for x in en]
    right = [(x, numeric_candidates(x)) for x in vi]
    left = [(x, v) for x, v in left if v]
    right = [(x, v) for x, v in right if v]
    remaining = list(right)
    en_unmatched: list[str] = []
    for raw, values in left:
        index = next((i for i, (_, other) in enumerate(remaining)
                      if values_compatible(values, other, tolerance)), None)
        if index is None:
            en_unmatched.append(raw)
        else:
            remaining.pop(index)
    return not en_unmatched and not remaining, en_unmatched, [x for x, _ in remaining]


def _strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text)
                   if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D")


def expand_alphanumeric(text: str) -> str:
    return ALNUM_BOUNDARY_RE.sub(" ", text)


def normalize_dates(text: str, language: str) -> tuple[str, bool]:
    original = text
    # 1990s -> 1990; "the 90s" / "thập niên 90" -> 1990.
    text = re.sub(r"\b((?:18|19|20)\d0)['’]?s\b", r"\1", text, flags=re.IGNORECASE)

    def decade_short(match: re.Match) -> str:
        value = int(match.group(1))
        return str(2000 + value if value <= 20 else 1900 + value)

    text = re.sub(r"\b(?:the\s+)?['’]?(\d{2})s\b", decade_short, text, flags=re.IGNORECASE)
    text = re.sub(r"\bthập\s+niên\s+(\d{2})\b", decade_short, text, flags=re.IGNORECASE)
    if language == "en":
        for month, value in MONTHS.items():
            text = re.sub(rf"\b{month}\b", str(value), text, flags=re.IGNORECASE)
    signal = text != original or bool(TEMPORAL_RE.search(original))
    return text, signal


def _parse_english_number(tokens: list[str]) -> int | None:
    if not tokens:
        return None
    total = current = 0
    for token in tokens:
        if token in EN_SMALL:
            current += EN_SMALL[token]
        elif token == "hundred":
            current = max(current, 1) * 100
        elif token in ("thousand", "million", "billion", "trillion"):
            total += max(current, 1) * EN_SCALES[token]
            current = 0
        elif token == "and":
            continue
        else:
            return None
    return total + current


def _parse_vietnamese_number(tokens: list[str]) -> int | None:
    if not tokens:
        return None
    total = current = 0
    for token in tokens:
        if token in VI_SMALL:
            current += VI_SMALL[token]
        elif token == "trăm":
            current = max(current, 1) * 100
        elif token in VI_SCALES and VI_SCALES[token] >= 1000:
            total += max(current, 1) * VI_SCALES[token]
            current = 0
        elif token in ("linh", "lẻ", "và", "thứ"):
            continue
        else:
            return None
    return total + current


def replace_word_numbers(text: str, language: str) -> tuple[str, bool]:
    """Replace contiguous word-number phrases with digits."""
    original = text
    if language == "vi":
        vi_ordinals = {"nhất": 1, "hai": 2, "ba": 3, "tư": 4, "năm": 5,
                       "sáu": 6, "bảy": 7, "tám": 8, "chín": 9, "mười": 10}
        text = re.sub(
            r"\bthứ\s+(nhất|hai|ba|tư|năm|sáu|bảy|tám|chín|mười)\b",
            lambda m: str(vi_ordinals[m.group(1).lower()]), text, flags=re.IGNORECASE)
    if language == "en":
        vocab = set(EN_SMALL) | set(EN_SCALES) | {"and"}
        parser = _parse_english_number
    else:
        vocab = set(VI_SMALL) | set(VI_SCALES) | {"linh", "lẻ", "và", "thứ"}
        parser = _parse_vietnamese_number
    token_re = re.compile(r"\b[\wÀ-ỹ]+\b", re.UNICODE)
    matches = list(token_re.finditer(text))
    replacements: list[tuple[int, int, str]] = []
    i = 0
    while i < len(matches):
        token = matches[i].group().lower()
        if token not in vocab or token in {"and", "linh", "lẻ", "và", "thứ"}:
            i += 1
            continue
        if language == "vi" and token == "năm":
            previous = matches[i - 1].group().lower() if i else ""
            following = matches[i + 1].group().lower() if i + 1 < len(matches) else ""
            # "năm" is year, not five, in e.g. "trong năm 2020" / "năm qua".
            if ((following.isdigit() and len(following) == 4)
                    or previous in {"trong", "vào", "từ", "đến", "của", "mỗi", "hàng", "đầu", "cuối"}
                    or following in {"qua", "nay", "sau", "trước", "tới"}):
                i += 1
                continue
        j = i + 1
        phrase = [token]
        while j < len(matches):
            # Only merge genuinely adjacent words (spaces/hyphens), not clauses.
            gap = text[matches[j - 1].end():matches[j].start()]
            nxt = matches[j].group().lower()
            if nxt not in vocab or not re.fullmatch(r"[\s-]+", gap):
                break
            phrase.append(nxt)
            j += 1
        value = parser(phrase)
        if value is not None:
            replacements.append((matches[i].start(), matches[j - 1].end(), str(value)))
        i = j
    for start, end, value in reversed(replacements):
        text = text[:start] + value + text[end:]
    return text, text != original or bool(replacements)


def roman_to_int(token: str) -> int | None:
    values = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    token = token.upper()
    total = previous = 0
    for char in reversed(token):
        value = values.get(char)
        if value is None:
            return None
        total += -value if value < previous else value
        previous = max(previous, value)
    # Round-trip validation rejects malformed forms such as IIII or IC.
    return total if 0 < total <= 3999 and int_to_roman(total) == token else None


def int_to_roman(number: int) -> str:
    pairs = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"),
             (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"),
             (5, "V"), (4, "IV"), (1, "I"))
    result = ""
    for value, symbol in pairs:
        count, number = divmod(number, value)
        result += symbol * count
    return result


def replace_roman_numbers(text: str) -> tuple[str, bool]:
    contextual_spans = [m.span() for m in ROMAN_CONTEXT_RE.finditer(text)]

    def replace(match: re.Match) -> str:
        token = match.group()
        # Standalone I is overwhelmingly the English pronoun; require context.
        in_context = any(start <= match.start() and match.end() <= end
                         for start, end in contextual_spans)
        # Lowercase strings such as cm, ml and civil are ordinary words/units,
        # not Roman numerals, unless an explicit label supplies the context.
        if token != token.upper() and not in_context:
            return token
        if token.upper() == "I" and not in_context:
            return token
        value = roman_to_int(token)
        return str(value) if value is not None else token

    updated = ROMAN_RE.sub(replace, text)
    return updated, updated != text


def normalize_punctuation(text: str) -> tuple[str, bool]:
    updated = RANGE_MINUS_RE.sub(" to ", text)

    def fraction(match: re.Match) -> str:
        numerator, denominator = int(match.group(1)), int(match.group(2))
        # Restrict to proper fractions; this deliberately leaves dates and 24/7 alone.
        if denominator and numerator < denominator:
            return f" {numerator / denominator:.12g} "
        return match.group(0)

    updated = re.sub(r"(?<!\d)(\d+)\s*/\s*(\d+)(?!\d)", fraction, updated)
    # Normalize spaces accidentally inserted inside a decimal: 17, 34 -> 17,34.
    updated = re.sub(r"(?<=\d)([.,])\s+(?=\d)", r"\1", updated)
    return updated, updated != text


def _normalize_number_token(match: re.Match, is_vi: bool) -> str:
    """Normalize one locale-sensitive decimal/thousands token."""
    raw_token = match.group(0)
    token = re.sub(r"\s+", "", raw_token)
    sign = ""
    if token[:1] in {"+", "-"}:
        sign, token = token[0], token[1:]
    decimal_mark = "," if is_vi else "."
    separators = [index for index, char in enumerate(token) if char in ".,"]
    if not separators:
        return sign + token

    last_separator = separators[-1]
    integer_part = re.sub(r"[.,]", "", token[:last_separator])
    fractional_part = token[last_separator + 1:]
    groups = re.split(r"[.,]", token)

    # Repeated groups of exactly three digits are unambiguous thousands.
    if (groups[0].lstrip("+-") != "0"
            and len(set(token[index] for index in separators)) == 1
            and all(len(group) == 3 for group in groups[1:])):
        return sign + " ".join(groups)

    # A single separator followed by three digits is conservatively retained as
    # a thousands separator. Other forms use the language-specific decimal mark.
    if (len(separators) == 1 and len(fractional_part) == 3
            and groups[0].lstrip("+-") != "0"):
        return sign + groups[0] + " " + fractional_part
    had_thousands = len(separators) > 1 or bool(
        re.search(r"\d\s+\d{3}(?:\D|$)", raw_token)
    )
    if had_thousands and len(integer_part) > 3:
        chunks = []
        while integer_part:
            chunks.append(integer_part[-3:])
            integer_part = integer_part[:-3]
        integer_part = " ".join(reversed(chunks))
    return sign + integer_part + decimal_mark + fractional_part


def normalize_numeric_regex(text: str, is_vi: bool = False) -> str:
    """Normalize Group 5/6 typography without changing numeric magnitude.

    Thousands use a space, decimals use a dot in English and a comma in
    Vietnamese, ranges use A - B, and measurement units have one separating
    space. Percentages remain compact, for example 5%.
    """
    if text is None or (isinstance(text, float) and math.isnan(text)):
        return text
    normalized = unicodedata.normalize("NFC", str(text)).replace("\u00a0", " ")
    normalized = _NUMBER_WITH_SEPARATOR_RE.sub(
        lambda match: _normalize_number_token(match, is_vi), normalized
    )
    normalized = _RANGE_SPACING_RE.sub(" - ", normalized)
    normalized = _UNIT_SPACING_RE.sub(" ", normalized)
    normalized = _TEMPERATURE_SPACING_RE.sub(" ", normalized)
    normalized = re.sub(r"°\s+([CF])\b", r"°\1", normalized, flags=re.IGNORECASE)
    normalized = re.sub(r"(?<=\d)\s*%", "%", normalized)
    normalized = re.sub(r"[ \t]{2,}", " ", normalized)
    return normalized.strip()


def quantity_values(text: str) -> tuple[list[str], list[tuple[int, int]]]:
    values, spans = [], []
    for match in QUANTITY_RE.finditer(text):
        candidates = numeric_candidates(match.group(1))
        if not candidates:
            continue
        # Decimal interpretation is normally the smallest plausible candidate;
        # matching remains tolerant, while grouped thousands has an alternative.
        value = min(candidates, key=abs) * UNIT_FACTORS[match.group(2).lower()]
        values.append(f"{value:.12g}")
        spans.append(match.span())
    return values, spans


def mask_spans(text: str, spans: Iterable[tuple[int, int]]) -> str:
    chars = list(text)
    for start, end in spans:
        chars[start:end] = " " * (end - start)
    return "".join(chars)


def _result(group_id: int, confidence: str, reason: str, raw_en: list[str], raw_vi: list[str],
            norm_en: list[str], norm_vi: list[str], en_unmatched: list[str],
            vi_unmatched: list[str], signals: list[str]) -> Classification:
    name = GROUPS[group_id]
    return Classification(group_id, name, confidence, reason, raw_en, raw_vi,
                          norm_en, norm_vi, en_unmatched, vi_unmatched, signals)


def classify_pair(en: str, vi: str, tolerance: float = 0.01) -> Classification:
    en, vi = str(en), str(vi)
    raw_en, raw_vi = extract_numbers(en), extract_numbers(vi)
    signals: list[str] = []

    # Stage 1: reveal digits attached to letters (IC50, p53, H5N1, COVID19).
    en1, vi1 = expand_alphanumeric(en), expand_alphanumeric(vi)
    n_en, n_vi = extract_numbers(en1), extract_numbers(vi1)
    if (en1 != en or vi1 != vi):
        signals.append("alphanumeric_boundary")
    match, ue, uv = compare_numbers(n_en, n_vi, tolerance)
    if match and (raw_en != n_en or raw_vi != n_vi):
        return _result(1, "high", "Matched after splitting alphanumeric boundaries.", raw_en, raw_vi,
                       n_en, n_vi, ue, uv, signals)

    # Stage 2: make implicit months/decades explicit.
    en2, date_en = normalize_dates(en1, "en")
    vi2, date_vi = normalize_dates(vi1, "vi")
    if date_en or date_vi:
        signals.append("date_time")
    d_en, d_vi = extract_numbers(en2), extract_numbers(vi2)
    match, ue, uv = compare_numbers(d_en, d_vi, tolerance)
    if match and (date_en or date_vi) and (d_en != n_en or d_vi != n_vi):
        return _result(2, "high", "Matched after normalizing month or decade format.",
                       raw_en, raw_vi, d_en, d_vi, ue, uv, signals)

    # Stage 3: word-number phrases. Scale words route to Group 6 because the
    # reconciliation semantically changes magnitude (one billion <-> 1 tỷ).
    en3, word_en = replace_word_numbers(en2, "en")
    vi3, word_vi = replace_word_numbers(vi2, "vi")
    if word_en or word_vi:
        signals.append("word_number")
    w_en, w_vi = extract_numbers(en3), extract_numbers(vi3)
    match, ue, uv = compare_numbers(w_en, w_vi, tolerance)
    has_scale = bool(re.search(r"\b(?:thousand|million|billion|trillion|nghìn|ngàn|triệu|tỷ)\b",
                               en + " " + vi, re.IGNORECASE))
    if match and (word_en or word_vi) and (w_en != d_en or w_vi != d_vi):
        group = 6 if has_scale else 3
        reason = ("Matched after normalizing number words and scale multipliers."
                  if group == 6 else "Matched after converting word numbers/ordinals to digits.")
        return _result(group, "high", reason, raw_en, raw_vi, w_en, w_vi, ue, uv, signals)

    # Stage 4: contextual Roman numerals.
    en4, roman_en = replace_roman_numbers(en3)
    vi4, roman_vi = replace_roman_numbers(vi3)
    if roman_en or roman_vi:
        signals.append("roman_numeral")
    r_en, r_vi = extract_numbers(en4), extract_numbers(vi4)
    match, ue, uv = compare_numbers(r_en, r_vi, tolerance)
    if match and (roman_en or roman_vi) and (r_en != w_en or r_vi != w_vi):
        return _result(4, "high", "Matched after converting contextual Roman numerals to Arabic digits.",
                       raw_en, raw_vi, r_en, r_vi, ue, uv, signals)

    # Stage 5: ranges and punctuation around decimals.
    en5, punct_en = normalize_punctuation(en4)
    vi5, punct_vi = normalize_punctuation(vi4)
    if punct_en or punct_vi or re.search(r"\d\s*[/×x]\s*\d", en + " " + vi):
        signals.append("punctuation_separator")
    p_en, p_vi = extract_numbers(en5), extract_numbers(vi5)
    match, ue, uv = compare_numbers(p_en, p_vi, tolerance)
    if match and (punct_en or punct_vi) and (p_en != r_en or p_vi != r_vi):
        return _result(5, "high", "Matched after normalizing range and decimal/separator punctuation.",
                       raw_en, raw_vi, p_en, p_vi, ue, uv, signals)

    # Stage 6: physical units and magnitude words. Quantities must agree after
    # conversion and all non-quantity numbers must also agree.
    q_en, spans_en = quantity_values(en5)
    q_vi, spans_vi = quantity_values(vi5)
    if q_en or q_vi:
        signals.append("unit_or_scale")
    qmatch, _, _ = compare_numbers(q_en, q_vi, tolerance=0.025)
    residual_en = extract_numbers(mask_spans(en5, spans_en))
    residual_vi = extract_numbers(mask_spans(vi5, spans_vi))
    residual_match, _, _ = compare_numbers(residual_en, residual_vi, tolerance)
    if q_en and q_vi and qmatch and residual_match:
        return _result(6, "high", "Matched after scaling units/multipliers to common base.",
                       raw_en, raw_vi, q_en + residual_en, q_vi + residual_vi, [], [], signals)

    final_match, ue, uv = compare_numbers(p_en, p_vi, tolerance)
    if final_match:
        # This normally means the supplied file was pre-filtered by a different
        # extractor. Keep it out of the destructive bucket.
        return _result(8, "low", "No residual mismatch under current normalization; pending source reconciliation.",
                       raw_en, raw_vi, p_en, p_vi, ue, uv, signals)

    # A recognised unit on both sides does not make a value mismatch ambiguous:
    # after conversion, 100 mg vs 10 mg is strong evidence of a true error.
    formal_signal = any(s in signals for s in
                        ("date_time", "word_number", "roman_numeral"))
    if not formal_signal:
        one_side_missing = (bool(p_en) != bool(p_vi))
        reason = ("One side lacks corresponding numeric value after all normalizations."
                  if one_side_missing else "Numeric values remain mismatched after all formal normalizations.")
        confidence = "high" if one_side_missing or (len(ue) == 1 and len(uv) == 1) else "medium"
        return _result(7, confidence, reason, raw_en, raw_vi, p_en, p_vi, ue, uv, signals)

    return _result(8, "medium", "Detected formatting/semantic signals but lacks confident matching.",
                   raw_en, raw_vi, p_en, p_vi, ue, uv, signals)


def load_data(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix in {".parquet", ".pq"}:
        return pd.read_parquet(path)
    if suffix in {".jsonl", ".ndjson"}:
        return pd.read_json(path, lines=True)
    if suffix == ".json":
        return pd.read_json(path)
    if suffix in {".tsv", ".txt"}:
        return pd.read_csv(path, sep="\t")
    if suffix == ".csv":
        return pd.read_csv(path)
    raise ValueError(f"Unsupported input format: {suffix}")


def choose_column(df: pd.DataFrame, requested: str | None, candidates: Sequence[str], role: str) -> str:
    if requested:
        if requested not in df.columns:
            raise ValueError(f"Column --{role}-col={requested!r} not found. Available: {list(df.columns)}")
        return requested
    lowered = {str(c).lower(): str(c) for c in df.columns}
    for candidate in candidates:
        if candidate in lowered:
            return lowered[candidate]
    raise ValueError(f"Cannot infer {role} column. Use --{role}-col. Available: {list(df.columns)}")


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False)


def build_summary(classified: pd.DataFrame) -> pd.DataFrame:
    counts = classified["group_id"].value_counts().to_dict()
    total = len(classified)
    summary_rows = []
    for group_id, name in GROUPS.items():
        count = int(counts.get(group_id, 0))
        summary_rows.append({
            "group_id": group_id,
            "group_name": name,
            "count": count,
            "percentage": (100.0 * count / total) if total else 0.0,
        })
    return pd.DataFrame(summary_rows)


def extract_group_examples(classified: pd.DataFrame, examples_per_group: int = 1) -> pd.DataFrame:
    """Extract the most representative, concise examples for each classified group."""
    if classified.empty:
        return pd.DataFrame(columns=["group_id", "group_name", "en", "vi", "reason"])
    rank = {"high": 0, "medium": 1, "low": 2}
    work = classified.copy()
    work["_confidence_rank"] = work["confidence"].map(rank).fillna(3)
    work["_length"] = work["en"].str.len() + work["vi"].str.len()
    examples = (
        work.sort_values(["group_id", "_confidence_rank", "_length", "id"], kind="stable")
            .groupby("group_id", group_keys=False)
            .head(examples_per_group)
            .drop(columns=["_confidence_rank", "_length"])
    )
    cols = [c for c in ["group_id", "group_name", "en", "vi"] if c in examples.columns]
    return examples[cols].reset_index(drop=True)


def write_outputs(classified: pd.DataFrame, output_dir: Path, examples_per_group: int = 5) -> pd.DataFrame:
    output_dir.mkdir(parents=True, exist_ok=True)
    classified.to_csv(output_dir / "classified_mismatches.csv", index=False, encoding="utf-8-sig")
    summary = build_summary(classified)
    summary.to_csv(output_dir / "summary.csv", index=False, encoding="utf-8-sig")
    examples = extract_group_examples(classified, examples_per_group=examples_per_group)
    examples.to_csv(output_dir / "examples.csv", index=False, encoding="utf-8-sig")
    return summary


def _default_report_dir() -> Path:
    start = Path.cwd().resolve()
    for candidate in (start, *start.parents):
        if (candidate / "scripts" / "classify_numeric_mismatches.py").is_file() or (
            candidate / "tools" / "classify_numeric_mismatches.py"
        ).is_file():
            return candidate / "reports" / "numeric_mismatch_analysis"
    return start / "reports" / "numeric_mismatch_analysis"


def classify_corpus_numeric_mismatches(
    df: pd.DataFrame,
    en_col: str = "en",
    vi_col: str = "vi",
    export_csv: bool = False,
    output_dir: Path | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Detect/classify numeric mismatches and return (classified, summary, examples).

    No CSV files are saved to disk unless export_csv=True.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame")
    missing = [column for column in (en_col, vi_col) if column not in df.columns]
    if missing:
        raise ValueError(f"Missing text columns: {missing}")
    if df.index.has_duplicates:
        raise ValueError("df.index must be unique to produce unambiguous filter indices")
    if df[[en_col, vi_col]].isna().any().any():
        raise ValueError("English/Vietnamese text columns must not contain null values")

    id_col = next(
        (column for column in ("corpus_id", "id", "original_line_id", "clean_id")
         if column in df.columns),
        None,
    )
    identifiers = df[id_col] if id_col else pd.Series(df.index, index=df.index)
    rows = []
    source_indices = []
    for source_index, identifier, en, vi in zip(
        df.index, identifiers, df[en_col].astype(str), df[vi_col].astype(str)
    ):
        raw_match, _, _ = compare_numbers(extract_numbers(en), extract_numbers(vi))
        if raw_match:
            continue
        result = classify_pair(en, vi)
        source_indices.append(source_index)
        rows.append({
            "source_index": source_index,
            "id": identifier,
            "en": en,
            "vi": vi,
            **asdict(result),
        })

    columns = ["source_index", "id", "en", "vi", *Classification.__annotations__]
    classified = pd.DataFrame(rows, index=source_indices, columns=columns)
    summary = build_summary(classified)
    examples = extract_group_examples(classified, examples_per_group=1)

    if export_csv:
        target_dir = output_dir or _default_report_dir()
        write_outputs(classified, target_dir, examples_per_group=5)

    return classified, summary, examples


def get_numeric_filter_indices(df_classified: pd.DataFrame) -> dict:
    """Partition source indices according to the requested 8-group policy."""
    if "group_id" not in df_classified.columns:
        raise ValueError("df_classified must contain a group_id column")
    group_ids = pd.to_numeric(df_classified["group_id"], errors="raise").astype(int)
    unknown = sorted(set(group_ids) - set(GROUPS))
    if unknown:
        raise ValueError(f"Unknown numeric mismatch groups: {unknown}")
    source = (
        df_classified["source_index"]
        if "source_index" in df_classified.columns
        else pd.Series(df_classified.index, index=df_classified.index)
    )
    if source.duplicated().any():
        raise ValueError("Numeric source indices must be unique")

    def selected(groups: frozenset[int]) -> list:
        return source.loc[group_ids.isin(groups)].tolist()

    return {
        "drop_indices": selected(DROP_GROUPS),
        "normalize_indices": selected(NORMALIZE_GROUPS),
        "keep_indices": selected(KEEP_GROUPS),
    }


def print_summary(summary: pd.DataFrame) -> None:
    print("\nNUMERIC MISMATCH CLASSIFICATION")
    print("-" * 80)
    print(f"{'Group':>5}  {'Cause':<45} {'Count':>10} {'Percent':>9}")
    print("-" * 80)
    for row in summary.itertuples(index=False):
        print(f"{row.group_id:>5}  {row.group_name:<45} {row.count:>10,} "
              f"{row.percentage:>8.2f}%")
    print("-" * 80)
    print(f"{'TOTAL':>52} {int(summary['count'].sum()):>10,} {summary['percentage'].sum():>8.2f}%")


def run_self_test() -> None:
    cases = [
        ("IC50 = 17.34", "IC 50 = 17,34", 1),
        ("July 2020", "tháng 7 năm 2020", 2),
        ("three patients", "3 bệnh nhân", 3),
        ("Phase III", "Giai đoạn 3", 4),
        ("1/2 dose", "liều 0,5", 5),
        ("1 foot", "30,48 cm", 6),
        ("received 100 mg", "đã nhận 10 mg", 7),
    ]
    for en, vi, expected in cases:
        result = classify_pair(en, vi)
        assert result.group_id == expected, (en, vi, expected, asdict(result))
    normalization_cases = [
        ("Dose 10-15mg at 37°C and 5 %", False,
         "Dose 10 - 15 mg at 37 °C and 5%"),
        ("p < 0, 001 and 27, 56ml", False, "p < 0.001 and 27.56 ml"),
        ("1.234,56 mg", True, "1 234,56 mg"),
    ]
    for text, is_vi, expected in normalization_cases:
        normalized = normalize_numeric_regex(text, is_vi=is_vi)
        assert normalized == expected, (text, expected, normalized)
        assert normalize_numeric_regex(normalized, is_vi=is_vi) == normalized
    print(
        f"Self-test passed: {len(cases)} classifications and "
        f"{len(normalization_cases)} normalizations"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", type=Path, help="CSV/TSV/JSON(L)/Parquet with parallel sentences")
    parser.add_argument("--output-dir", type=Path, default=Path("reports/numeric_mismatch_analysis"))
    parser.add_argument("--id-col", help="ID column (auto-detected by default)")
    parser.add_argument("--en-col", help="English/source column (auto-detected by default)")
    parser.add_argument("--vi-col", help="Vietnamese/target column (auto-detected by default)")
    parser.add_argument("--assume-mismatch", action="store_true",
                        help="Input already contains only mismatches; do not filter with legacy regex")
    parser.add_argument("--expected-count", type=int,
                        help="Warn when the number of classified rows differs (e.g. 53890)")
    parser.add_argument("--strict-count", action="store_true", help="Make --expected-count mismatch fatal")
    parser.add_argument("--examples-per-group", type=int, default=5)
    parser.add_argument("--tolerance", type=float, default=0.01,
                        help="Relative numeric matching tolerance (default: 0.01 = 1%%)")
    parser.add_argument("--self-test", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.self_test:
        run_self_test()
        return 0
    if args.input is None:
        raise SystemExit("--input is required unless --self-test is used")
    if args.tolerance < 0 or args.examples_per_group < 1:
        raise SystemExit("--tolerance must be >= 0 and --examples-per-group must be >= 1")

    df = load_data(args.input)
    id_col = choose_column(df, args.id_col,
                           ("id", "corpus_id", "original_id", "original_line_id", "clean_id"), "id")
    en_col = choose_column(df, args.en_col, ("en", "english", "source", "src"), "en")
    vi_col = choose_column(df, args.vi_col, ("vi", "vietnamese", "target", "tgt"), "vi")
    work = df[[id_col, en_col, vi_col]].rename(columns={id_col: "id", en_col: "en", vi_col: "vi"}).copy()
    work = work.dropna(subset=["en", "vi"])
    work["en"], work["vi"] = work["en"].astype(str), work["vi"].astype(str)

    if not args.assume_mismatch:
        keep = []
        for en, vi in zip(work["en"], work["vi"]):
            matched, _, _ = compare_numbers(extract_numbers(en), extract_numbers(vi), args.tolerance)
            keep.append(not matched)
        work = work.loc[keep].copy()

    actual = len(work)
    if args.expected_count is not None and actual != args.expected_count:
        message = f"Expected {args.expected_count:,} mismatches, found {actual:,}."
        if args.strict_count:
            raise SystemExit(message)
        print("WARNING:", message, file=sys.stderr)

    rows = []
    for row in work.itertuples(index=False):
        result = classify_pair(row.en, row.vi, args.tolerance)
        item = {"id": row.id, "en": row.en, "vi": row.vi, **asdict(result)}
        for key in ("en_numbers_raw", "vi_numbers_raw", "en_numbers_normalized",
                    "vi_numbers_normalized", "en_unmatched", "vi_unmatched", "detected_signals"):
            item[key] = _json(item[key])
        rows.append(item)
    classified = pd.DataFrame(rows)
    if classified.empty:
        classified = pd.DataFrame(columns=["id", "en", "vi"] + list(Classification.__annotations__))
    summary = write_outputs(classified, args.output_dir, args.examples_per_group)
    print_summary(summary)
    print(f"\nOutputs: {args.output_dir.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())






