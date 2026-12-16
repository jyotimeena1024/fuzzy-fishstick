from dataclasses import dataclass

import numpy as np


@dataclass
class Alert:
    """One finding. `rows` is empty for problems of the whole batch."""
    problem: str
    column: str
    observed: str
    expected: str
    rows: np.ndarray

    @property
    def message(self) -> str:
        where = f"{len(self.rows)} row(s), first at position {self.rows[0]}" if len(self.rows) else "whole batch"
        return f"{self.problem} in {self.column} ({where}): found {self.observed}; expected {self.expected}"


def row_alert(problem, column, mask, observed, expected) -> list[Alert]:
    """observed(position) describes the first bad row."""
    rows = np.flatnonzero(np.asarray(mask))
    return [Alert(problem, column, observed(rows[0]), expected, rows)] if len(rows) else []


def batch_alert(problem, column, observed, expected) -> Alert:
    return Alert(problem, column, observed, expected, np.array([], dtype=int))
