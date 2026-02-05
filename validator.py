"""
Data validation module.
Check required fields, URL format, content length, etc.
"""

import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class ValidationResult:
    """Single validation result."""
    valid: bool
    field: str
    message: str
    value: Any = None

    def __str__(self) -> str:
        status = "✓" if self.valid else "✗"
        return f"{status} {self.field}: {self.message}"


@dataclass
class RecordValidationResult:
    """Validation result summary for one record."""
    record_index: int
    valid: bool
    errors: List[ValidationResult] = field(default_factory=list)
    warnings: List[ValidationResult] = field(default_factory=list)

    def add_error(self, field: str, message: str, value: Any = None) -> None:
        self.errors.append(ValidationResult(valid=False, field=field, message=message, value=value))
        self.valid = False

    def add_warning(self, field: str, message: str, value: Any = None) -> None:
        self.warnings.append(ValidationResult(valid=True, field=field, message=message, value=value))


class DataValidator:
    """Data validator."""

    # URL regex (simple and practical)
    URL_PATTERN = re.compile(
        r"^https?://"
        r"(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|"
        r"localhost|"
        r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})"
        r"(?::\d+)?"
        r"(?:/?|[/?]\S+)$",
        re.IGNORECASE,
    )

    def __init__(
        self,
        required_fields: Optional[List[str]] = None,
        url_fields: Optional[List[str]] = None,
        max_lengths: Optional[Dict[str, int]] = None,
        min_lengths: Optional[Dict[str, int]] = None,
    ):
        self.required_fields = required_fields or []
        self.url_fields = url_fields or []
        self.max_lengths = max_lengths or {}
        self.min_lengths = min_lengths or {}

    def validate_required(self, record: Dict[str, Any]) -> List[ValidationResult]:
        """Check that required fields exist and are non-empty."""
        results = []
        for field_name in self.required_fields:
            value = record.get(field_name)
            if value is None or (isinstance(value, str) and value.strip() == ""):
                results.append(ValidationResult(
                    valid=False,
                    field=field_name,
                    message="Required field missing or empty",
                    value=value,
                ))
            else:
                results.append(ValidationResult(
                    valid=True,
                    field=field_name,
                    message="Present and non-empty",
                    value=value,
                ))
        return results

    def validate_url(self, record: Dict[str, Any]) -> List[ValidationResult]:
        """Validate URL format."""
        results = []
        for field_name in self.url_fields:
            value = record.get(field_name)
            if value is None or (isinstance(value, str) and value.strip() == ""):
                continue
            if not isinstance(value, str):
                results.append(ValidationResult(
                    valid=False,
                    field=field_name,
                    message=f"URL must be string, got {type(value).__name__}",
                    value=value,
                ))
                continue
            if not self.URL_PATTERN.match(value.strip()):
                results.append(ValidationResult(
                    valid=False,
                    field=field_name,
                    message="Invalid URL format",
                    value=value,
                ))
            else:
                results.append(ValidationResult(
                    valid=True,
                    field=field_name,
                    message="Valid URL format",
                    value=value,
                ))
        return results

    def validate_length(
        self,
        record: Dict[str, Any],
        max_lengths: Optional[Dict[str, int]] = None,
        min_lengths: Optional[Dict[str, int]] = None,
    ) -> List[ValidationResult]:
        """Check string content length (character count)."""
        results = []
        max_lens = {**self.max_lengths, **(max_lengths or {})}
        min_lens = {**self.min_lengths, **(min_lengths or {})}
        for field_name, max_len in max_lens.items():
            value = record.get(field_name)
            if value is None:
                continue
            s = value if isinstance(value, str) else str(value)
            if len(s) > max_len:
                results.append(ValidationResult(
                    valid=False,
                    field=field_name,
                    message=f"Length {len(s)} exceeds max allowed {max_len}",
                    value=value,
                ))
            else:
                results.append(ValidationResult(
                    valid=True,
                    field=field_name,
                    message=f"Length {len(s)} <= {max_len}",
                    value=value,
                ))
        for field_name, min_len in min_lens.items():
            value = record.get(field_name)
            if value is None:
                results.append(ValidationResult(
                    valid=False,
                    field=field_name,
                    message=f"Field empty, does not meet min length {min_len}",
                    value=value,
                ))
                continue
            s = value if isinstance(value, str) else str(value)
            if len(s) < min_len:
                results.append(ValidationResult(
                    valid=False,
                    field=field_name,
                    message=f"Length {len(s)} below min required {min_len}",
                    value=value,
                ))
            else:
                results.append(ValidationResult(
                    valid=True,
                    field=field_name,
                    message=f"Length {len(s)} >= {min_len}",
                    value=value,
                ))
        return results

    def validate_record(
        self,
        record: Dict[str, Any],
        index: int = 0,
        custom_rules: Optional[List[Callable[[Dict[str, Any]], List[ValidationResult]]]] = None,
    ) -> RecordValidationResult:
        """Run all validation rules on one record and return summary."""
        outcome = RecordValidationResult(record_index=index, valid=True)
        all_results: List[ValidationResult] = []

        all_results.extend(self.validate_required(record))
        all_results.extend(self.validate_url(record))
        all_results.extend(self.validate_length(record))

        if custom_rules:
            for rule in custom_rules:
                all_results.extend(rule(record))

        for r in all_results:
            if not r.valid:
                outcome.add_error(r.field, r.message, r.value)
            elif "warning" in r.message.lower():
                outcome.warnings.append(r)

        return outcome

    def validate_records(
        self,
        records: List[Dict[str, Any]],
        custom_rules: Optional[List[Callable[[Dict[str, Any]], List[ValidationResult]]]] = None,
    ) -> List[RecordValidationResult]:
        """Validate multiple records."""
        return [
            self.validate_record(record, index=i, custom_rules=custom_rules)
            for i, record in enumerate(records)
        ]
