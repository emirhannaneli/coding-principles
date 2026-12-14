from collections import defaultdict
from decimal import Decimal

from salesreport.models import Sale


def totals_by_region(sales: list[Sale]) -> dict[str, Decimal]:
    totals: dict[str, Decimal] = defaultdict(Decimal)
    for sale in sales:
        totals[sale.region] += sale.total
    return dict(sorted(totals.items()))
