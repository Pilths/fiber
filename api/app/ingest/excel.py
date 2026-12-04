"""Parse the Reservation workbook into row results.

Reads only; never raises on a row.
"""
import itertools
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

import openpyxl
from openpyxl.utils.datetime import from_excel

from app.ingest import checks
from app.ingest.checks import blank, clean, norm

ANCHOR = "segment"  # the header that finds the header row
SRF_HEADERS = ("srf id",)
OPPORTUNITY_HEADERS = ("opportunity id",)  # optional column


@dataclass
class RowResult:
    sheet: str
    row_number: int
    raw: dict[str, Any]
    parsed: dict[str, Any] = field(default_factory=dict)
    status: str = "ready"
    reason: str | None = None


def _json(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _date(value: Any) -> date | None:
    if blank(value):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float)):
        return from_excel(value).date()
    return date.fromisoformat(str(value).strip())


def _text(value: Any) -> str | None:
    if blank(value):
        return None
    return str(value).strip()


def _header_text(value: Any) -> str:
    if blank(value):
        return ""
    return " ".join(str(clean(value)).split())


def _merged_values(ws: Any) -> dict[tuple[int, int], Any]:
    """Every cell of a merged range, mapped to the value of its top-left cell."""
    merged: dict[tuple[int, int], Any] = {}
    for cell_range in ws.merged_cells.ranges:
        value = ws.cell(cell_range.min_row, cell_range.min_col).value
        rows = range(cell_range.min_row, cell_range.max_row + 1)
        columns = range(cell_range.min_col, cell_range.max_col + 1)
        for position in itertools.product(rows, columns):
            merged[position] = value
    return merged


def _read(ws: Any, header_row: int) -> tuple[list[str], list[tuple[int, list[Any]]]]:
    """Header texts and (row number, values), with merged cells filled from their top-left cell."""
    merged = _merged_values(ws)
    rows = []
    for cells in ws.iter_rows(min_row=header_row):
        values = [merged.get((cell.row, cell.column), cell.value) for cell in cells]
        rows.append((cells[0].row, values))
    if not rows:
        return [], []
    headers = [_header_text(value) for value in rows[0][1]]
    return headers, rows[1:]


def _sheet(wb: Any, name: str) -> Any:
    for ws in wb.worksheets:
        if norm(ws.title) == norm(name):
            return ws
    return None


def _header_row(ws: Any, anchor: str) -> int | None:
    """Number of the first row, top to bottom, that holds the anchor header in any column.

    None when no row does.
    """
    for cells in ws.iter_rows():
        if any(not blank(cell.value) and norm(cell.value) == anchor for cell in cells):
            return cells[0].row
    return None


def _row(
    sheet: str, row_number: int, headers: list[str], values: list[Any]
) -> tuple[RowResult, dict[str, Any]]:
    raw = {header: _json(value) for header, value in zip(headers, values) if header}
    fields = {norm(header): clean(value) for header, value in zip(headers, values) if header}
    return RowResult(sheet, row_number, raw), fields


def _finish(row: RowResult, reasons: list[str], reject: bool = False) -> None:
    row.reason = "; ".join(reasons) or None
    if reject:
        row.status = "rejected"
    elif reasons:
        row.status = "needs_review"
    else:
        row.status = "ready"


def _guard(row: RowResult, parse: Any, *args: Any) -> None:
    try:
        parse(*args)
    except Exception as error:  # noqa: BLE001  a bad row never stops the import
        row.parsed = {}
        row.status = "needs_review"
        row.reason = f"could not parse row: {type(error).__name__}: {error}"


def _reservations(ws: Any, known: set[str]) -> list[RowResult]:
    # Segment is the anchor header; other columns sit beside it
    headers, rows = _read(ws, _header_row(ws, ANCHOR) or 1)
    out: list[RowResult] = []
    for row_number, values in rows:
        if all(blank(value) for value in values):
            continue
        row, fields = _row("Reservation", row_number, headers, values)
        _guard(row, _reservation, row, fields, known)
        out.append(row)
    return out


def _core_count(count: Any) -> int | None:
    """A whole number of 1 or more, else None."""
    try:
        number = float(str(count).strip())
    except ValueError:
        return None
    if number < 1 or number != int(number):
        return None
    return int(number)


def _first(fields: dict[str, Any], headers: tuple[str, ...]) -> str | None:
    return _text(next((fields[header] for header in headers if header in fields), None))


def _required_date(fields: dict[str, Any], reasons: list[str]) -> date | None:
    value = fields.get(norm("Request date"))
    if blank(value):
        reasons.append("Request date is blank")
        return None
    try:
        return _date(value)
    except ValueError:
        reasons.append(f"cannot read Request date '{value}'")
        return None


def _reservation(row: RowResult, fields: dict[str, Any], known: set[str]) -> None:
    reasons: list[str] = []
    parsed: dict[str, Any] = {}
    row.parsed = parsed

    parsed["srf_id"] = _first(fields, SRF_HEADERS)
    if parsed["srf_id"] is None:
        reasons.append("SRF ID is blank")

    nodes = checks.split_nodes(fields.get(norm("Segment")))
    if nodes:
        parsed["site_a"] = nodes[0]
        parsed["site_b"] = nodes[1]
        if why := checks.check_known_sites(nodes[:2], known):
            reasons.append(why)
    else:
        reasons.append("Segment is not in the form SITE-SITE")

    # every row is a count-only reservation; legacy columns stay raw (ports are added by hand later)
    count = fields.get(norm("No of core requested"))
    parsed["unassigned_cores"] = 0
    if blank(count):
        reasons.append("No of core requested is blank")
    else:
        cores = _core_count(count)
        if cores is None:
            reasons.append(f"No of core requested '{count}' is not a whole number of 1 or more")
        else:
            parsed["unassigned_cores"] = cores

    parsed["planned_date"] = _required_date(fields, reasons)
    parsed["planner"] = _text(fields.get(norm("Planner")))
    if parsed["planner"] is None:
        reasons.append("Planner is blank")
    parsed["customer"] = _text(fields.get(norm("Customer")))
    if parsed["customer"] is None:
        reasons.append("Customer is blank")

    parsed["remark"] = _text(fields.get(norm("Remark")))
    parsed["port_info_excel"] = _text(fields.get(norm("Port info (legacy)")))
    parsed["legacy_core_assignment"] = _text(fields.get(norm("Core assignment (legacy)")))
    parsed["opportunity_id"] = _first(fields, OPPORTUNITY_HEADERS)

    # not in the template; the evaluate step still reads these until step B removes the flags
    parsed["group_label"] = None
    parsed["additional"] = False
    _finish(row, reasons)


def _reservation_sheet(wb: Any) -> Any:
    """The sheet named Reservation, else the first sheet with a Segment column, else None."""
    ws = _sheet(wb, "Reservation")
    if ws is not None:
        return ws
    for candidate in wb.worksheets:
        if _header_row(candidate, ANCHOR):
            return candidate
    return None


def parse_reservation_workbook(path: Any) -> tuple[list[RowResult], list[str]]:
    """Reservation sheet only (the site master comes from its own upload).

    Returns rows and the names of the sheets left out. Site codes are not judged here: the upload checks them
    against the database.
    """
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = _reservation_sheet(wb)
    if ws is None:
        raise ValueError("no Reservation sheet found, and no sheet has a Segment column")
    left_out = [other.title for other in wb.worksheets if other is not ws]
    return _reservations(ws, set()), left_out
