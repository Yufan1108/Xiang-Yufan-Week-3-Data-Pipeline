"""
Data cleaning module.
Strip whitespace, remove HTML tags, standardize dates, etc.
"""

import re
from datetime import datetime
from typing import Any, Dict, List, Optional


class DataCleaner:
    """Data cleaner."""

    # Common date format patterns
    DATE_PATTERNS = [
        (r"(\d{4})-(\d{2})-(\d{2})", "%Y-%m-%d"),
        (r"(\d{4})/(\d{2})/(\d{2})", "%Y/%m/%d"),
        (r"(\d{2})-(\d{2})-(\d{4})", "%d-%m-%Y"),
        (r"(\d{2})/(\d{2})/(\d{4})", "%d/%m/%Y"),
        (r"(\d{4})\.(\d{2})\.(\d{2})", "%Y.%m.%d"),
        (r"(\d{8})", "%Y%m%d"),  # 20240203
    ]

    OUTPUT_DATE_FORMAT = "%Y-%m-%d"

    @staticmethod
    def strip_whitespace(value: Any) -> Any:
        """Strip leading/trailing and collapse internal whitespace."""
        if value is None:
            return value
        if isinstance(value, str):
            return " ".join(value.strip().split())
        if isinstance(value, dict):
            return {k: DataCleaner.strip_whitespace(v) for k, v in value.items()}
        if isinstance(value, list):
            return [DataCleaner.strip_whitespace(item) for item in value]
        return value

    @staticmethod
    def remove_html_tags(value: Any) -> Any:
        """Remove HTML tags and decode common entities."""
        if value is None:
            return value
        if isinstance(value, str):
            clean = re.sub(r"<[^>]+>", "", value)
            clean = clean.replace("&nbsp;", " ").replace("&amp;", "&")
            clean = clean.replace("&lt;", "<").replace("&gt;", ">")
            clean = clean.replace("&quot;", '"').replace("&#39;", "'")
            return " ".join(clean.split())
        if isinstance(value, dict):
            return {k: DataCleaner.remove_html_tags(v) for k, v in value.items()}
        if isinstance(value, list):
            return [DataCleaner.remove_html_tags(item) for item in value]
        return value

    @staticmethod
    def standardize_date(value: Any, output_format: Optional[str] = None) -> Any:
        """Standardize date to YYYY-MM-DD format."""
        if value is None or value == "":
            return value
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            try:
                dt = datetime.fromtimestamp(value)
                fmt = output_format or DataCleaner.OUTPUT_DATE_FORMAT
                return dt.strftime(fmt)
            except (ValueError, OSError):
                return value
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return value
            fmt = output_format or DataCleaner.OUTPUT_DATE_FORMAT
            for pattern, date_fmt in DataCleaner.DATE_PATTERNS:
                match = re.match(r"^" + pattern + r"$", value)
                if match:
                    try:
                        groups = match.groups()
                        if len(groups) == 3:
                            if len(groups[0]) == 4:  # year first
                                y, m, d = int(groups[0]), int(groups[1]), int(groups[2])
                            else:
                                d, m, y = int(groups[0]), int(groups[1]), int(groups[2])
                            dt = datetime(y, m, d)
                            return dt.strftime(fmt)
                        if len(groups) == 1 and len(groups[0]) == 8:
                            dt = datetime.strptime(groups[0], "%Y%m%d")
                            return dt.strftime(fmt)
                    except (ValueError, TypeError):
                        continue
            try:
                dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
                return dt.date().strftime(fmt)
            except (ValueError, TypeError):
                pass
        if isinstance(value, dict):
            return {k: DataCleaner.standardize_date(v, output_format) for k, v in value.items()}
        if isinstance(value, list):
            return [DataCleaner.standardize_date(item, output_format) for item in value]
        return value

    @staticmethod
    def normalize_empty(value: Any) -> Any:
        """Normalize empty string or whitespace-only to None."""
        if isinstance(value, str) and value.strip() == "":
            return None
        if isinstance(value, dict):
            return {k: DataCleaner.normalize_empty(v) for k, v in value.items()}
        if isinstance(value, list):
            return [DataCleaner.normalize_empty(item) for item in value]
        return value

    @staticmethod
    def clean_url(value: Any) -> Any:
        """Clean URL: trim, lowercase, add scheme if missing."""
        if value is None:
            return value
        if isinstance(value, str):
            url = value.strip().lower()
            if url and not re.match(r"^[a-z][a-z0-9+.-]*://", url):
                url = "https://" + url
            return url
        if isinstance(value, dict):
            return {k: DataCleaner.clean_url(v) for k, v in value.items()}
        if isinstance(value, list):
            return [DataCleaner.clean_url(item) for item in value]
        return value

    def clean_record(
        self,
        record: Dict[str, Any],
        *,
        strip_whitespace_fields: Optional[List[str]] = None,
        remove_html_fields: Optional[List[str]] = None,
        date_fields: Optional[List[str]] = None,
        url_fields: Optional[List[str]] = None,
        normalize_empty_fields: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Clean a single record. If field lists are not given, applies
        cleaning to all string values (except date_fields, which must be set).
        """
        result = dict(record)
        all_keys = set(result.keys())

        if strip_whitespace_fields is None:
            strip_whitespace_fields = list(all_keys)
        if remove_html_fields is None:
            remove_html_fields = list(all_keys)
        if normalize_empty_fields is None:
            normalize_empty_fields = list(all_keys)
        if date_fields is None:
            date_fields = []
        if url_fields is None:
            url_fields = []

        for key in all_keys:
            val = result.get(key)
            if key in strip_whitespace_fields and isinstance(val, str):
                val = DataCleaner.strip_whitespace(val)
            if key in remove_html_fields and isinstance(val, str):
                val = DataCleaner.remove_html_tags(val)
            if key in date_fields:
                val = DataCleaner.standardize_date(val)
            if key in url_fields:
                val = DataCleaner.clean_url(val)
            if key in normalize_empty_fields:
                val = DataCleaner.normalize_empty(val)
            result[key] = val

        return result

    def clean_records(
        self,
        records: List[Dict[str, Any]],
        **kwargs: Any,
    ) -> List[Dict[str, Any]]:
        """Clean multiple records."""
        return [self.clean_record(r, **kwargs) for r in records]
