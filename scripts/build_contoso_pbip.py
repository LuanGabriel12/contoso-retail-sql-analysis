"""Materialize a local Desktop-only V3 PBIP variant from the unchanged V2."""
from pathlib import Path
from decimal import Decimal as D
import argparse, csv, json, shutil

ROOT = Path(__file__).resolve().parents[1]
MODEL = "Contoso_BI_V2"
NAME = "PonteRede2008_2009"

def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def save(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

def m_string(value):
    return '"' + str(value).replace('"', '""') + '"'

def verify_input(folder):
    with (folder/"annual.csv").open(encoding="utf-8-sig",newline="") as f:
        annual={int(r["ano"]):D(r["receita_usd"]) for r in csv.DictReader(f)}
    with (folder/"bridge_scopes.csv").open(encoding="utf-8-sig",newline="") as f:
        rows=[r for r in csv.DictReader(f) if r["scope"]=="category_channel"]
    if len(rows)!=1 or set(annual)!={2008,2009}:
        raise ValueError("Expected annual 2008/2009 and one category_channel bridge")
    row=rows[0]
    keys=["volume_effect","mix_effect","unit_effect","new_effect","discontinued_effect","nonpositive_effect"]
    if annual[2009]-annual[2008]!=D(row["observed_delta"]) or abs(annual[2008]+sum(D(row[k]) for k in keys)-annual[2009])>D(".0001"):
        raise ValueError("Bridge does not close")

def make_table():
    source = """let
  Load = (name as text) => Table.PromoteHeaders(Csv.Document(File.Contents(PastaAgregadosEtapa06 & "/" & name), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]), [PromoteAllScalars=true]),
  Annual = Load("annual.csv"),
  Scope = Table.SelectRows(Load("bridge_scopes.csv"), each [scope]="category_channel"){0},
  Start = Number.FromText(Table.SelectRows(Annual, each [ano]="2008"){0}[receita_usd], "en-US"),
  End = Number.FromText(Table.SelectRows(Annual, each [ano]="2009"){0}[receita_usd], "en-US"),
  N = (key as text) => Number.FromText(Record.Field(Scope, key), "en-US"),
  Steps = #table(type table [Ordem=Int64.Type, Etapa=text, Valor=number], {
    {1, "2008", Start},
    {2, "Volume", N("volume_effect")},
    {3, "Mix", N("mix_effect")},
    {4, "Receita/unidade", N("unit_effect")},
    {5, "Novos", N("new_effect")},
    {6, "Descontinuados", N("discontinued_effect")},
    {7, "Volume não positivo", N("nonpositive_effect")}
  }),
  Verify = if Number.Abs(List.Sum(Steps[Valor])-End)>0.0001
    then error "A ponte agregada não fecha com a receita de 2009."
    else Steps
in
  Verify"""
    return {
        "name":NAME,
        "columns":[
            {"name":"Ordem","dataType":"int64","sourceColumn":"Ordem","isHidden":True,"summarizeBy":"none"},
            {"name":"Etapa","dataType":"string","sourceColumn":"Etapa","sortByColumn":"Ordem","summarizeBy":"none"},
            {"name":"Valor","dataType":"double","sourceColumn":"Valor","summarizeBy":"sum","formatString":"0.00"},
        ],
        "measures":[{"name":"Receita e efeitos (USD mi)","expression":f"DIVIDE(SUM('{NAME}'[Valor]), 1000000)","formatString":"0.00"}],
        "partitions":[{"name":NAME,"mode":"import","source":{"type":"m","expression":source.splitlines()}}],
    }

def waterfall():
    def bind(kind, name):
        return {kind:{"Expression":{"SourceRef":{"Source":"bridge"}},"Property":name},"Name":f"{NAME}.{name}","NativeReferenceName":name}
    title={"text":{"expr":{"Literal":{"Value":"'Ponte 2008 → 2009 | USD milhões | Total = receita 2009'"}}},"show":{"expr":{"Literal":{"Value":"true"}}}}
    x,y,w,h=24,28,1232,640
    cfg={"name":"etapa06_native_waterfall","layouts":[{"id":0,"position":{"x":x,"y":y,"z":1,"width":w,"height":h,"tabOrder":1}}],
         "singleVisual":{"visualType":"waterfallChart","projections":{"Category":[{"queryRef":f"{NAME}.Etapa","active":True}],
         "Y":[{"queryRef":f"{NAME}.Receita e efeitos (USD mi)"}]},
         "prototypeQuery":{"Version":2,"From":[{"Name":"bridge","Entity":NAME,"Type":0}],
                           "Select":[bind("Column","Etapa"),bind("Measure","Receita e efeitos (USD mi)")],
                           "OrderBy":[{"Direction":1,"Expression":{"Column":{"Expression":{"SourceRef":{"Source":"bridge"}},"Property":"Etapa"}}}]},
         "drillFilterOtherVisuals":False,"vcObjects":{"title":[{"properties":title}]}}}
    return {"x":x,"y":y,"z":1,"width":w,"height":h,"config":json.dumps(cfg,ensure_ascii=False),"filters":"[]"}

def create(dest, aggregates):
    verify_input(aggregates)
    if dest.exists():
        raise FileExistsError(f"Refusing to overwrite {dest}")
    original=ROOT/"powerbi"/MODEL
    if original.resolve() in dest.parents:
        raise ValueError("Destination must be outside the V2 directory")
    shutil.copytree(original,dest,ignore=shutil.ignore_patterns(".pbi","*.abf","*.pbix"))
    bim=dest/f"{MODEL}.SemanticModel"/"model.bim"
    d=load(bim); model=d["model"]
    fact=next(t for t in model["tables"] if t["name"]=="FactSales")
    measure=next(m for m in fact["measures"] if m["name"]=="Receita por Unidade")
    measure["expression"]="DIVIDE(CONVERT([Vendas Totais], DOUBLE), CONVERT([Unidades Vendidas], DOUBLE))"
    params=model.setdefault("expressions",[])
    params.append({"name":"PastaAgregadosEtapa06","kind":"m","expression":m_string(aggregates)+" meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]"})
    model["tables"].append(make_table())
    save(bim,d)
    r=dest/f"{MODEL}.Report"/"report.json"
    d=load(r)
    sections=d["sections"]
    sections.append({"id":max(p["id"] for p in sections)+1,"name":"ReportSectionEtapa06Ponte",
                    "displayName":"Ponte 2008–09 · Rede inteira","filters":"[]","ordinal":len(sections),
                    "visualContainers":[waterfall()],"config":"{}","displayOption":1,"width":1280,"height":720})
    save(r,d)
    return dest/f"{MODEL}.pbip"

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True,type=Path,help="New local project directory; not published")
    p.add_argument("--aggregates",type=Path,default=ROOT/"reports"/"etapa06")
    a=p.parse_args()
    print(create(a.out.resolve(),a.aggregates.resolve()))