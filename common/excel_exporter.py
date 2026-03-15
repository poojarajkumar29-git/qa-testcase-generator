"""
Excel/CSV export utilities for test data.
"""

import csv
from pathlib import Path

from openpyxl import Workbook


def write_csv(path: Path, text: str) -> None:
    """
    Write CSV text to a file.

    Args:
        path: Output file path
        text: CSV content as string
    """
    with path.open("w", encoding="utf-8", newline="") as f:
        f.write(text)


def write_xlsx_from_csv(csv_path: Path, xlsx_path: Path) -> None:
    """
    Convert a CSV file to an Excel (.xlsx) file.

    Args:
        csv_path: Path to the input CSV file
        xlsx_path: Path to the output XLSX file
    """
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Testcases"

    with csv_path.open("r", encoding="utf-8", newline="") as file_obj:
        reader = csv.reader(file_obj)
        for row in reader:
            sheet.append(row)

    workbook.save(xlsx_path)
