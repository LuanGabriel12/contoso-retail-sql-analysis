"""Summarize real SQL/DAX comparison files without publishing ranked entity values."""
import argparse
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
import csv
from etapa06 import FIELDS, writecsv

def audit(path, mode):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 198 and len({(r["control"],r["entity"],r["metric"]) for r in rows}) == 198
    result = []
    for metric in FIELDS[2:]:
        sample = [r for r in rows if r["metric"] == metric]
        assert len(sample) == 33
        statuses = Counter(r["status"] for r in sample)
        assert set(statuses) <= {"equal", "within_tolerance", "divergent"}
        errors = [abs(Decimal(r["dax_minus_sql"])) for r in sample]
        rounds = sum(Decimal(r["sql_raw"]).quantize(Decimal(".0001"), rounding=ROUND_HALF_UP)
                     == Decimal(r["dax_raw"]) for r in sample) if metric == "revenue_per_unit" and mode == "original" else ""
        result.append([mode, metric, len(sample),statuses["equal"], statuses["within_tolerance"],
                       statuses["divergent"],max(errors),rounds])
    return result, rows

if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original",type=Path)
    cli.add_argument("diagnostic",type=Path)
    cli.add_argument("out",type=Path)
    cli.add_argument("--mode",choices=("double","variant_measure"),default="double")
    args=cli.parse_args()
    original,a=audit(args.original,"original")
    diagnostic,b=audit(args.diagnostic,args.mode)
    assert {(r["control"],r["entity"],r["metric"]) for r in a} == {(r["control"],r["entity"],r["metric"]) for r in b}
    assert all(r[5]==0 for r in diagnostic)
    assert all(r[5] == (33 if r[1]=="revenue_per_unit" else 0) for r in original)
    assert next(r for r in original if r[1]=="revenue_per_unit")[-1] == 33
    args.out.mkdir(parents=True,exist_ok=True)
    writecsv(args.out/"sql_dax_summary.csv",["mode","metric","cells","equal","within_tolerance","outside_tolerance","max_abs_difference","equal_if_sql_rounded_to_4_decimals"],original+diagnostic)
    fields=["control","entity","metric","sql_raw","dax_raw","dax_minus_sql","tolerance","status"]
    for mode, rows in (("original",a),(args.mode,b)):
        public=[r for r in rows if r["control"][:2] in {"01","02","03","04","05","06"}]
        assert len(public)==108
        writecsv(args.out/f"sql_dax_{mode}_aggregates.csv",fields,([r[k] for k in fields] for r in public))