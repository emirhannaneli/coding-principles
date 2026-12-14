import json
from datetime import date
from decimal import Decimal

import pytest

from salesreport.cli import main
from salesreport.export import export_csv
from salesreport.loader import load_sales
from salesreport.models import Sale
from salesreport.summary import totals_by_region


def sale(region, units, price):
    return Sale(date(2026, 1, 5), region, "widget", units, Decimal(price))


def test_sale_total_is_units_times_price():
    assert sale("north", 3, "2.50").total == Decimal("7.50")


def test_totals_are_grouped_and_sorted_by_region():
    totals = totals_by_region([sale("south", 1, "1.00"), sale("north", 2, "1.50"), sale("south", 2, "1.00")])

    assert list(totals) == ["north", "south"]
    assert totals["south"] == Decimal("3.00")


def test_csv_export_writes_header_and_two_decimals(tmp_path):
    out = tmp_path / "report.csv"

    export_csv({"north": Decimal("7.5")}, out)

    assert out.read_text(encoding="utf-8").splitlines() == ["region,total", "north,7.50"]


def test_loader_names_the_bad_row(tmp_path):
    path = tmp_path / "sales.json"
    path.write_text(json.dumps([{"sold_on": "2026-01-05", "region": "n", "product": "w", "units": 1}]))

    with pytest.raises(ValueError, match="row 0"):
        load_sales(path)


def test_cli_writes_the_report(tmp_path):
    src = tmp_path / "sales.json"
    src.write_text(json.dumps([{"sold_on": "2026-01-05", "region": "north", "product": "w", "units": 2, "unit_price": "1.25"}]))
    out = tmp_path / "out.csv"

    assert main([str(src), str(out)]) == 0
    assert out.read_text(encoding="utf-8").splitlines()[1] == "north,2.50"
