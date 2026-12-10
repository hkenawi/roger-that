"""Group recruiting divisions without discarding a program's original status.

Profile choices and discovery share five division groups. Source qualifiers such
as provisional and reclassifying remain in program evidence but do not create
separate filters. Legacy NCAA names and short D1/D2/D3 names resolve identically."""

from enum import StrEnum
from dataclasses import dataclass


class DivisionGroup(StrEnum):
    """Identify the five supported recruiting groups using existing profile values."""

    D1 = "NCAA DI"
    D2 = "NCAA DII"
    D3 = "NCAA DIII"
    NAIA = "NAIA"
    NJCAA = "NJCAA"


@dataclass(frozen=True)
class DivisionVocabulary:
    """Own canonical groups and accepted numeric NCAA abbreviations."""

    groups: type[DivisionGroup] = DivisionGroup
    aliases: tuple[tuple[str, DivisionGroup], ...] = (
        ("D1", DivisionGroup.D1),
        ("NCAAD1", DivisionGroup.D1),
        ("D2", DivisionGroup.D2),
        ("NCAAD2", DivisionGroup.D2),
        ("D3", DivisionGroup.D3),
        ("NCAAD3", DivisionGroup.D3),
    )


DIVISIONS: DivisionVocabulary = DivisionVocabulary()


def normalize_division_group(division: str) -> str:
    """Map status variants and NJCAA subdivisions to their recruiting group."""
    label: str = division.strip()
    token: str = "".join(label.split("(", 1)[0].upper().split())
    for group in DIVISIONS.groups:
        if token == "".join(group.value.split()):
            return group.value
    for alias, group in DIVISIONS.aliases:
        if token == alias:
            return group.value
    if token.startswith(DIVISIONS.groups.NJCAA.value):
        return DIVISIONS.groups.NJCAA.value
    return label
