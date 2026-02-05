# Data Cleaning and Validation Pipeline

A pipeline for data cleaning, validation, and quality reporting. Reads JSON input, cleans and validates records, and outputs statistical reports.

## Features

1. **Data Cleaning (cleaner.py)**
   - Strip leading/trailing and collapse internal whitespace
   - Remove HTML tags and decode common entities
   - Standardize dates to `YYYY-MM-DD`
   - Normalize empty strings to `null`
   - Clean URLs (trim, lowercase, add scheme if missing)

2. **Data Validation (validator.py)**
   - Required field checks
   - URL format validation
   - Content length checks (max/min characters)
   - Custom validation rules supported

3. **Quality Report (report_generator.py)**
   - Validation pass rate, error/warning counts
   - Error count per field
   - Field-level stats (non-empty, empty, sample value)
   - Text and JSON report output

## Project Structure

```
data-cleaning-pipeline/
├── cleaner.py          # Data cleaning
├── validator.py        # Data validation
├── report_generator.py # Quality reports
├── pipeline.py         # Main pipeline (clean → validate → report)
├── config.py           # Default config (fields, lengths, etc.)
├── sample_data.json    # Sample data
├── requirements.txt    # Dependencies (stdlib only)
└── README.md
```

## Requirements

- Python 3.8+

No third-party packages; standard library only.

## Usage

### Command line

Default: read `sample_data.json`, write cleaned data and reports:

```bash
python pipeline.py
```

Specify input, output, and report paths:

```bash
python pipeline.py sample_data.json -o cleaned_data.json -r quality_report --report-format both
```

Arguments:

- `input`: Input JSON file (default: `sample_data.json`)
- `-o, --output`: Output path for cleaned JSON (default: `cleaned_data.json`)
- `-r, --report`: Report output path without extension (default: `quality_report`)
- `--report-format`: `text` / `json` / `both` (default: `both`)

### In code

```python
from pipeline import run_pipeline, load_json

# Run full pipeline
cleaned, report = run_pipeline(
    input_path="sample_data.json",
    output_cleaned_path="cleaned_data.json",
    output_report_path="quality_report",
    report_format="both",
)

# Cleaning only
from cleaner import DataCleaner
cleaner = DataCleaner()
cleaned = cleaner.clean_records(records, date_fields=["created_at"], url_fields=["url"])

# Validation only
from validator import DataValidator
validator = DataValidator(required_fields=["id", "title"], url_fields=["url"], max_lengths={"title": 200})
results = validator.validate_records(cleaned)

# Report only
from report_generator import ReportGenerator
gen = ReportGenerator(total_records=len(cleaned), validation_results=results)
print(gen.generate_text_report())
```

## Configuration

Edit `config.py` to change:

- `DATE_FIELDS`: Field names to standardize as dates
- `URL_FIELDS`: Fields to clean/validate as URLs
- `REQUIRED_FIELDS`: Required field names
- `MAX_LENGTHS` / `MIN_LENGTHS`: Max/min character length per field

## Input Format

- JSON file can be an **array**: `[{ ... }, { ... }]`
- Or an **object**: `{ "data": [{ ... }, { ... }] }`

Each record is a key-value object; field names should match the config for cleaning and validation.

## Output

- **Cleaned data**: Same structure as input, with cleaned and standardized fields.
- **Text report**: e.g. `quality_report.txt`, with summary and optional record details.
- **JSON report**: e.g. `quality_report.json`, with `validation_summary`, `field_stats`, `invalid_record_details`, etc.

## Sample Data

`sample_data.json` includes:

- Records with leading/trailing spaces, HTML, multiple date formats, URLs needing a scheme
- Records with missing required fields or invalid URL format
- A record with an overly long title (to trigger length validation)

Run the pipeline and compare `cleaned_data.json` and the reports to see cleaning and validation results.
