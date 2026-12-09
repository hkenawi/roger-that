"""Import the supplied workbook while preserving evidence and natural joins.

The parser reads comments and hyperlinks in normal workbook mode, validates
explicit sheet records, resolves documented aliases, and closes the file before
returning shared in-memory data. It never modifies the source workbook."""

import uuid

from typing import cast
from pathlib import Path
from dataclasses import dataclass
from openpyxl import load_workbook
from datetime import (
    date,
    datetime,
)
from openpyxl.cell.cell import Cell
from collections.abc import Iterator
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from src.observability import trace_span
from src.observability.constants import TRACE
from src.recruiting_data.constants import (
    WORKBOOK,
    WorkbookSheet,
    WorkbookColumn,
)
from src.recruiting_data.models import (
    CoachRecord,
    MajorRecord,
    PlayerRecord,
    CollegeRecord,
    ProgramRecord,
    SourceReference,
    RecruitingDataset,
    PlayerRankingRecord,
    AcademicRankingRecord,
)

type ExcelValue = str | int | float | bool | date | datetime | None

C: type[WorkbookColumn] = WORKBOOK.columns
S: type[WorkbookSheet] = WORKBOOK.sheets


@dataclass
class WorkbookRow:
    """Keep typed raw cells at the third-party import seam."""

    number: int
    values: dict[str, ExcelValue]
    links: dict[str, str]

    def read_text(self, column: WorkbookColumn) -> str | None:
        """Read text without converting a missing value into an empty fact."""
        value: ExcelValue = self.values.get(column.value)
        if value is None:
            return None
        if isinstance(value, (date, datetime)):
            return value.isoformat()
        return str(value).strip() or None

    def read_number(self, column: WorkbookColumn) -> float | None:
        """Read a numeric observation, preserving an unknown value."""
        value: ExcelValue = self.values.get(column.value)
        if isinstance(value, (date, datetime)):
            raise ValueError(f"Expected a number in {column.value}, row {self.number}")
        return None if value is None else float(value)

    def read_rank(self, column: WorkbookColumn) -> int | str | None:
        """Keep ranking ranges as ranges rather than coercing them to a midpoint."""
        value: ExcelValue = self.values.get(column.value)
        if value is None or isinstance(value, str):
            return value
        if isinstance(value, (date, datetime)):
            raise ValueError(f"Expected a rank in {column.value}, row {self.number}")
        return int(value)


def _create_identifier(kind: str, *parts: str) -> str:
    """Create a deterministic identity from an explicit natural key."""
    return uuid.uuid5(uuid.NAMESPACE_URL, repr((kind, *parts))).hex


def _read_rows(
    workbook: Workbook,
    sheet: WorkbookSheet,
    metadata: dict[str, dict[str, str]],
) -> list[WorkbookRow]:
    """Read ordinary values plus source metadata from one sheet."""
    with trace_span(
        TRACE.spans.DATA_COLLECTION, {TRACE.attributes.COLLECTION: sheet.value}
    ) as span:
        worksheet: Worksheet = cast(Worksheet, workbook[sheet.value])
        cells: Iterator[tuple[Cell, ...]] = cast(
            Iterator[tuple[Cell, ...]],
            worksheet.iter_rows(),
        )
        header_cells: tuple[Cell, ...] = next(cells)
        headers: list[str] = [str(cell.value) for cell in header_cells]
        metadata[sheet.value] = {
            cell.coordinate: cell.comment.text
            for cell in header_cells
            if cell.comment is not None
        }
        rows: list[WorkbookRow] = []
        for number, row_cells in enumerate(cells, start=2):
            if all(cell.value is None for cell in row_cells):
                continue
            rows.append(
                WorkbookRow(
                    number=number,
                    values={
                        header: cast(ExcelValue, cell.value)
                        for header, cell in zip(headers, row_cells, strict=True)
                    },
                    links={
                        header: cell.hyperlink.target
                        for header, cell in zip(headers, row_cells, strict=True)
                        if cell.hyperlink is not None and cell.hyperlink.target
                    },
                )
            )
        span.set_attribute(TRACE.attributes.RECORD_COUNT, len(rows))
        return rows


def _reference(
    sheet: WorkbookSheet,
    row: WorkbookRow,
    column: WorkbookColumn | None = None,
) -> SourceReference:
    """Attach a stable workbook location and optional native source link."""
    return SourceReference(
        sheet=sheet.value,
        row=row.number,
        url=None
        if column is None
        else row.links.get(column.value) or row.read_text(column),
    )


def load_recruiting_data(path: Path) -> RecruitingDataset:
    """Load all seven collections with validated identities and source context."""
    with trace_span(TRACE.spans.DATA_LOAD):
        workbook: Workbook = load_workbook(path, data_only=False, read_only=False)
        metadata: dict[str, dict[str, str]] = {}
        try:
            rows: dict[WorkbookSheet, list[WorkbookRow]] = {
                sheet: _read_rows(workbook, sheet, metadata) for sheet in WorkbookSheet
            }
        finally:
            workbook.close()
        colleges: dict[str, CollegeRecord] = {}
        institution_keys: dict[tuple[str, str | None], str] = {}
        for row in rows[S.COLLEGES]:
            college: str = row.read_text(C.COLLEGE) or ""
            campus: str | None = row.read_text(C.CAMPUS)
            identifier: str = _create_identifier(
                S.COLLEGES.value, college, campus or ""
            )
            if (college, campus) in institution_keys:
                raise ValueError(f"Duplicate institution at row {row.number}")
            institution_keys[(college, campus)] = identifier
            colleges[identifier] = CollegeRecord(
                id=identifier,
                college=college,
                campus=campus,
                city=row.read_text(C.CITY),
                state=row.read_text(C.STATE),
                admit_rate=row.read_number(C.ADMIT_RATE),
                undergraduate_in_state=row.read_number(C.UG_IN),
                undergraduate_out_of_state=row.read_number(C.UG_OUT),
                graduate_in_state=row.read_number(C.GRAD_IN),
                graduate_out_of_state=row.read_number(C.GRAD_OUT),
                food_and_housing=row.read_number(C.HOUSING),
                gpa_policy=row.read_text(C.GPA),
                test_policy=row.read_text(C.TEST_POLICY),
                sat_range=row.read_text(C.SAT),
                act_range=row.read_text(C.ACT),
                website=row.read_text(C.WEBSITE),
                catalog_url=row.read_text(C.CATALOG),
                source=_reference(S.COLLEGES, row, C.WEBSITE),
            )
        programs: dict[str, ProgramRecord] = {}
        program_keys: dict[tuple[str, str], str] = {}
        for row in rows[S.TEAMS]:
            college = row.read_text(C.COLLEGE) or ""
            team: str = row.read_text(C.TEAM) or ""
            identifier = _create_identifier(S.TEAMS.value, college, team)
            if (college, team) in program_keys:
                raise ValueError(f"Duplicate program at row {row.number}")
            members: list[str] = [
                key for key, member in colleges.items() if member.college == college
            ]
            if not members:
                raise ValueError(f"Unknown institution for team at row {row.number}")
            program_keys[(college, team)] = identifier
            programs[identifier] = ProgramRecord(
                id=identifier,
                college=college,
                team=team,
                division=row.read_text(C.DIVISION) or "",
                mascot=row.read_text(C.MASCOT),
                institution_ids=members,
                player_count=int(row.read_number(C.PLAYER_COUNT) or 0),
                senior_count=int(row.read_number(C.SENIORS) or 0),
                power_six=row.read_number(C.POWER),
                first_rating=row.read_number(C.FIRST),
                third_rating=row.read_number(C.THIRD),
                sixth_rating=row.read_number(C.SIXTH),
                team_rank=row.read_rank(C.TEAM_RANK),
                ranking_division=row.read_text(C.RANK_DIVISION),
                ranking_date=row.read_text(C.RANK_DATE),
                coverage=row.read_text(C.COVERAGE),
                source=_reference(S.TEAMS, row),
            )
        players: list[PlayerRecord] = []
        player_keys: dict[tuple[str, str], str] = {}
        for row in rows[S.PLAYERS]:
            college = row.read_text(C.COLLEGE) or ""
            team = row.read_text(C.TEAM) or ""
            program_id: str = program_keys[(college, team)]
            name: str = row.read_text(C.PLAYER) or ""
            identifier = _create_identifier(S.PLAYERS.value, program_id, name)
            player_keys[(program_id, name)] = identifier
            flag: str | None = row.read_text(C.GENERATED)
            senior: str | None = row.read_text(C.SENIOR)
            players.append(
                PlayerRecord(
                    id=identifier,
                    program_id=program_id,
                    name=name,
                    class_year=row.read_text(C.CLASS_YEAR),
                    senior=None
                    if senior is None
                    else senior == WORKBOOK.labels.YES.value,
                    singles=row.read_number(C.SINGLES),
                    doubles=row.read_number(C.DOUBLES),
                    singles_generated=flag
                    in (WORKBOOK.labels.SINGLES.value, WORKBOOK.labels.BOTH.value),
                    doubles_generated=flag
                    in (WORKBOOK.labels.DOUBLES.value, WORKBOOK.labels.BOTH.value),
                    source=_reference(S.PLAYERS, row),
                )
            )
        coaches: list[CoachRecord] = []
        for row in rows[S.COACHES]:
            college = row.read_text(C.COLLEGE) or ""
            team = row.read_text(C.TEAM) or ""
            coaches.append(
                CoachRecord(
                    name=row.read_text(C.COACH) or "",
                    college=college,
                    team=team,
                    role=row.read_text(C.ROLE),
                    email=row.read_text(C.EMAIL),
                    phone=row.read_text(C.PHONE),
                    program_ids=[
                        key
                        for (school, category), key in program_keys.items()
                        if school == college
                        and (team == WORKBOOK.labels.BOTH.value or team == category)
                    ],
                    source=_reference(S.COACHES, row),
                )
            )
        majors: list[MajorRecord] = [
            MajorRecord(
                institution_id=institution_keys[
                    (row.read_text(C.COLLEGE) or "", row.read_text(C.CAMPUS))
                ],
                subject=row.read_text(C.SUBJECT) or "",
                level=row.read_text(C.LEVEL) or "",
                credential=row.read_text(C.CREDENTIAL) or "",
                source=_reference(S.MAJORS, row),
            )
            for row in rows[S.MAJORS]
        ]
        academic_rankings: list[AcademicRankingRecord] = [
            AcademicRankingRecord(
                institution_id=institution_keys.get(
                    (row.read_text(C.COLLEGE) or "", row.read_text(C.CAMPUS))
                ),
                college=row.read_text(C.COLLEGE) or "",
                campus=row.read_text(C.CAMPUS),
                category=row.read_text(C.CATEGORY) or "",
                level=row.read_text(C.LEVEL) or "",
                rank=row.read_rank(C.RANK),
                publisher=row.read_text(C.PUBLISHER) or "",
                scope=row.read_text(C.SCOPE),
                edition=row.read_text(C.EDITION),
                source_url=row.links.get(C.PUBLISHER.value),
                source=_reference(S.ACADEMIC_RANKINGS, row, C.PUBLISHER),
            )
            for row in rows[S.ACADEMIC_RANKINGS]
        ]
        aliases: dict[tuple[str, str], str] = {
            (school, alias): canonical for school, alias, canonical in WORKBOOK.aliases
        }
        unresolved: list[str] = []
        player_rankings: list[PlayerRankingRecord] = []
        for row in rows[S.PLAYER_RANKINGS]:
            college = row.read_text(C.COLLEGE) or ""
            team = row.read_text(C.TEAM) or ""
            program_id = program_keys[(college, team)]
            name = row.read_text(C.PLAYER) or ""
            partner: str | None = row.read_text(C.PARTNER)
            player_id: str | None = player_keys.get(
                (program_id, aliases.get((college, name), name))
            )
            partner_id: str | None = (
                None
                if partner is None
                else player_keys.get(
                    (program_id, aliases.get((college, partner), partner))
                )
            )
            if player_id is None or (partner is not None and partner_id is None):
                unresolved.append(
                    f"Player ranking row {row.number}: unresolved roster identity"
                )
            player_rankings.append(
                PlayerRankingRecord(
                    program_id=program_id,
                    player_id=player_id,
                    partner_id=partner_id,
                    player_name=name,
                    partner_name=partner,
                    event=row.read_text(C.EVENT) or "",
                    rank=cast(int | None, row.read_rank(C.NATIONAL_RANK)),
                    division=row.read_text(C.DIVISION),
                    ranking_date=row.read_text(C.PLAYER_RANK_DATE),
                    source=_reference(S.PLAYER_RANKINGS, row, C.SOURCE),
                )
            )
        return RecruitingDataset(
            colleges=colleges,
            programs=programs,
            players=players,
            coaches=coaches,
            majors=majors,
            academic_rankings=academic_rankings,
            player_rankings=player_rankings,
            metadata=metadata,
            counts={sheet.value: len(items) for sheet, items in rows.items()},
            unresolved_references=unresolved,
        )
