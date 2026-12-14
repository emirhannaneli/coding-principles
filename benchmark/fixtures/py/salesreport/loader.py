import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from salesreport.models import Sale


def load_sales(path: Path) -> list[Sale]:
    """Reads a JSON array of sale objects; raises ValueError naming the bad row."""
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    sales = []
    for index, row in enumerate(rows):
        try:
            sales.append(
                Sale(
                    sold_on=date.fromisoformat(row["sold_on"]),
                    region=row["region"],
                    product=row["product"],
                    units=int(row["units"]),
                    unit_price=Decimal(str(row["unit_price"])),
                )
            )
        except (KeyError, ValueError) as error:
            raise ValueError(f"row {index}: {error}") from error
    return sales
