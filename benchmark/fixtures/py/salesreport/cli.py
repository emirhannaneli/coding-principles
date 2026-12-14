import argparse
from pathlib import Path

from salesreport.export import export_csv
from salesreport.loader import load_sales
from salesreport.summary import totals_by_region


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Total sales per region.")
    parser.add_argument("sales_file", type=Path, help="JSON file with the sales")
    parser.add_argument("output", type=Path, help="where to write the report")
    args = parser.parse_args(argv)

    try:
        sales = load_sales(args.sales_file)
    except ValueError as error:
        parser.error(str(error))
    export_csv(totals_by_region(sales), args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
