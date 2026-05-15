"""
Phase 2: User Stories
----------------------
Story 1
As a developer, I want to add a new file format parser without modifying existing code, so that the system is easy to extend.

Story 2
As a QA engineer, I want to test each parser in isolation with in-memory strings, so that tests are fast and require no file system.

Story 3
As a team lead, I want to swap the validation strategy at runtime without changing the parser, so that rules can evolve independently.
"""

import json
import csv
import io
import xml.etree.ElementTree as ET
from typing import Protocol, Any
from dataclasses import dataclass, field

# ==========================================
# ABSTRACTIONS
# ==========================================

@dataclass
class ParseResult:
    records: list[dict[str, Any]]
    errors: list[str] = field(default_factory=list)

class Parser(Protocol):
    def parse(self, raw: str) -> ParseResult: ...

class Validator(Protocol):
    def validate(self, result: ParseResult) -> ParseResult: ...

class Reporter(Protocol):
    def report(self, result: ParseResult) -> str: ...

# ==========================================
# PIPELINE
# ==========================================

class Pipeline:
    """Orchestrates the flow without knowing about concrete implementations."""
    def __init__(self, parser: Parser, validator: Validator, reporter: Reporter) -> None:
        self.parser = parser
        self.validator = validator
        self.reporter = reporter

    def run(self, raw: str) -> str:
        result = self.parser.parse(raw)
        validated_result = self.validator.validate(result)
        return self.reporter.report(validated_result)

# ==========================================
# PARSERS 
# ==========================================

class CsvParser:
    def parse(self, raw: str) -> ParseResult:
        if not raw.strip():
            return ParseResult(records=[])
        reader = csv.DictReader(io.StringIO(raw.strip()))
        return ParseResult(records=list(reader))

class JsonParser:
    def parse(self, raw: str) -> ParseResult:
        if not raw.strip():
            return ParseResult(records=[])
        try:
            records = json.loads(raw)
            if not isinstance(records, list):
                records = [records]
            return ParseResult(records=records)
        except json.JSONDecodeError as e:
            return ParseResult(records=[], errors=[f"JSON Error: {e}"])

class XmlParser:
    def parse(self, raw: str) -> ParseResult:
        if not raw.strip():
            return ParseResult(records=[])
        records = []
        try:
            # Unconditionally wrap in a root to safely handle multiple 
            # sibling <record> fragments without a primary root element.
            xml_string = f"<root>{raw}</root>"
            root = ET.fromstring(xml_string)
            for rec in root.findall('.//record'):
                record_dict = {child.tag: (child.text or "").strip() for child in rec}
                records.append(record_dict)
            return ParseResult(records=records)
        except ET.ParseError as e:
            return ParseResult(records=[], errors=[f"XML Error: {e}"])

# ==========================================
# VALIDATORS
# ==========================================

class RequiredFieldsValidator:
    def __init__(self, required_fields: list[str]):
        self.required_fields = required_fields

    def validate(self, result: ParseResult) -> ParseResult:
        valid_records = []
        errors = list(result.errors)

        for i, record in enumerate(result.records):
            missing = [f for f in self.required_fields if f not in record or not record[f]]
            if missing:
                errors.append(f"Row {i} missing fields: {', '.join(missing)}")
            else:
                valid_records.append(record)

        return ParseResult(records=valid_records, errors=errors)

class PassThroughValidator:
    def validate(self, result: ParseResult) -> ParseResult:
        return result

# ==========================================
# REPORTERS 
# ==========================================

class TextReporter:
    def report(self, result: ParseResult) -> str:
        lines = [f"Processed {len(result.records)} valid records."]
        if result.errors:
            lines.append(f"Errors encountered: {len(result.errors)}")
            for err in result.errors:
                lines.append(f" - {err}")
        for rec in result.records:
            lines.append(str(rec))
        return "\n".join(lines)

class HtmlReporter:
    def report(self, result: ParseResult) -> str:
        output = [f"<h3>Records: {len(result.records)}</h3>", "<ul>"]
        for rec in result.records:
            output.append(f"<li>{rec}</li>")
        output.append("</ul>")
        return "".join(output)