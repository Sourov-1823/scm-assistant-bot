# -*- coding: utf-8 -*-
"""
Offline re-derivation of the 5 SCM Assistant sample answers from the CSV.

Run:
    python3 verify_answers.py

No third-party dependencies required (standard library only).
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

CSV_PATH = Path(__file__).parent / "data" / "supplier_performance_data.csv"


def load_rows(path: Path) -> list[dict]:
    if not path.is_file():
        sys.exit(f"CSV not found at {path}")
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def q1_tier3_active_disruption(rows: list[dict]) -> list[str]:
    """Tier-3 + High Risk + active disruption flag (i.e. Active_Disruptions != 'None')."""
    names = set()
    for r in rows:
        if (
            r["Contract_Tier"].strip() == "Tier-3"
            and r["Risk_Level"].strip() == "High"
            and r["Active_Disruptions"].strip() != "None"
        ):
            names.add(r["Supplier_Name"].strip())
    return sorted(names)


def q2_volume_rebate(rows: list[dict]) -> list[str]:
    """Policy Sec. 4.2: Tier-1 + per-supplier avg OTD>=93 + avg Defect<0.5 + avg Sustainability>=85."""
    by_supplier: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_supplier[r["Supplier_Name"].strip()].append(r)

    qualifying = []
    for name, recs in by_supplier.items():
        if not all(rec["Contract_Tier"].strip() == "Tier-1" for rec in recs):
            continue
        n = len(recs)
        avg_otd = sum(float(r["OTD_Rate_Pct"]) for r in recs) / n
        avg_def = sum(float(r["Defect_Rate_Pct"]) for r in recs) / n
        avg_sus = sum(float(r["Sustainability_Score"]) for r in recs) / n
        if avg_otd >= 93.0 and avg_def < 0.5 and avg_sus >= 85.0:
            qualifying.append(name)
    return sorted(qualifying)


def q3_region_concentration(rows: list[dict]) -> tuple[str, float, float, float]:
    """Region with the largest total PO_Value_USD, and its share of total spend."""
    region_total: dict[str, float] = defaultdict(float)
    for r in rows:
        region_total[r["Region"].strip()] += float(r["PO_Value_USD"])
    total = sum(region_total.values())
    top_region, top_value = max(region_total.items(), key=lambda kv: kv[1])
    share_pct = (top_value / total) * 100 if total else 0.0
    return top_region, top_value, total, share_pct


def q4_swl_suppliers(rows: list[dict]) -> list[str]:
    """Policy Sec. 3.4: any supplier with Compliance Score < 60."""
    return sorted({r["Supplier_Name"].strip() for r in rows if float(r["Compliance_Score"]) < 60})


def q5_category_defect(rows: list[dict]) -> list[tuple[str, float, int]]:
    """Average defect rate per Product_Category, sorted desc."""
    by_cat: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        by_cat[r["Product_Category"].strip()].append(float(r["Defect_Rate_Pct"]))
    return sorted(
        [(c, sum(v) / len(v), len(v)) for c, v in by_cat.items()],
        key=lambda x: -x[1],
    )


def main() -> int:
    rows = load_rows(CSV_PATH)
    print(f"Loaded {len(rows)} purchase orders, "
          f"{len({r['Supplier_ID'] for r in rows})} unique suppliers.\n")

    print("Q1 - Tier-3 suppliers with active disruption AND High Risk")
    for n in q1_tier3_active_disruption(rows):
        print(f"  * {n}")

    print("\nQ2 - Volume Rebate qualifying suppliers (Tier-1 avg metrics)")
    rebate = q2_volume_rebate(rows)
    print(f"  count={len(rebate)}")
    for n in rebate:
        print(f"  * {n}")

    print("\nQ3 - Region concentration")
    top, val, total, pct = q3_region_concentration(rows)
    print(f"  {top}: ${val:,.2f} of ${total:,.2f} total ({pct:.2f}% of spend)")
    print(f"  Breaches 45% concentration cap? {'YES' if pct > 45 else 'NO'}")

    print("\nQ4 - SWL suppliers (Compliance Score < 60)")
    swl = q4_swl_suppliers(rows)
    print(f"  count={len(swl)}")
    for n in swl:
        print(f"  * {n}")

    print("\nQ5 - Average defect rate by product category")
    for cat, avg, n in q5_category_defect(rows):
        print(f"  * {cat}: {avg:.2f}% across {n} POs")

    return 0


if __name__ == "__main__":
    sys.exit(main())
