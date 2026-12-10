"""Read the heatwave and coldwave lists KNMI publishes for De Bilt.

Each page holds one HTML table whose first five columns match the pipeline's output: start date,
end date (inclusive), duration in days, count of extreme days, and the extreme temperature. Dates
are written in Dutch, e.g. "31 jul 2003". Standard library only, so no test dependency is added.
"""

import ssl
from datetime import date
from html.parser import HTMLParser
from urllib.request import Request, urlopen

import certifi

HEATWAVES_URL = "https://www.knmi.nl/nederland-nu/klimatologie/lijsten/hittegolven"
COLDWAVES_URL = "https://www.knmi.nl/nederland-nu/klimatologie/lijsten/koudegolven"

DUTCH_MONTHS = {
    "jan": 1, "feb": 2, "mrt": 3, "apr": 4, "mei": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "okt": 10, "nov": 11, "dec": 12,
}  # fmt: skip

Wave = tuple[date, date, int, int, float]


class _FirstTable(HTMLParser):
    """Collect the text of each cell in the page's first table, row by row."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self._tables_seen = 0
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "table":
            self._tables_seen += 1
        elif self._tables_seen == 1 and tag == "tr":
            self.rows.append([])
        elif self._tables_seen == 1 and tag in ("td", "th"):
            self._cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._cell is not None:
            self.rows[-1].append("".join(self._cell).strip())
            self._cell = None
        elif tag == "table" and self._tables_seen == 1:
            self._tables_seen = 2  # stop collecting after the first table

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)


def parse_dutch_date(text: str) -> date:
    day, month, year = text.split()
    return date(int(year), DUTCH_MONTHS[month.lower()], int(day))


def parse_waves(html: str) -> list[Wave]:
    """Turn a KNMI list page into wave rows, failing loudly if the page layout has changed."""
    parser = _FirstTable()
    parser.feed(html)
    body = [row for row in parser.rows[1:] if row]  # the first row is the header
    if not body:
        raise ValueError("No wave table found; KNMI's page layout may have changed")
    try:
        return [
            (
                parse_dutch_date(row[0]),
                parse_dutch_date(row[1]),
                int(row[2]),
                int(row[3]),
                float(row[4]),
            )
            for row in body
        ]
    except (IndexError, KeyError, ValueError) as error:
        raise ValueError(f"Unexpected row in KNMI's table: {error}") from error


def fetch_waves(url: str, timeout: float = 20.0) -> list[Wave]:
    # Verify HTTPS against certifi's CA bundle rather than the system's, so the test works on
    # machines whose Python has no CA certificates set up (e.g. the python.org macOS installer).
    context = ssl.create_default_context(cafile=certifi.where())
    request = Request(url, headers={"User-Agent": "heatwaves-integration-test"})
    with urlopen(request, timeout=timeout, context=context) as response:
        return parse_waves(response.read().decode("utf-8"))
