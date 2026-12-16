"""Independent Decimal oracle on small fixtures; does not execute T-SQL."""
import csv
import tempfile
import unittest
from decimal import Decimal as D
from pathlib import Path
from etapa06 import REF, FIELDS, build, calc, compare

ZERO=D(0)

def shift(groups):
    """Use exact-share formula, rather than the SQL implementation's algebra."""
    common=[(q0,q1,D(r0),D(r1)) for q0,q1,r0,r1 in groups
            if q0 is not None and q1 is not None and q0>0 and q1>0]
    q0=sum(D(g[0]) for g in common); q1=sum(D(g[1]) for g in common)
    volume=mix=unit=ZERO
    if common:
        for b,n,r0,r1 in common:
            s0,s1=D(b)/q0,D(n)/q1
            p0,p1=r0/b,r1/n
            volume+=(q1-q0)*s0*p0;mix+=q1*(s1-s0)*p0;unit+=q1*s1*(p1-p0)
    new=discontinued=nonpositive=ZERO
    for b,n,r0,r1 in groups:
        delta=D(r1 or 0)-D(r0 or 0)
        if (b is not None and b<=0) or (n is not None and n<=0): nonpositive+=delta
        elif b is None:new+=delta
        elif n is None:discontinued+=delta
    return volume,mix,unit,new,discontinued,nonpositive

class DecimalOracleTests(unittest.TestCase):
    def assert_bridge(self,groups,expect):
        effects=shift(groups)
        for left,right in zip(effects,expect,strict=True):
            self.assertLess(abs(left-D(right)),D("1e-9"))
        delta=sum(D(row[3] or 0)-D(row[2] or 0) for row in groups)
        self.assertLess(abs(sum(effects)-delta),D("1e-9"))

    def test_pure_volume(self): self.assert_bridge([(10,20,100,200),(20,40,400,800)],(500,0,0,0,0,0))
    def test_pure_mix(self): self.assert_bridge([(10,20,100,200),(20,10,400,200)],(0,-100,0,0,0,0))
    def test_pure_unit(self): self.assert_bridge([(10,10,100,130),(20,20,400,380)],(0,0,10,0,0,0))
    def test_entry(self): self.assert_bridge([(None,10,None,150)],(0,0,0,150,0,0))
    def test_exit(self): self.assert_bridge([(10,None,150,None)],(0,0,0,0,-150,0))
    def test_nonpositive(self): self.assert_bridge([(0,10,8,100),(-2,2,-12,15)],(0,0,0,0,0,119))
    def test_combination(self):
        self.assert_bridge([(10,20,100,240),(10,10,200,180),(None,4,None,25),(5,None,12,None)],(150,-50,20,25,-12,0))
    def test_precision(self): self.assert_bridge([(3,7,10,23)],("13.333333333333",0,"-.333333333333",0,0,0))

    def test_historical_reference_does_not_claim_runtime(self):
        r0,_,q0=REF[2008]; r1,_,q1=REF[2009]
        vol,unit=calc(r0,r1,q0,q1)
        self.assertEqual((vol+unit).quantize(D(".0001")),D("-370750415.5018"))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); build(p,p/"index.html")
            self.assertIn("sem reexecução da base",(p/"index.html").read_text(encoding="utf-8"))
            self.assertFalse((p/"bridge_scopes.csv").exists())

    def test_dax_deltas_unrounded_and_missing_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for path, rows in [
                (root/"sql.csv",[["01-total","all","1.0000","0.3","3","0.7","0.333333333333","0.7"],
                                  ["07-top-store","10","1","0","1","1","1","1"]]),
                (root/"dax.csv",[["01-total","all","1.0001","0.3","4","0.7","0.3333333333331","0.7"]])
            ]:
                with path.open("w",encoding="utf-8",newline="") as f:
                    t=csv.writer(f);t.writerow(FIELDS);t.writerows(rows)
            statuses={(r[0],r[2]):(r[5],r[-1]) for r in compare(root/"sql.csv",root/"dax.csv",root/"out.csv")}
            self.assertEqual(statuses["01-total","revenue"],(D(".0001"),"within_tolerance"))
            self.assertEqual(statuses["01-total","units"],(D("1"),"divergent"))
            self.assertEqual(statuses["01-total","revenue_per_unit"],(D("0.0000000000001"),"within_tolerance"))
            self.assertEqual(statuses["07-top-store","revenue"],(None,"missing_key"))

if __name__ == "__main__":
    unittest.main()
