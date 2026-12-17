"""Build public aggregate-only executive evidence. Python standard library only."""
import argparse
import csv
import html
from collections import defaultdict
from decimal import Decimal as D, getcontext
from pathlib import Path
getcontext().prec = 40
ROOT = Path(__file__).resolve().parents[1]
CATS = {"Home Appliances","Computers","Cameras and camcorders","TV and Video","Cell phones",
        "Music, Movies and Audio Books","Audio","Games and Toys"}
CHANNELS = {"Online", "Store", "Reseller", "Catalog"}
REF = {2008: (D("4111233534.6841"), D("1773348839.62"), 16511811),
       2009: (D("3740483119.1823"), D("1624640793.35"), 19824333)}
FIELDS = ["control","entity","revenue","cost","units","profit","revenue_per_unit","weighted_margin"]
EFFECTS = ["volume_effect","mix_effect","unit_effect","new_effect","discontinued_effect","nonpositive_effect"]
HEAD = "scope category channel group_status q0 q1 r0 r1 p0 p1".split()+EFFECTS+["observed_delta"]


def read(path, fields):
    """Headerless pipe output from sqlcmd -h-1 -W -s |, or canonical CSV with header."""
    path = Path(path)
    with path.open(encoding="utf-8-sig", newline="") as f:
        first = f.readline()
        f.seek(0)
        if first.replace('"','').split(",")[0].strip().lower() == fields[0]:
            rows = list(csv.DictReader(f))
        else:
            rows = [dict(zip(fields, row, strict=True)) for row in csv.reader(f, delimiter="|")
                    if any(v.strip() for v in row)]
    return [{k: v.strip() for k,v in row.items()} for row in rows]


def calc(r0,r1,q0,q1):
    p0,p1 = r0 / q0,r1 / q1
    return (q1-q0)*p0,q1*(p1-p0)


def cash_fmt(n, decimals=1):
    return f"{n:,.{decimals}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def writecsv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        t=csv.writer(f,lineterminator="\n")
        t.writerow(fields);t.writerows(rows)


EXPECTED = {
    "01-total":{"all"}, "02-year":{"2007","2008","2009"},
    "03-channel":CHANNELS, "04-category":CATS, "05-2008-online":{"all"},
    "06-2009-store-computers":{"all"}, "07-top-store":5,
    "08-bottom-store":5, "09-top-product":5,
}


def check_controls(rows):
    keys = indexed(rows)
    groups = defaultdict(set)
    for control, entity in keys:
        if control not in EXPECTED or not entity:
            raise ValueError(f"Controle ou entidade inesperada: {control}/{entity}")
        groups[control].add(entity)
        for metric in FIELDS[2:]:
            raw = keys[control, entity][metric]
            if raw in ("", "NULL", "BLANK") or not D(raw).is_finite():
                raise ValueError(f"Métrica ausente em {control}/{entity}: {metric}")
    for control, expected in EXPECTED.items():
        observed = groups[control]
        if isinstance(expected, int):
            if len(observed) != expected or not all(v.isdecimal() for v in observed):
                raise ValueError(f"Ranking incompleto ou inválido: {control}")
        elif expected != observed:
            raise ValueError(f"Entidades divergentes em {control}: {expected ^ observed}")




def rank_order(rows):
    """Rank selected entities by raw revenue then numeric key, not output order."""
    groups = ("07-top-store", "08-bottom-store", "09-top-product")
    return {
        group: tuple(r["entity"] for r in sorted(
            (row for row in rows if row["control"] == group),
            key=lambda row: (D(row["revenue"]) * (1 if group == "08-bottom-store" else -1),
                             int(row["entity"]))))
        for group in groups
    }


def live_data(path):
    rows = read(path/"reconciliation.txt", FIELDS)
    check_controls(rows)
    annual = {int(r["entity"]):(D(r["revenue"]),D(r["cost"]),int(r["units"]))
              for r in rows if r["control"]=="02-year"}
    for y,(r,c,q) in REF.items():
        if y not in annual or abs(annual[y][0]-r)>D("0.0001") or abs(annual[y][1]-c)>D("0.0001") or annual[y][2]!=q:
            raise ValueError(f"Benchmark independente não confere: {y}: {annual.get(y)}")
    bridges = read(path/"bridge.txt", HEAD)
    if {r["scope"] for r in bridges} != {"category","category_channel"}:
        raise ValueError("Escopos inesperados ou ausentes.")
    results = {}
    for s in ("category","category_channel"):
        b = [r for r in bridges if r["scope"]==s]
        checked = {(r["category"],r["channel"]) for r in b}
        valid = {(c, "NULL") for c in CATS} if s=="category" else {(c,h) for c in CATS for h in CHANNELS}
        if not checked or not checked <= valid or len(checked)!=len(b):
            raise ValueError("Grupos ausentes, duplicados ou que não podem ser publicados.")
        if {k[0] for k in checked} != CATS or (s=="category_channel" and {k[1] for k in checked} != CHANNELS):
            raise ValueError("Cobertura incompleta de categorias ou canais.")
        def num(x):
            return D(0) if x in ("NULL","") else D(x)
        for i, year in enumerate((2008,2009)):
            if sum(num(row[f"r{i}"]) for row in b) != annual[year][0] or sum(num(row[f"q{i}"]) for row in b) != annual[year][2]:
                raise ValueError(f"Totais incompatíveis em {s}, {year}.")
        for row in b:
            delta = num(row["r1"])-num(row["r0"])
            if delta != D(row["observed_delta"]) or abs(sum(D(row[k]) for k in EFFECTS)-delta)>D("0.0001"):
                raise ValueError("Variação incoerente por grupo.")
        ds = [sum(D(r[k]) for r in b) for k in EFFECTS]
        if abs(sum(ds)-(annual[2009][0]-annual[2008][0]))>D("0.0001"):
            raise ValueError("A ponte não fecha.")
        results[s] = ds
    return annual, results, bridges


def indexed(rows):
    out={}
    for r in rows:
        key=(r["control"],r["entity"])
        if key in out: raise ValueError(f"Chave repetida em SQL/DAX: {key}")
        out[key]=r
    return out


def compare(sql, dax, output):
    a,b=indexed(read(sql, FIELDS)),indexed(read(dax,FIELDS))
    tolerances={"revenue":D(".0001"),"cost":D(".0001"),"profit":D(".0001"),"units":D(0),
                "revenue_per_unit":D(".000000001"),"weighted_margin":D(".0000000001")}
    records=[]
    for key in sorted(a.keys()|b.keys()):
        for metric,tol in tolerances.items():
            x,y=a.get(key,{}).get(metric), b.get(key,{}).get(metric)
            normal=lambda z:None if z in (None,"","NULL","BLANK") else D(z)
            dx,dy=normal(x),normal(y)
            delta=dy-dx if dx is not None and dy is not None else None
            status=("missing_key" if key not in a or key not in b else
                    "both_blank" if dx is None and dy is None else
                    "missing_metric" if delta is None else
                    "equal" if delta==0 else "within_tolerance" if abs(delta)<=tol else "divergent")
            records.append([*key,metric,x,y,delta,tol,status])
    writecsv(output,["control","entity","metric","sql_raw","dax_raw","dax_minus_sql","tolerance","status"],records)
    return records


def build(out, preview, live=None):
    annual, data, bridges = live_data(live) if live else (REF,{},[])
    out.mkdir(parents=True,exist_ok=True); preview.parent.mkdir(parents=True,exist_ok=True)
    r0,c0,q0 = annual[2008]; r1,c1,q1=annual[2009]
    vol, unit = calc(r0,r1,q0,q1)
    origin = ("NOVO · SQL Server reproduzido" if live else "REFERÊNCIA HISTÓRICA V2 · sem reexecução da base")
    annual_rows=[]
    for y,(r,c,q) in annual.items():
        if y not in REF: continue
        annual_rows.append([y,r,c,r-c,q,f"{r/q:.12f}",f"{(r-c)/r:.12f}",origin])
    writecsv(out/"annual.csv",["ano","receita_usd","custo_usd","lucro_usd","unidades","usd_por_unidade","margem_pond","origem"],annual_rows)
    writecsv(out/"portfolio_bridge.csv",["scope","volume_effect","avg_unit_effect_includes_mix","observed_delta","origem"],
             [["portfolio", f"{vol:.4f}", f"{unit:.4f}", r1-r0,origin]])
    if live:
        writecsv(out/"bridge_scopes.csv",["scope",*EFFECTS,"observed_delta"],[[s,*v,r1-r0] for s,v in data.items()])
        writecsv(out/"category_channel_bridge.csv",HEAD,[[r[k] for k in HEAD] for r in bridges])
    def waterfall(title, values):
        high=max([r0,r1]+[r0+sum(x[1] for x in values[:i]) for i in range(len(values)+1)])
        axis=D("57"); factor=D("130")/high
        colors={"base":"#315070","rise":"#007660","fall":"#a03d29"}
        n=len(values)+2
        stk=[("2008",r0,"base",D(0),r0)]
        last=r0
        for label, amount in values:
            stk.append((label,amount,"rise" if amount>=0 else "fall",min(last,last+amount),max(last,last+amount)))
            last+=amount
        stk.append(("2009",r1,"base",D(0),r1))
        content=[]
        for i,(label,v,style,low,peak) in enumerate(stk):
            x=axis+i*(D(850)/n); y=D(157)-peak*factor; h=max(D(1),(peak-low)*factor)
            content.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{D(590)/n:.1f}" height="{h:.1f}" fill="{colors[style]}" rx="2"/>')
            content.append(f'<text x="{x:.1f}" y="{max(y-7,D(11)):.1f}" font-size="13">{cash_fmt(v/D(1_000_000),1)}</text>')
            content.append(f'<text x="{x:.1f}" y="180" font-size="13">{html.escape(label)}</text>')
        return f'<figure><figcaption>{html.escape(title)} · USD milhões</figcaption><svg viewBox="0 0 960 196" role="img" aria-label="{html.escape(title)}"><line x1="55" x2="930" y1="158" y2="158" stroke="#9db1bd"/>'+"".join(content)+'</svg></figure>'
    portfolio = waterfall("Variação consolidada (mix incluído no efeito unitário médio)",
                          [("Volume",vol),("Receita média/un.",unit)])
    extras=""
    if live:
        label=["Volume","Mix","Receita/un.","Novos","Saídas","Volume ≤ 0"]
        for scope,values in data.items():
            extras+=waterfall("Categoria" if scope=="category" else "Categoria × canal",list(zip(label,values)))
        common=[r for r in bridges if r["scope"]=="category_channel"]
        low=sorted((r for r in common if D(r["observed_delta"])<0),key=lambda r:D(r["observed_delta"]))[:6]
        extras+='<h3>Maiores quedas por categoria × canal</h3><ul>'+''.join(
            f'<li>{html.escape(r["category"])} · {html.escape(r["channel"])}: USD {cash_fmt(D(r["observed_delta"])/D(1_000_000))} mi</li>'
            for r in low)+'</ul>'
    else:
        extras='<p class="callout"><strong>Pendente:</strong> ponte por categoria e por categoria × canal, ordenação comprovada e reconciliação atual SQL/DAX. Não inferimos efeitos por grupo a partir dos números anuais.</p>'
    change=(r1-r0)/r0*100; units=(D(q1)/q0-1)*100; unitp=((r1/q1)/(r0/q0)-1)*100
    template='''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Contoso · Receita 2008–2009</title><style>
    *{box-sizing:border-box} body{margin:0;background:#f1f5f4;color:#163046;font:16px/1.55 system-ui,sans-serif} main{max-width:1000px;margin:auto;padding:26px 20px} h1{font-size:clamp(2.1rem,6vw,4rem);line-height:1.04;margin:.2em 0}.eyebrow{font-size:.75rem;letter-spacing:.13em;font-weight:800;color:#076b4d} .summary{max-width:72ch} .kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.kpis article,section{background:#fff;border:1px solid #c6d9dd;border-radius:12px;padding:18px;margin:8px 0}.kpis b{display:block;font-size:1.6rem}.kpis small,footer{color:#405b6e}.origin{padding:8px 12px;background:#dceee7;border-left:4px solid #067558}.callout{padding:.75em;background:#fff3e3;border-left:4px solid #955b1f} figure{margin:0} figcaption{font-weight:650} svg{width:100%;height:auto;fill:#163046;font-family:system-ui,sans-serif} a{color:#005e65}@media(max-width:565px){.kpis{grid-template-columns:1fr}.kpis article{margin:0}}@media print{body{background:#fff;font-size:12px;line-height:1.4}h1{font-size:2.3rem}h2{font-size:1.2rem;margin:.4em 0}.eyebrow{margin:0}main{padding:0}.kpis{grid-template-columns:repeat(3,1fr)} .kpis article,section{padding:8px 10px;margin:4px 0}.kpis b{font-size:1.16rem}section{break-inside:avoid} svg{max-height:98px} ul{columns:2;margin:.25em 0} .summary{max-width:none}}</style></head><body><main>
    <p class="eyebrow">CONTOSO RETAIL ANALYTICS / NOTA EXECUTIVA</p><h1>Mais unidades,<br>menos receita</h1>
    <p class="origin">@@origin@@</p>
    <p class="summary">Em 2009, a Contoso ganhou volume, mas a receita média por unidade caiu de <strong>USD @@p0@@</strong> para <strong>USD @@p1@@</strong>. A queda unitária superou o ganho de volume. A margem ponderada passou de @@m0@@% para @@m1@@%.</p>
    <div class="kpis"><article><small>Unidades</small><b>+@@q@@%</b><small>@@q0@@ para @@q1@@ milhões</small></article><article><small>Receita</small><b>@@r@@%</b><small>USD @@dr@@ mi</small></article><article><small>Receita média / unidade</small><b>@@p@@%</b><small>inclui composição do mix</small></article></div>
    <section><h2>A ponte de receita</h2>@@portfolio@@@@extras@@<p>Escopo fixo: toda a rede, 2008 → 2009; sem filtros interativos. Unidade média menor não prova redução de preço.</p></section>
    <section><h2>Duas investigações para abrir</h2><ol><li><strong>Celulares e Games and Toys:</strong> verificar se o crescimento concentrou volume em SKUs de menor contribuição. Acompanhar receita por unidade, mix por faixa, margem ponderada e devoluções. Precisa de histórico SKU × semana × canal, preço e descontos detalhados.</li><li><strong>Home Appliances e câmeras:</strong> cruzar perda de receita unitária com canal, sortimento e disponibilidade, comparando com Computers e demais categorias. Acompanhar diferença de margem e receita unitária por canal. Precisa de estoque, calendário e exposição a promoções; associação não prova causalidade.</li></ol></section>
    <footer>Base demonstrativa ContosoRetailDW. Prévia HTML independente de Power BI, não uma captura do PBIP. Consulte os CSVs e o README da branch para o nível de verificação.</footer></main></body></html>
    '''
    replacements={"origin":origin,"p0":cash_fmt(r0/q0,2),"p1":cash_fmt(r1/q1,2),
                  "m0":cash_fmt(100*(r0-c0)/r0,2),"m1":cash_fmt(100*(r1-c1)/r1,2),
                  "q":cash_fmt(units,2),"q0":cash_fmt(D(q0)/D(1000000)),"q1":cash_fmt(D(q1)/D(1000000)),"r":cash_fmt(change,2),"dr":cash_fmt((r1-r0)/D(1_000_000),2),
                  "p":cash_fmt(unitp,2),"portfolio":portfolio,"extras":extras}
    for name,val in replacements.items():template=template.replace(f"@@{name}@@",str(val))
    preview.write_text(template.rstrip()+"\n",encoding="utf-8")
    print(origin, "vol", vol, "unit", unit, "delta",r1-r0)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live",type=Path,help="local sqlcmd pipe outputs from read-only queries")
    parser.add_argument("--out",type=Path,default=ROOT/"reports"/"etapa06")
    parser.add_argument("--preview",type=Path,default=ROOT/"preview"/"index.html")
    parser.add_argument("--dax",type=Path,help="canonical DAX CSV; requires --live")
    opts=parser.parse_args()
    if opts.dax:
        if not opts.live: parser.error("--dax requires --live")
        records=compare(opts.live/"reconciliation.txt",opts.dax,opts.live/"sql_dax_differences.csv")
        print("SQL/DAX metrics:",len(records),"divergent/missing:",
              sum(r[-1] in {"missing_key","missing_metric","divergent"} for r in records))
        if any(r[-1] in {"missing_key","missing_metric","divergent"} for r in records):
            raise SystemExit(1)
        sql_rows = read(opts.live/"reconciliation.txt",FIELDS)
        dax_rows = read(opts.dax,FIELDS)
        check_controls(sql_rows)
        check_controls(dax_rows)
        sql_rank,dax_rank = rank_order(sql_rows),rank_order(dax_rows)
        for group, ids in sql_rank.items():
            print("SQL/DAX ranking:",group,"order matches:",ids == dax_rank[group])
        if sql_rank != dax_rank:
            raise SystemExit("SQL/DAX raw revenue rank order diverges")
    build(opts.out,opts.preview,opts.live)
