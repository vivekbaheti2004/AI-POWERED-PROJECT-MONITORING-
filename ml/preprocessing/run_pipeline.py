from pathlib import Path
import json

from pipeline import run_pipeline


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "synthetic" / "projects_synthetic.csv"
OUTPUT = ROOT / "data" / "processed" / "projects_processed.csv"
REPORT = ROOT / "data" / "processed" / "validation_report.json"


def main() -> None:
    clean, report = run_pipeline(SOURCE, OUTPUT)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(
            {
                "source_rows": report.source_rows,
                "duplicate_rows": report.duplicate_rows,
                "invalid_rows_removed": report.invalid_rows_removed,
                "missing_values_after_cleaning": report.missing_values_after_cleaning,
                "outlier_rows_flagged": report.outlier_rows_flagged,
                "clean_rows": report.clean_rows,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Wrote {len(clean)} processed rows to {OUTPUT}")
    print(f"Wrote validation report to {REPORT}")


if __name__ == "__main__":
    main()
