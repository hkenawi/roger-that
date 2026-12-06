"""Expose validated recruiting evidence through a small lookup interface.

Workbook parsing and identity normalization stay inside this module; callers
receive typed snapshot records without depending on spreadsheet coordinates."""

from src.recruiting_data.workbook import load_recruiting_data

__all__: list[str] = ["load_recruiting_data"]
