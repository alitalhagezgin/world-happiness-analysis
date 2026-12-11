"""Locate, inspect and read the raw World Happiness Report workbook."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from analysis import config

log = logging.getLogger(__name__)


class RawDataNotFoundError(FileNotFoundError):
    """Raised when no usable WHR workbook is present in data/raw/."""


@dataclass(frozen=True)
class RawData:
    path: Path
    sheet: str
    header_row: int
    frame: pd.DataFrame


def find_raw_file(raw_dir: Path = config.RAW_DIR, preferred: Path | None = None) -> Path:
    """Return the expected workbook, or the single .xlsx in raw_dir as a fallback."""
    preferred = preferred or raw_dir / config.RAW_FILE.name
    if preferred.exists():
        return preferred
    candidates = sorted(p for p in raw_dir.glob("*.xlsx") if not p.name.startswith("~$"))
    if len(candidates) == 1:
        log.warning("%s not found; falling back to %s", preferred.name, candidates[0].name)
        return candidates[0]
    if not candidates:
        raise RawDataNotFoundError(f"No WHR workbook found in {raw_dir}. {config.DATA_HELP}")
    names = ", ".join(p.name for p in candidates)
    raise RawDataNotFoundError(
        f"Found several .xlsx files in {raw_dir} ({names}) and none is named "
        f"{preferred.name}. Keep one, or rename the right one. {config.DATA_HELP}"
    )


def _find_header_row(preview: pd.DataFrame, max_rows: int = 15) -> int:
    """Index of the first row that contains a 'country' cell (WHR files vary)."""
    for i in range(min(max_rows, len(preview))):
        cells = preview.iloc[i].astype(str).str.lower()
        if cells.str.contains("country").any():
            return i
    raise ValueError("Could not find a header row containing a 'country' column.")


def _pick_sheet(path: Path) -> str:
    """Pick the first sheet whose header mentions a country column."""
    sheets = pd.ExcelFile(path).sheet_names
    for sheet in sheets:
        preview = pd.read_excel(path, sheet_name=sheet, header=None, nrows=15)
        try:
            _find_header_row(preview)
            return sheet
        except ValueError:
            continue
    raise ValueError(f"No sheet in {path.name} has a country column. Sheets: {sheets}")


def read_raw(path: Path) -> RawData:
    """Read the data sheet, detecting the header row and dropping empty columns."""
    sheet = _pick_sheet(path)
    preview = pd.read_excel(path, sheet_name=sheet, header=None, nrows=15)
    header_row = _find_header_row(preview)
    frame = pd.read_excel(path, sheet_name=sheet, header=header_row)
    frame = frame.loc[:, ~frame.columns.astype(str).str.startswith("Unnamed")]
    frame = frame.dropna(how="all")
    return RawData(path=path, sheet=sheet, header_row=header_row, frame=frame)


def summarize_raw(raw: RawData) -> str:
    """Human-readable summary printed before any cleaning happens."""
    df = raw.frame
    sheets = pd.ExcelFile(raw.path).sheet_names
    year_col = next((c for c in df.columns if str(c).strip().lower() == "year"), None)
    years = (
        f"{int(df[year_col].min())}-{int(df[year_col].max())} "
        f"({df[year_col].nunique()} distinct years)"
        if year_col is not None
        else "n/a"
    )
    lines = [
        f"File:        {raw.path.name}",
        f"Sheets:      {sheets}",
        f"Data sheet:  {raw.sheet!r} (header on row {raw.header_row + 1})",
        f"Shape:       {df.shape[0]} rows x {df.shape[1]} columns",
        f"Year range:  {years}",
        "Columns:",
    ]
    lines += [f"  - {c!s:<48} {df[c].dtype!s:<8} {df[c].isna().mean():6.1%} missing" for c in df]
    return "\n".join(lines)
