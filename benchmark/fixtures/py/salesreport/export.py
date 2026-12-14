import csv
from decimal import Decimal
from pathlib import Path


def export_csv(totals: dict[str, Decimal], path: Path) -> None:
    """Writes one `region,total` line per region, totals with two decimals."""
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["region", "total"])
        for region, total in totals.items():
            writer.writerow([region, f"{total:.2f}"])
