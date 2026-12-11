import json, os
import numpy as np
OUT="/home/user/ai-dashboard/research/braf/output"

# ============ BULK GSE44971 ============
bulk_probes = {
 "202803_s_at":"CD68","203645_s_at":"CD163","215051_x_at":"AIF1/IBA1","204122_at":"TYROBP",
 "219725_at":"TREM2","206028_s_at":"MERTK","202177_at":"GAS6","205898_at":"CX3CR1",
 "204438_at":"MRC1/CD206","210037_s_at":"NOS2","205686_s_at":"CD86",
 "205067_at":"IL1B","205207_at":"IL6","202859_x_at":"CXCL8/IL8","204533_at":"CXCL10",
 "209644_x_at":"CDKN2A/p16","211075_s_at":"CD47","202897_at":"SIRPA","203685_at":"BCL2",
 "205890_s_at":"GNLY","206666_at":"NKG7","205831_at":"CD2","212023_s_at":"MKI67",
}
def mean(xs): return sum(xs)/len(xs) if xs else float("nan")
def corr(a,b):
    ma,mb=mean(a),mean(b)
    n=sum((x-ma)*(y-mb) for x,y in zip(a,b)); da=sum((x-ma)**2 for x in a)**.5; db=sum((y-mb)**2 for y in b)**.5
    return n/(da*db) if da and db else float("nan")
titles=[]
with open("GSE44971_series_matrix.txt",encoding="latin-1") as f:
    for line in f:
        if line.startswith("!Sample_title"):
            titles=[x.strip().strip('"') for x in line.rstrip("\n").split("\t")[1:]]; break
n=len(titles); is_pa=[t.startswith("PA_") for t in titles]; is_ctrl=[t.startswith("CTRL") for t in titles]
bdata={}; intable=False
with open("GSE44971_series_matrix.txt",encoding="latin-1") as f:
    for line in f:
        if line.startswith("!series_matrix_table_begin"): intable=True; continue
        if line.startswith("!series_matrix_table_end"): break
        if intable:
            p=line.rstrip("\n").split("\t"); pid=p[0].strip('"')
            if pid in bulk_probes:
                try: bdata[pid]=[float(x) for x in p[1:]]
                except: pass
bgenes={}
for pid,v in bdata.items(): bgenes.setdefault(bulk_probes[pid],[]).append((pid,v))
cd68=max(bgenes["CD68"],key=lambda kv:mean(kv[1]))[1]; cd68_pa=[cd68[i] for i in range(n) if is_pa[i]]
bulk_rows=[]
order=["CD68","CD163","AIF1/IBA1","TYROBP","TREM2","MERTK","GAS6","CX3CR1","MRC1/CD206","NOS2","CD86",
       "IL1B","IL6","CXCL8/IL8","CXCL10","CDKN2A/p16","CD47","SIRPA","BCL2","GNLY","NKG7","CD2","MKI67"]
for g in order:
    if g not in bgenes: continue
    pid,v=max(bgenes[g],key=lambda kv:mean(kv[1]))
    pa=[v[i] for i in range(n) if is_pa[i]]; ct=[v[i] for i in range(n) if is_ctrl[i]]
    pm,cm=mean(pa),mean(ct); fold=(2**pm)/(2**cm); r=corr(cd68_pa,pa)
    bulk_rows.append((g,pid,round(pm,2),round(cm,2),round(fold,1),round(r,2)))
n_pa=sum(is_pa); n_ct=sum(is_ctrl)

# ============ SINGLE-CELL SCP271 ============
sc_genes=["CD68","AIF1","CSF1R","C1QA","TYROBP","TREM2","MERTK","CX3CR1","P2RY12","CD163","MRC1",
          "GFAP","OLIG2","SOX2","APOD","CDKN1A","CDKN2A","SERPINE1","IL1B","IL6","CXCL8",
          "CD47","SIRPA","BCL2","CD3E","CD8A","NKG7","GNLY"]
clusters=["0","1","2","3","4"]
def loadsc(g):
    d=json.load(open(f"genes/{g}.json"))
    return {k:(sum(v["y"])/len(v["y"]) if v["y"] else 0, len(v["y"])) for k,v in d["values"].items()}
sc={g:loadsc(g) for g in sc_genes}
sizes={k:sc["CD68"][k][1] for k in clusters}; total=sum(sizes.values())
ident={"0":"Опухоль/глия (GFAP⁺ APOD⁺)","1":"Опухоль/глия (GFAP⁺ OLIG2⁺)",
       "2":"Макрофаги/микроглия (CD68⁺ TREM2⁺)","3":"T / NK (CD3E⁺ NKG7⁺ GNLY⁺)",
       "4":"Воспалит. миелоид (CXCL8^hi IL1B^hi)"}
sc_rows=[(g,*[round(sc[g][c][0]) for c in clusters]) for g in sc_genes]

json.dump({"bulk":bulk_rows,"sc_sizes":sizes,"sc_total":total,"sc_rows":sc_rows},
          open(f"{OUT}/analysis_tables.json","w"),ensure_ascii=False,indent=1)
print("bulk genes:",len(bulk_rows)," sc genes:",len(sc_rows)," total cells:",total,sizes)

# ---- HTML tables ----
import base64
def img64(p): return base64.b64encode(open(p,"rb").read()).decode() if os.path.exists(p) else ""
def fig(p,cap,w="100%"):
    b=img64(p); return f'<figure><img style="width:{w}" src="data:image/png;base64,{b}"><figcaption>{cap}</figcaption></figure>' if b else ""

def hl_fold(f):
    if f>=5: return f'<td class="up2">{f}×</td>'
    if f>=1.5: return f'<td class="up1">{f}×</td>'
    if f<=0.67: return f'<td class="down">{f}×</td>'
    return f'<td>{f}×</td>'
def hl_r(r):
    if r>=0.6: return f'<td class="up2">{r:+.2f}</td>'
    if r>=0.3: return f'<td class="up1">{r:+.2f}</td>'
    if r<=-0.2: return f'<td class="down">{r:+.2f}</td>'
    return f'<td>{r:+.2f}</td>'
bulk_html="".join(
    f"<tr><td class='g'>{g}</td><td class='pid'>{pid}</td><td>{pm}</td><td>{cm}</td>{hl_fold(fold)}{hl_r(r)}</tr>"
    for (g,pid,pm,cm,fold,r) in bulk_rows)

def hl_tpm(v,rowmax):
    if rowmax==0: return f"<td>{v}</td>"
    frac=v/rowmax
    if frac>=0.75: return f'<td class="t3">{v}</td>'
    if frac>=0.25: return f'<td class="t2">{v}</td>'
    if v>0: return f'<td class="t1">{v}</td>'
    return f'<td class="t0">{v}</td>'
sc_html=""
for (g,*vals) in sc_rows:
    rowmax=max(vals)
    sc_html+=f"<tr><td class='g'>{g}</td>"+"".join(hl_tpm(v,rowmax) for v in vals)+"</tr>"
size_html="".join(f"<tr><td>C{c}</td><td class='left'>{ident[c]}</td><td>{sizes[c]}</td><td>{100*sizes[c]/total:.1f}%</td></tr>" for c in clusters)

html=f"""<!DOCTYPE html><html lang=ru><head><meta charset=utf-8>
<title>Аналитический отчёт — иммунное микроокружение ПА</title><style>
@page{{size:A4;margin:16mm 12mm;}}
body{{font-family:'Helvetica','Arial',sans-serif;font-size:9pt;color:#1a1a1a;line-height:1.4;}}
h1{{font-size:16pt;color:#0b3d5c;border-bottom:3px solid #0b3d5c;padding-bottom:6px;margin-bottom:2px;}}
.sub{{color:#52616b;font-size:9pt;margin-top:0;}}
h2{{font-size:12pt;color:#0b3d5c;margin-top:20px;border-bottom:1px solid #cdd8df;padding-bottom:2px;}}
h3{{font-size:10pt;color:#17546e;margin:12px 0 4px;}}
table{{border-collapse:collapse;width:100%;font-size:8.3pt;margin:6px 0;}}
th,td{{border:1px solid #d2dadf;padding:2px 5px;text-align:center;}}
th{{background:#0b3d5c;color:#fff;font-weight:600;}}
td.g{{text-align:left;font-weight:600;font-family:monospace;}}
td.pid{{font-family:monospace;color:#777;font-size:7.5pt;}}
td.left{{text-align:left;}}
.up2{{background:#c0392b;color:#fff;font-weight:700;}}
.up1{{background:#f2a593;}}
.down{{background:#2c7fb8;color:#fff;font-weight:700;}}
.t3{{background:#b2182b;color:#fff;font-weight:700;}}
.t2{{background:#ef8a62;}}
.t1{{background:#fddbc7;}}
.t0{{color:#bbb;}}
figure{{margin:10px 0;text-align:center;page-break-inside:avoid;}}
figure img{{border:1px solid #d9e1e6;border-radius:4px;}}
figcaption{{font-size:8pt;color:#52616b;margin-top:4px;text-align:left;}}
.note{{background:#f3f7f9;border-left:3px solid #17546e;padding:6px 10px;font-size:8.5pt;margin:8px 0;}}
code{{background:#eef2f4;padding:1px 3px;border-radius:2px;font-size:8pt;}}
.legend{{font-size:7.8pt;color:#52616b;margin:2px 0 10px;}}
a{{color:#1769aa;text-decoration:none;}}
</style></head><body>
<h1>Аналитический отчёт: иммунное микроокружение пилоцитарной астроцитомы</h1>
<p class=sub>Полные численные результаты реанализа · GSE44971 (bulk) + SCP271 (single-cell) · приложение к мини-обзору</p>
<p class="legend">Теоретический анализ на опубликованных обезличенных когортах. Без персональных данных. Не клиническая рекомендация.</p>

<h2>1. Данные и методы</h2>
<p><b>Bulk:</b> GSE44971 (Lambert et al. 2013), платформа Affymetrix U133 Plus 2.0 (GPL570); {n_pa} ПА (39 с подтверждённым <i>KIAA1549::BRAF</i>) и {n_ct} нормальных мозжечка. На ген выбрана проба с наибольшей средней экспрессией. Значения — log2; кратность = 2^(mean_PA − mean_CTRL); корреляция — Пирсон по {n_pa} ПА против CD68.<br>
<b>Single-cell:</b> SCP271 (Reitman et al. 2019), 931 клетка из 6 ПА; средние TPM по 5 авторским кластерам (публичный explore-API Broad Single Cell Portal). Идентификация кластеров — по каноническим маркёрам.</p>

<h2>2. Single-cell: клеточный состав (n={total})</h2>
<table><tr><th>Кластер</th><th>Идентичность</th><th>Клеток</th><th>Доля</th></tr>{size_html}
<tr style="font-weight:700;background:#eef2f4"><td colspan=2 class=left>Иммунные суммарно (C2+C3+C4)</td><td>{sizes['2']+sizes['3']+sizes['4']}</td><td>{100*(sizes['2']+sizes['3']+sizes['4'])/total:.1f}%</td></tr></table>
{fig(f"{OUT}/fig1_composition.png","Рис. 1. Клеточный состав (SCP271).")}

<h2>3. Single-cell: средняя экспрессия по кластерам (TPM)</h2>
<table><tr><th>Ген</th><th>C0<br>опух.A</th><th>C1<br>опух.B</th><th>C2<br>макроф.</th><th>C3<br>T/NK</th><th>C4<br>восп.миел.</th></tr>{sc_html}</table>
<p class=legend>Цвет — доля от максимума в строке: ■ ≥75% ■ 25–75% ■ &lt;25% · значения округлены.</p>
{fig(f"{OUT}/fig2_heatmap.png","Рис. 2. Z-score log TPM по кластерам.","72%")}

<h2>4. Bulk GSE44971: ПА vs нормальный мозжечок</h2>
<table><tr><th>Ген</th><th>проба</th><th>ПА log2</th><th>норма log2</th><th>кратность</th><th>r с CD68</th></tr>{bulk_html}</table>
<p class=legend>Кратность: ■ ≥5× ■ 1.5–5× ■ ≤0.67× (снижение). r: ■ ≥0.6 ■ 0.3–0.6 ■ ≤−0.2.</p>
{fig(f"{OUT}/fig3_bulk.png","Рис. 3. Кратность ключевых генов (ПА/норма).")}

<h2>5. Ключевые наблюдения (для вашего разбора)</h2>
<div class=note>
<b>а.</b> Иммунные клетки = 43% массы (single-cell), совпадает с ~40% у Reitman 2019. MKI67 в bulk ↓0.3× — пролиферация ниже нормального мозжечка.<br>
<b>б.</b> Макрофагальный кластер C2: фагоцитарный профиль TREM2/CSF1R/C1QA/TYROBP высоко, трофический MRC1 — низко (13 TPM).<br>
<b>в.</b> SASP-лиганды (IL1B, CXCL8, CDKN1A/p21) в single-cell сосредоточены в миелоидных кластерах C2/C4, не в опухолевых C0/C1.<br>
<b>г.</b> CD47 (don't-eat-me) выше на опухолевых клетках (C0=82, C1=53), чем на макрофагах (C2=32); рецептор SIRPA — на C2.<br>
<b>д.</b> CDKN2A/p16 в single-cell низок во всех кластерах — ожидаемый dropout низкокопийного транскрипта; в bulk ↑4.9×. Single-cell НЕ опровергает OIS.<br>
<b>е.</b> Часть bulk-кратностей (×8–17) — композиционный эффект (больше иммунных клеток), а не рост экспрессии на клетку.
</div>

<h2>6. Воспроизводимость</h2>
<p>Хосты данных: <code>ftp.ncbi.nlm.nih.gov</code> (GEO), <code>singlecell.broadinstitute.org</code> (SCP).<br>
Bulk: <code>geo/series/GSE44nnn/GSE44971/matrix/GSE44971_series_matrix.txt.gz</code>.<br>
Single-cell: <code>/single_cell/api/v1/studies/SCP271/expression/violin?genes=GENE&amp;cluster=t-SNE&amp;annotation=Cluster--group--study</code>.<br>
Скрипты: <code>research/braf/</code> (analyze.py, analyze2.py, figures.py). Таблицы в машинном виде: <code>output/analysis_tables.json</code>.</p>
<p class=legend>Источники (PubMed): GSE44971 — Lambert et al., Acta Neuropathol 2013, <a href="https://doi.org/10.1007/s00401-013-1124-7">10.1007/s00401-013-1124-7</a>. SCP271 — Reitman et al., Nat Commun 2019, <a href="https://doi.org/10.1038/s41467-019-11493-2">10.1038/s41467-019-11493-2</a>. SASP/OIS в ПА — Buhl et al., Clin Cancer Res 2019, <a href="https://doi.org/10.1158/1078-0432.CCR-18-1965">10.1158/1078-0432.CCR-18-1965</a>.</p>
</body></html>"""
open(f"{OUT}/analysis_report.html","w",encoding="utf-8").write(html)
print("HTML written")
