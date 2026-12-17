import json
import tempfile
import unittest
from pathlib import Path

from build_contoso_pbip import MODEL, NAME, ROOT, create, load


class TestLocalPowerBIOverlay(unittest.TestCase):
    def test_aggregate_only_overlay_and_original_unchanged(self):
        relative_model = Path(f"{MODEL}.SemanticModel/model.bim")
        relative_report = Path(f"{MODEL}.Report/report.json")
        v2 = ROOT/"powerbi"/MODEL
        before = [(v2/p).read_bytes() for p in (relative_model,relative_report)]
        with tempfile.TemporaryDirectory() as t:
            dest = Path(t)/"variant"
            create(dest,ROOT/"reports"/"etapa06")
            model = load(dest/relative_model)["model"]
            report = load(dest/relative_report)
            self.assertEqual(report["sections"][:3],load(v2/relative_report)["sections"])
            table=next(t for t in model["tables"] if t["name"]==NAME)
            m="\n".join(table["partitions"][0]["source"]["expression"])
            for field in ("volume_effect","mix_effect","unit_effect","new_effect","discontinued_effect","nonpositive_effect"):
                self.assertIn(field,m)
            self.assertNotIn('{8, "2009"',m)
            self.assertIn('List.Sum(Steps[Valor])-End',m)
            self.assertNotIn(NAME, str(model["relationships"]))
            self.assertEqual(table["columns"][1]["sortByColumn"],"Ordem")
            visual = json.loads(report["sections"][-1]["visualContainers"][0]["config"])
            self.assertEqual(visual["singleVisual"]["visualType"],"waterfallChart")
            v=next(m for t in model["tables"] for m in t.get("measures",[]) if m["name"]=="Receita por Unidade")
            self.assertEqual(v["expression"],"DIVIDE(CONVERT([Vendas Totais], DOUBLE), CONVERT([Unidades Vendidas], DOUBLE))")
            self.assertEqual(v["formatString"],'"US$" #,0.00')
            self.assertRaises(FileExistsError,create,dest,ROOT/"reports"/"etapa06")
        self.assertEqual(before,[(v2/p).read_bytes() for p in (relative_model,relative_report)])