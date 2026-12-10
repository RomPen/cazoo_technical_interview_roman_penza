from datetime import date

import pytest
from knmi_site import parse_dutch_date, parse_waves

# Trimmed from KNMI's coldwave page: a header row, then cells with extra whitespace and markup.
PAGE = """
<html><body>
<table data-sortable class="table">
  <thead><tr><th>Van</th><th>tot en met</th><th>Duur<br>in dagen</th><th>Dagen<br>strenge vorst</th>
  <th>Laagste<br>temperatuur °C</th><th>Datum laagste temperatuur</th></tr></thead>
  <tbody>
    <tr><td> 30 jan 2012 </td><td>08 feb 2012</td><td>10</td><td>5</td><td>-18.9</td><td>04 feb 2012</td></tr>
    <tr><td>27 dec 1996</td><td>02 jan 1997</td><td>7</td><td><span>3</span></td><td>-13.6</td><td>01 jan 1997</td></tr>
  </tbody>
</table>
<table><tr><td>not a wave</td></tr></table>
</body></html>
"""  # noqa: E501


def test_parses_rows_and_ignores_header_and_later_tables() -> None:
    assert parse_waves(PAGE) == [
        (date(2012, 1, 30), date(2012, 2, 8), 10, 5, -18.9),
        (date(1996, 12, 27), date(1997, 1, 2), 7, 3, -13.6),
    ]


@pytest.mark.parametrize(
    ("text", "expected"),
    [("31 jul 2003", date(2003, 7, 31)), ("02 mrt 1987", date(1987, 3, 2))],
)
def test_parses_dutch_dates(text: str, expected: date) -> None:
    assert parse_dutch_date(text) == expected


def test_page_without_table_fails_loudly() -> None:
    with pytest.raises(ValueError, match="layout may have changed"):
        parse_waves("<html><body><p>Pagina niet gevonden</p></body></html>")


def test_unexpected_row_fails_loudly() -> None:
    page = "<table><tr><th>Van</th></tr><tr><td>soon</td><td>later</td></tr></table>"

    with pytest.raises(ValueError, match="Unexpected row"):
        parse_waves(page)
