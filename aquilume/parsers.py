from __future__ import annotations

import csv
import io
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import fitz
from docx import Document as DocxDocument
from openpyxl import load_workbook


@dataclass
class ExtractedSection:
    text: str
    locator: str
    section_type: str = "text"


@dataclass
class ParsedDocument:
    filename: str
    file_type: str
    sections: list[ExtractedSection]
    warnings: list[str]
    character_count: int


class DocumentParseError(Exception):
    pass


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "utf-16", "cp1252", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _clean_text(text: str) -> str:
    text = text.replace("\x00", " ").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[\t ]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def parse_pdf(filename: str, data: bytes) -> ParsedDocument:
    sections: list[ExtractedSection] = []
    warnings: list[str] = []
    try:
        with fitz.open(stream=data, filetype="pdf") as pdf:
            for page_no, page in enumerate(pdf, start=1):
                text = _clean_text(page.get_text("text"))
                if text:
                    sections.append(ExtractedSection(text, f"Page {page_no}", "page"))
                else:
                    warnings.append(f"Page {page_no} contains no extractable text; it may be scanned or image-only.")
    except Exception as exc:
        raise DocumentParseError(f"Could not read PDF: {exc}") from exc
    total = sum(len(s.text) for s in sections)
    if not sections:
        raise DocumentParseError("No selectable text was found in this PDF. Scanned/image-only PDFs need OCR before ingestion.")
    return ParsedDocument(filename, "PDF", sections, warnings, total)


def parse_docx(filename: str, data: bytes) -> ParsedDocument:
    try:
        doc = DocxDocument(io.BytesIO(data))
    except Exception as exc:
        raise DocumentParseError(f"Could not read Word document: {exc}") from exc
    sections: list[ExtractedSection] = []
    para_no = 0
    for para in doc.paragraphs:
        value = _clean_text(para.text)
        if value:
            para_no += 1
            style = getattr(para.style, "name", "") or "Paragraph"
            sections.append(ExtractedSection(value, f"Paragraph {para_no} ({style})", "paragraph"))
    for table_no, table in enumerate(doc.tables, start=1):
        rows = []
        for row_no, row in enumerate(table.rows, start=1):
            cells = [ _clean_text(cell.text) for cell in row.cells ]
            if any(cells):
                rows.append(f"Row {row_no}: " + " | ".join(cells))
        if rows:
            sections.append(ExtractedSection("\n".join(rows), f"Table {table_no}", "table"))
    if not sections:
        raise DocumentParseError("No readable text or tables were found in this Word document.")
    return ParsedDocument(filename, "DOCX", sections, [], sum(len(s.text) for s in sections))


def parse_legacy_doc(filename: str, data: bytes) -> ParsedDocument:
    antiword = shutil.which("antiword")
    if not antiword:
        raise DocumentParseError("Legacy .doc files require antiword. Convert this file to .docx, or install antiword (for example: brew install antiword) and retry.")
    with io.NamedTemporaryFile(suffix=".doc") as temp:
        temp.write(data)
        temp.flush()
        try:
            proc = subprocess.run([antiword, temp.name], capture_output=True, text=True, check=True, timeout=30)
        except Exception as exc:
            raise DocumentParseError(f"Could not extract legacy Word .doc file: {exc}") from exc
    text = _clean_text(proc.stdout)
    if not text:
        raise DocumentParseError("No readable text was extracted from this .doc file.")
    return ParsedDocument(filename, "DOC", [ExtractedSection(text, "Document text", "text")], [], len(text))


def _format_cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def parse_excel(filename: str, data: bytes, legacy: bool = False) -> ParsedDocument:
    sections: list[ExtractedSection] = []
    warnings: list[str] = []
    try:
        if legacy:
            import xlrd
            book = xlrd.open_workbook(file_contents=data)
            for sheet in book.sheets():
                if sheet.nrows == 0:
                    continue
                rows = []
                header = [_format_cell(sheet.cell_value(0, c)) for c in range(sheet.ncols)]
                header = [h or f"Column {i+1}" for i, h in enumerate(header)]
                for row_idx in range(1, sheet.nrows):
                    values = [_format_cell(sheet.cell_value(row_idx, c)) for c in range(sheet.ncols)]
                    if any(values):
                        rows.append((row_idx + 1, values))
                if not rows:
                    warnings.append(f"Sheet '{sheet.name}' contains headers but no data rows.")
                    continue
                block = []
                start_row = rows[0][0]
                end_row = start_row
                for row_no, values in rows:
                    block.append(" | ".join(f"{header[i]}: {values[i]}" for i in range(len(header)) if values[i] != ""))
                    end_row = row_no
                    if len(block) >= 18:
                        sections.append(ExtractedSection("\n".join(block), f"Sheet '{sheet.name}', rows {start_row}-{end_row}", "table"))
                        block, start_row = [], row_no + 1
                if block:
                    sections.append(ExtractedSection("\n".join(block), f"Sheet '{sheet.name}', rows {start_row}-{end_row}", "table"))
        else:
            workbook = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
            for sheet in workbook.worksheets:
                if sheet.max_row == 0 or sheet.max_column == 0:
                    continue
                iterator = sheet.iter_rows(values_only=True)
                raw_header = next(iterator, None)
                if raw_header is None:
                    continue
                header = [_format_cell(v) for v in raw_header]
                header = [h or f"Column {i+1}" for i, h in enumerate(header)]
                block: list[str] = []
                block_start = 2
                row_no = 1
                for row_no, row in enumerate(iterator, start=2):
                    values = [_format_cell(v) for v in row]
                    if not any(values):
                        continue
                    line = " | ".join(f"{header[i]}: {values[i]}" for i in range(min(len(header), len(values))) if values[i] != "")
                    block.append(line)
                    if len(block) >= 18:
                        sections.append(ExtractedSection("\n".join(block), f"Sheet '{sheet.title}', rows {block_start}-{row_no}", "table"))
                        block = []
                        block_start = row_no + 1
                if block:
                    sections.append(ExtractedSection("\n".join(block), f"Sheet '{sheet.title}', rows {block_start}-{row_no}", "table"))
                if not sections and sheet.max_row == 1:
                    warnings.append(f"Sheet '{sheet.title}' contains headers but no data rows.")
            workbook.close()
    except Exception as exc:
        raise DocumentParseError(f"Could not read spreadsheet: {exc}") from exc
    if not sections:
        raise DocumentParseError("No non-empty spreadsheet rows were found.")
    return ParsedDocument(filename, "XLS" if legacy else "XLSX", sections, warnings, sum(len(s.text) for s in sections))


def parse_csv(filename: str, data: bytes) -> ParsedDocument:
    text = _decode_text(data)
    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    rows = list(reader)
    if not rows:
        raise DocumentParseError("The CSV file is empty.")
    headers = [cell.strip() or f"Column {i+1}" for i, cell in enumerate(rows[0])]
    sections: list[ExtractedSection] = []
    data_rows = rows[1:] if len(rows) > 1 else []
    block: list[str] = []
    start_row = 2
    end_row = 1
    for row_no, row in enumerate(data_rows, start=2):
        vals = [cell.strip() for cell in row]
        if not any(vals):
            continue
        block.append(" | ".join(f"{headers[i]}: {vals[i]}" for i in range(min(len(headers), len(vals))) if vals[i] != ""))
        end_row = row_no
        if len(block) >= 18:
            sections.append(ExtractedSection("\n".join(block), f"Rows {start_row}-{end_row}", "table"))
            block = []
            start_row = row_no + 1
    if block:
        sections.append(ExtractedSection("\n".join(block), f"Rows {start_row}-{end_row}", "table"))
    if not sections:
        sections.append(ExtractedSection("Headers: " + " | ".join(headers), "Header row 1", "table"))
    return ParsedDocument(filename, "CSV", sections, [], sum(len(s.text) for s in sections))


def parse_text(filename: str, data: bytes, file_type: str = "TEXT") -> ParsedDocument:
    text = _clean_text(_decode_text(data))
    if not text:
        raise DocumentParseError("The file contains no readable text.")
    lines = text.splitlines()
    sections: list[ExtractedSection] = []
    for start in range(0, len(lines), 45):
        part = "\n".join(lines[start:start + 45]).strip()
        if part:
            sections.append(ExtractedSection(part, f"Lines {start+1}-{min(start+45, len(lines))}", "text"))
    return ParsedDocument(filename, file_type, sections, [], len(text))


def parse_json(filename: str, data: bytes) -> ParsedDocument:
    try:
        obj = json.loads(_decode_text(data))
        pretty = json.dumps(obj, ensure_ascii=False, indent=2)
    except Exception as exc:
        raise DocumentParseError(f"Invalid JSON: {exc}") from exc
    return parse_text(filename, pretty.encode("utf-8"), "JSON")


def parse_document(filename: str, data: bytes) -> ParsedDocument:
    if not data:
        raise DocumentParseError("The uploaded file is empty.")
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        return parse_pdf(filename, data)
    if suffix == ".docx":
        return parse_docx(filename, data)
    if suffix == ".doc":
        return parse_legacy_doc(filename, data)
    if suffix in {".xlsx", ".xlsm"}:
        return parse_excel(filename, data)
    if suffix == ".xls":
        return parse_excel(filename, data, legacy=True)
    if suffix == ".csv":
        return parse_csv(filename, data)
    if suffix == ".json":
        return parse_json(filename, data)
    if suffix in {".txt", ".log", ".md", ".markdown", ".xml", ".yaml", ".yml", ".ini", ".cfg"}:
        kind = "LOG" if suffix == ".log" else "MARKDOWN" if suffix in {".md", ".markdown"} else "TEXT"
        return parse_text(filename, data, kind)
    raise DocumentParseError(f"Unsupported file type '{suffix or 'unknown'}'. Supported formats: PDF, DOCX, XLSX, XLS, CSV, TXT, LOG, MD and JSON.")
