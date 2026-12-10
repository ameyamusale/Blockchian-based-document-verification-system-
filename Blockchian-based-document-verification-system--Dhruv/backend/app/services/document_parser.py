"""Parse structured student fields from extracted document text."""
import re
from typing import Any, Dict, Optional

ROMAN_NUMERALS = {
    "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5,
    "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10,
}

def normalize_text(value: Optional[str]) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()

def normalize_field(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = normalize_text(value)
    cleaned = cleaned.strip("-:;.,/")
    cleaned = re.sub(r"\b(?:PRN|ROLL|ENROLLMENT|NUMBER|STUDENT)\b.*$", "", cleaned, flags=re.IGNORECASE).strip(" -:;.,/")
    return cleaned or None

def roman_to_int(value: str) -> Optional[int]:
    cleaned = normalize_text(value).upper()
    if not cleaned:
        return None
    if cleaned.isdigit():
        return int(cleaned)
    return ROMAN_NUMERALS.get(cleaned)

def extract_document_details(raw_text: str) -> Dict[str, Any]:
    text = (raw_text or "").replace("\r", "")
    document: Dict[str, Any] = {
        "name": None,
        "roll_number": None,
        "university": None,
        "semester": None,
        "cgpa": None,
    }

    lines = [re.sub(r"\s+", " ", line).strip() for line in text.split("\n") if line.strip()]

    for line in lines:
        line_lower = line.lower()

        name_match = re.match(r"(?i)^(?:student\s+name|name|candidate|student)\s*[:\-]?\s*(.+)$", line)
        if name_match:
            value = normalize_field(name_match.group(1))
            if value and len(value) > 2 and not re.search(r"\b(?:enrollment|roll|university|semester|cgpa|gpa)\b", value, flags=re.IGNORECASE):
                document["name"] = value
                continue

        roll_match = re.match(r"(?i)^(?:enrollment\s*no|enrolment\s*no|enrollment|enrolment|roll\s*no|roll\s*number|student\s*id|prn)\s*[:\-]?\s*(.+)$", line)
        if roll_match:
            value = normalize_field(roll_match.group(1))
            if value and re.search(r"\d", value):
                document["roll_number"] = value.upper()
                continue

        university_match = re.match(r"(?i)^(?:university|college|institute)\s*[:\-]?\s*(.+)$", line)
        if university_match:
            value = normalize_field(university_match.group(1))
            if value and re.search(r"(?i)\b(?:institute|college|university)\b", value):
                document["university"] = value
                continue

        semester_match = re.match(r"(?i)^(?:semester|sem)\s*[:\-]?\s*(.+)$", line)
        if semester_match:
            value = normalize_field(semester_match.group(1))
            if value:
                if value.isdigit():
                    document["semester"] = value
                elif re.fullmatch(r"[IVXLC]+", value, flags=re.IGNORECASE):
                    document["semester"] = value.upper()
                else:
                    roman_value = roman_to_int(value)
                    if roman_value is not None:
                        document["semester"] = str(roman_value)
                continue

        cgpa_match = re.match(r"(?i)^(?:cgpa|gpa)\s*[:\-]?\s*(.+)$", line)
        if cgpa_match:
            try:
                numeric = float(normalize_field(cgpa_match.group(1)))
                if 0 <= numeric <= 10:
                    document["cgpa"] = numeric
            except (TypeError, ValueError):
                pass

    if not document["name"]:
        name_match = re.search(r"(?i)\b(?:student\s+name|name)\s*[:\-]?\s*([A-Z][A-Za-z\s.'-]+)\b", text)
        if name_match:
            value = normalize_field(name_match.group(1))
            if value and len(value) > 2:
                document["name"] = value

    if not document["roll_number"]:
        roll_match = re.search(r"(?i)\b(?:enrollment\s*no|enrolment\s*no|roll\s*no|roll\s*number|student\s*id|prn)\s*[:\-]?\s*([A-Za-z0-9]+)\b", text)
        if roll_match:
            value = normalize_field(roll_match.group(1))
            if value and re.search(r"\d", value):
                document["roll_number"] = value.upper()
        if document["roll_number"] is None:
            match = re.search(r"(?i)\b(?:[A-Z]{2,}\d{4,}|\d{5,})\b", text)
            if match:
                document["roll_number"] = match.group(0).upper()

    if not document["university"]:
        university_match = re.search(r"(?i)\b[A-Z][A-Za-z0-9&.'\-\s]+\s+(?:institute|college|university)(?:\s+of\s+[A-Z][A-Za-z0-9&.'\-\s]+)?\b", text)
        if university_match:
            document["university"] = normalize_field(university_match.group(0))

    if "vishwakarma" in text.lower() and "technology" in text.lower():
        document["university"] = "Vishwakarma Institute of Technology"

    if document["university"]:
        document["university"] = re.sub(r"\s+(?:SEMESTER|CGPA|STUDENT|ROLL|ENROLLMENT).*?$", "", document["university"], flags=re.IGNORECASE).strip(" -:;.,/") or "Unknown University"
        if document["university"].lower().startswith("of "):
            document["university"] = document["university"][3:].strip()

    if document["semester"] is None:
        match = re.search(r"(?i)\b(?:semester|sem)\s*[:\-]?\s*([IVXLC\d]+)", text)
        if match:
            semester_value = match.group(1).upper()
            if re.fullmatch(r"[IVXLC]+", semester_value):
                document["semester"] = semester_value
            elif semester_value.isdigit():
                document["semester"] = semester_value
            else:
                roman_value = roman_to_int(semester_value)
                if roman_value is not None:
                    document["semester"] = str(roman_value)

    if document["cgpa"] is None:
        cgpa_matches = []
        for pattern in [
            r"(?i)\b(?:gpa|cgpa)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
            r"(?i)\b(?:credits\s+registered\s+credits\s+earned\s+cgpa)\D*(\d+(?:\.\d+)?)",
            r"(?i)\b(?:cumulative\s+semester\s+record.*?cgpa.*?)(\d+(?:\.\d+)?)",
            r"(?i)\b(?:cgpa\s*\n?\s*)(\d+(?:\.\d+)?)",
        ]:
            cgpa_matches.extend(re.findall(pattern, text))

        if cgpa_matches:
            for value in reversed(cgpa_matches):
                try:
                    numeric = float(value)
                    if 0 <= numeric <= 10:
                        document["cgpa"] = numeric
                        break
                except ValueError:
                    continue

    if document["cgpa"] is None:
        decimals = []
        for token in re.findall(r"\d+\.\d+", text):
            try:
                numeric = float(token)
                if 0 <= numeric <= 10:
                    decimals.append(numeric)
            except ValueError:
                continue
        if decimals:
            document["cgpa"] = decimals[-1]

    if document["semester"] is not None and isinstance(document["semester"], int):
        document["semester"] = str(document["semester"])

    return document
