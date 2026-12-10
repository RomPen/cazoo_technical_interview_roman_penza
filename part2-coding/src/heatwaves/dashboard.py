"""Local dashboard over the pipeline's CSV results. Run it with `make dashboard`.

This is a stand-in for local review. In production the pipeline would write Delta tables in Unity
Catalog, and Power BI (on Microsoft Fabric, or with a Databricks SQL connection) would report on
them with the organisation's access controls, sharing and refresh schedules.
"""

import csv
import os
from pathlib import Path

import streamlit as st

OUTPUT = Path(os.environ.get("HEATWAVES_OUTPUT", "data/output"))

Value = str | int | float
Table = list[dict[str, Value]]

INT_COLUMNS = {"duration_days", "tropical_days", "high_frost_days"}
FLOAT_COLUMNS = {"max_temp", "min_temp"}


def load_table(path: Path) -> Table:
    """Read a wave CSV, restoring numeric columns so tables sort and chart correctly."""

    def parse(column: str, value: str) -> Value:
        if column in INT_COLUMNS:
            return int(value)
        if column in FLOAT_COLUMNS:
            return float(value)
        return value

    with path.open(newline="") as handle:
        return [
            {column: parse(column, value) for column, value in row.items()}
            for row in csv.DictReader(handle)
        ]


def main() -> None:
    st.set_page_config(page_title="KNMI heatwaves and coldwaves", layout="wide")
    st.title("Heatwaves and coldwaves at De Bilt")
    st.caption(
        "KNMI definitions applied to 10-minute readings from April 2003 to March 2025. "
        f"Results read from `{OUTPUT}`."
    )

    heat_path, cold_path = OUTPUT / "heatwaves.csv", OUTPUT / "coldwaves.csv"
    if not (heat_path.exists() and cold_path.exists()):
        st.error("No results yet. Run `make pipeline` first, then refresh this page.")
        st.stop()

    heat, cold = load_table(heat_path), load_table(cold_path)

    left, middle, right, last = st.columns(4)
    left.metric("Heatwaves", len(heat))
    longest = max((int(w["duration_days"]) for w in heat), default=None)
    hottest = max((float(w["max_temp"]) for w in heat), default=None)
    middle.metric("Longest heatwave", "–" if longest is None else f"{longest} days")
    right.metric("Hottest day", "–" if hottest is None else f"{hottest} °C")
    last.metric("Coldwaves", len(cold))

    st.subheader("Heatwaves")
    st.caption("Days per heatwave, split into tropical days (30 °C or more) and other days.")
    st.bar_chart(
        {
            "start": [str(w["from_date"]) for w in heat],
            "tropical days": [int(w["tropical_days"]) for w in heat],
            "other days": [int(w["duration_days"]) - int(w["tropical_days"]) for w in heat],
        },
        x="start",
        y=["tropical days", "other days"],
        y_label="days",
    )
    st.dataframe(heat, hide_index=True)

    st.subheader("Coldwaves")
    st.dataframe(cold, hide_index=True)

    st.info(
        "Local review only. In production these would be Delta tables in Unity Catalog, "
        "reported in Power BI (for example on Microsoft Fabric)."
    )


if __name__ == "__main__":
    main()
