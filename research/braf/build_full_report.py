import json, base64, os, re, markdown
REPO="/home/user/ai-dashboard/research/braf"; OUT=f"{REPO}/output"
def img64(p): return base64.b64encode(open(p,"rb").read()).decode() if os.path.exists(p) else ""
def fig(p,cap,w="100%"):
    b=img64(p); 
    return f'<figure><img style="width:{w}" src="data:image/png;base64,{b}"><figcaption>{cap}</figcaption></figure>' if b else f"<!--missing {p}-->"

pk=json.load(open(f"{OUT}/pocket_analysis.json"))
at=json.load(open(f"{OUT}/analysis_tables.json"))

# ---- Part I: structural contact tables ----
def res_list(lst):
    return ", ".join(r.split(":")[1] for r in lst)
tovA=pk["8F7O_tovorafenib"]["QOP_chainA"]; tovB=pk["8F7O_tovorafenib"]["QOP_chainB"]
selB=pk["7M0T_selumetinib"]["3EW_chainB"]; atp=pk["7M0T_selumetinib"]["min_distance_to_ATP_A"]

# ---- Part II: mini-review body (strip its own title block and references) ----
mr=open(f"{REPO}/mini_review.md",encoding="utf-8").read()
mr=mr.split("## Литература")[0]
mr=mr[mr.index("## Резюме"):]
mr_html=markdown.markdown(mr, extensions=["extra"])
# insert reanalysis figures after their subsections
def insert_after_h3(html, num, htmlfig):
    pat=re.compile(r"(<h3>"+re.escape(num)+r"[^<]*</h3>)")
    m=pat.search(html)
    return html[:m.end()]+htmlfig+html[m.end():] if m else html
mr_html=insert_after_h3(mr_html,"4.2.",fig(f"{OUT}/fig1_composition.png","Рис. 4. Клеточный состав ПА (SCP271): 43% иммунных клеток."))
mr_html=insert_after_h3(mr_html,"4.3.",fig(f"{OUT}/fig3_bulk.png","Рис. 5. Bulk-экспрессия, 49 ПА vs 9 норм (GSE44971)."))
mr_html=insert_after_h3(mr_html,"4.4.",fig(f"{OUT}/fig2_heatmap.png","Рис. 6. Маркёры по кластерам (z-score log TPM).","72%"))

# ---- Part III: data tables from analysis_tables.json ----
bulk=at["bulk"]; sizes=at["sc_sizes"]; total=at["sc_total"]; sc_rows=at["sc_rows"]
ident={"0":"Опухоль/глия (GFAP⁺ APOD⁺)","1":"Опухоль/глия (GFAP⁺ OLIG2⁺)",
       "2":"Макрофаги/микроглия (CD68⁺ TREM2⁺)","3":"T / NK","4":"Воспалит. миелоид (CXCL8^hi)"}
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
bulk_html="".join(f"<tr><td class=g>{g}</td><td class=pid>{pid}</td><td>{pm}</td><td>{cm}</td>{hl_fold(fold)}{hl_r(r)}</tr>" for (g,pid,pm,cm,fold,r) in bulk)
def hl_tpm(v,rm):
    if rm==0: return f"<td>{v}</td>"
    fr=v/rm
    return (f'<td class=t3>{v}</td>' if fr>=0.75 else f'<td class=t2>{v}</td>' if fr>=0.25 else f'<td class=t1>{v}</td>' if v>0 else f'<td class=t0>{v}</td>')
sc_html=""
for row in sc_rows:
    g=row[0]; vals=row[1:]; rm=max(vals)
    sc_html+=f"<tr><td class=g>{g}</td>"+"".join(hl_tpm(v,rm) for v in vals)+"</tr>"
size_html="".join(f"<tr><td>C{c}</td><td class=left>{ident[c]}</td><td>{sizes[c]}</td><td>{100*sizes[c]/total:.1f}%</td></tr>" for c in ["0","1","2","3","4"])
imm=sizes["2"]+sizes["3"]+sizes["4"]

tov_pairs = sorted(set(res_list(tovA["contact_residues"]).split(", ")) | set(res_list(tovB["contact_residues"]).split(", ")))

html=f"""<!DOCTYPE html><html lang=ru><head><meta charset=utf-8>
<title>ПА KIAA1549::BRAF — сводный научный отчёт</title><style>
@page{{size:A4;margin:17mm 15mm;}}
body{{font-family:'Georgia',serif;font-size:10pt;line-height:1.5;color:#1a1a1a;}}
h1{{font-size:20pt;color:#0b3d5c;line-height:1.2;margin:0 0 4px;}}
h2{{font-size:14pt;color:#0b3d5c;margin-top:22px;border-bottom:2px solid #0b3d5c;padding-bottom:3px;page-break-after:avoid;}}
h3{{font-size:11.5pt;color:#17546e;margin-top:15px;page-break-after:avoid;}}
p,li{{text-align:justify;}}
.part{{background:#0b3d5c;color:#fff;padding:7px 12px;font-size:13pt;font-weight:bold;margin-top:26px;border-radius:3px;page-break-after:avoid;}}
.sub{{color:#52616b;font-size:10pt;}}
.disc{{font-size:8.6pt;color:#777;font-style:italic;border-left:3px solid #ccc;padding-left:8px;}}
figure{{margin:12px 0;text-align:center;page-break-inside:avoid;}}
figure img{{border:1px solid #d9e1e6;border-radius:4px;}}
figcaption{{font-size:8.6pt;color:#52616b;margin-top:4px;text-align:left;font-family:'Helvetica',sans-serif;}}
table{{border-collapse:collapse;width:100%;font-size:8.3pt;margin:7px 0;font-family:'Helvetica',sans-serif;}}
th,td{{border:1px solid #d2dadf;padding:2px 5px;text-align:center;}}
th{{background:#0b3d5c;color:#fff;}}
td.g{{text-align:left;font-weight:bold;font-family:monospace;}} td.pid{{font-family:monospace;color:#888;font-size:7.3pt;}} td.left{{text-align:left;}}
.up2{{background:#c0392b;color:#fff;font-weight:bold;}} .up1{{background:#f2a593;}} .down{{background:#2c7fb8;color:#fff;font-weight:bold;}}
.t3{{background:#b2182b;color:#fff;font-weight:bold;}} .t2{{background:#ef8a62;}} .t1{{background:#fddbc7;}} .t0{{color:#bbb;}}
.note{{background:#f3f7f9;border-left:3px solid #17546e;padding:6px 10px;font-size:8.8pt;margin:8px 0;font-family:'Helvetica',sans-serif;}}
.legend{{font-size:7.8pt;color:#52616b;font-family:'Helvetica',sans-serif;}}
code{{background:#eef2f4;padding:1px 3px;border-radius:2px;font-size:8.5pt;}}
a{{color:#1769aa;text-decoration:none;}}
ol li{{font-size:9.2pt;margin-bottom:4px;}}
.toc{{font-family:'Helvetica',sans-serif;font-size:9.5pt;line-height:1.8;}}
.pb{{page-break-before:always;}}
</style></head><body>

<h1>Пилоцитарная астроцитома <i>KIAA1549::BRAF</i>:<br>структура, микроокружение и теоретические мишени</h1>
<p class=sub>Сводный научный отчёт · структурное 3D-моделирование + реанализ открытых данных</p>
<p class=disc>Теоретическое исследование на опубликованных обезличенных когортах и экспериментальных структурах. Не содержит персональных данных и не является клинической рекомендацией. Библиография — PubMed (DOI в разделе «Литература»).</p>
<div class=toc>
<b>Содержание</b><br>
Часть I. Структурная основа: слияние и докинг препаратов (3D)<br>
&nbsp;&nbsp;1.1 Слияние KIAA1549::BRAF · 1.2 Механизм димера · 1.3 Товорафениб · 1.4 Селуметиниб · 1.5 AlphaFold<br>
Часть II. Иммунное микроокружение: рекрутинг против клиренса (реанализ)<br>
Часть III. Полные данные и воспроизводимость<br>
Литература
</div>

<div class=part>Часть I. Структурная основа: слияние и докинг препаратов</div>

<h3>1.1. Слияние KIAA1549::BRAF (вариант 16‑9)</h3>
<p>Слияние объединяет KIAA1549 (aa 1–1749) с C‑концевой частью BRAF (aa 381–766), итог — 2135 aa, стык «…PAQTANNPCS | DLIRDQGFRG…». Утрачивается N‑концевая авторегуляция BRAF: RAS‑связывающий домен (RBD, aa 155–227) и цистеин‑богатый домен (CRD, aa 234–280). <b>Киназный домен (aa 457–717) сохранён полностью.</b></p>
{fig(f"{OUT}/1_braf_fusion_parts.png","Рис. 1. Доменная карта: что теряется (RBD/CRD, регуляция) и что сохраняется (киназа) при слиянии.","80%")}

<h3>1.2. Механизм: RAS‑независимый конститутивно активный димер</h3>
<p>Потеря автоингибиторного N‑конца делает киназу RAS‑независимой; она работает как димер с постоянной активацией MAPK. Это объясняет (а) чувствительность к type II пан‑RAF‑ингибиторам, связывающим неактивную конформацию, и (б) парадоксальную активацию type I ингибиторами (вемурафениб/дабрафениб) при слияниях.</p>

<h3>1.3. Товорафениб (type II пан‑RAF) — докинг в димер BRAF (PDB 8F7O, лиганд QOP)</h3>
<p>По одному лиганду на протомер. Протомер A — {tovA['n_contact_residues']} контактных остатков (≤4 Å), протомер B — {tovB['n_contact_residues']}. <b>Все контакты BRAF лежат в диапазоне {tovA['BRAF_contact_range'][0]}–{tovB['BRAF_contact_range'][1]}, то есть внутри сохранённого в слиянии участка 381–766.</b></p>
<table><tr><th>Элемент</th><th>Остаток(и)</th><th>Роль</th></tr>
<tr><td class=left>Каталитический лизин</td><td>LYS483</td><td>солевой мостик, полярный контакт</td></tr>
<tr><td class=left>αC‑Glu</td><td>GLU501</td><td>полярный контакт (OE2)</td></tr>
<tr><td class=left>Gatekeeper</td><td>THR529</td><td>полярный контакт (OG1)</td></tr>
<tr><td class=left>Hinge</td><td>GLN530, TRP531, CYS532</td><td>шарнирные H‑связи (C532 N/O)</td></tr>
<tr><td class=left>DFG‑мотив</td><td>ASP594, PHE595</td><td>полярные контакты (type II)</td></tr>
</table>
<p class=legend>Полный список контактов протомера B: {res_list(tovB['contact_residues'])}.</p>
{fig(f"{OUT}/2_braf_dimer_tovorafenib.png","Рис. 2. Димер BRAF с товорафенибом (оранжевый) в обоих протомерах.","78%")}
{fig(f"{OUT}/5_tovorafenib_pocket.png","Рис. 3. Крупный план кармана: ключевые остатки K483, T529, C532 (hinge), D594/F595 (DFG).","78%")}

<h3>1.4. Селуметиниб (аллостерический MEK1‑ингибитор) — PDB 7M0T, лиганд 3EW</h3>
<p>{selB['n_contact_residues']} контактных остатков MEK1; расстояние до аналога ATP — {atp} Å, то есть препарат садится в карман, смежный с ATP‑сайтом (аллостерический, не ATP‑конкурентный). Ключевые: LYS97, MET143, ASP208, VAL211, SER212 (полярные контакты V211.N, S212.N/O, D208.OD1).</p>
<p class=legend>Полный список: {res_list(selB['contact_residues'])}.</p>
{fig(f"{OUT}/3_braf_mek1_selumetinib.png","Рис. 4. Каскад: BRAF → MEK1 с селуметинибом (зелёный) рядом с ATP (ANP).","78%")}
{fig(f"{OUT}/4_selumetinib_pocket.png","Рис. 5. Аллостерический карман MEK1: селуметиниб в 3.12 Å от ATP.","78%")}

<h3>1.5. Достоверность моделей AlphaFold</h3>
<p>Средний pLDDT: MEK1 83.2 (высокий), BRAF 66.4 (средний, киназный домен выше), KIAA1549 44.0 (низкий — белок во многом неупорядочен; 76% остатков «very low»). Для докинга использованы экспериментальные структуры (8F7O, 7M0T), AlphaFold — для доменной архитектуры и неразрешённых участков.</p>

<div class="part pb">Часть II. Иммунное микроокружение: рекрутинг против клиренса</div>
{mr_html}

<div class="part pb">Часть III. Полные данные и воспроизводимость</div>
<h3>3.1. Single‑cell SCP271: состав (n={total})</h3>
<table><tr><th>Кластер</th><th>Идентичность</th><th>Клеток</th><th>Доля</th></tr>{size_html}
<tr style="font-weight:bold;background:#eef2f4"><td colspan=2 class=left>Иммунные суммарно</td><td>{imm}</td><td>{100*imm/total:.1f}%</td></tr></table>

<h3>3.2. Single‑cell: средняя экспрессия по кластерам (TPM)</h3>
<table><tr><th>Ген</th><th>C0 опух.A</th><th>C1 опух.B</th><th>C2 макроф.</th><th>C3 T/NK</th><th>C4 восп.миел.</th></tr>{sc_html}</table>
<p class=legend>Цвет — доля от максимума в строке: ■ ≥75% ■ 25–75% ■ &lt;25%.</p>

<h3>3.3. Bulk GSE44971: ПА vs нормальный мозжечок</h3>
<table><tr><th>Ген</th><th>проба</th><th>ПА log2</th><th>норма log2</th><th>кратность</th><th>r с CD68</th></tr>{bulk_html}</table>
<p class=legend>Кратность: ■ ≥5× ■ 1.5–5× ■ ≤0.67×. r: ■ ≥0.6 ■ 0.3–0.6 ■ ≤−0.2.</p>

<h3>3.4. Ключевые наблюдения</h3>
<div class=note>
<b>а.</b> Иммунные = 43% массы (совпадает с ~40% у Reitman 2019); MKI67 ↓0.3× — пролиферация ниже нормы.<br>
<b>б.</b> Макрофаги C2 — фагоцитарный профиль (TREM2/CSF1R/C1QA/TYROBP ↑), трофический MRC1 ↓.<br>
<b>в.</b> SASP‑лиганды (IL1B, CXCL8, p21/CDKN1A) — в миелоидных кластерах, не в опухолевых.<br>
<b>г.</b> CD47 («don't eat me») выше на опухолевых (82/53), чем на макрофагах (32); SIRPA — на C2.<br>
<b>д.</b> CDKN2A/p16 низок в single‑cell (dropout), но в bulk ↑4.9× — OIS не опровергнут.<br>
<b>е.</b> Часть bulk‑кратностей — композиционный эффект (больше иммунных клеток на опухоль).
</div>

<h3>3.5. Воспроизводимость</h3>
<p>Хосты: <code>ftp.ncbi.nlm.nih.gov</code>, <code>singlecell.broadinstitute.org</code>. Bulk: <code>geo/series/GSE44nnn/GSE44971/matrix/</code>. Single‑cell API: <code>/studies/SCP271/expression/violin?genes=GENE&amp;cluster=t-SNE&amp;annotation=Cluster--group--study</code>. Скрипты и текст — <code>research/braf/</code> (sc_bulk_markers.py, sc_bulk_polarization.py, make_figures.py, pocket_analysis.py, render.py, mini_review.md).</p>

<h2 class=pb>Литература</h2>
<p class=legend>Источник библиографии — PubMed; ниже DOI‑ссылки на оригинальные работы.</p>
<ol>
<li>Buhl JL, et al. The Senescence‑associated Secretory Phenotype Mediates Oncogene‑induced Senescence in Pediatric Pilocytic Astrocytoma. <i>Clin Cancer Res.</i> 2019;25(6):1851–1866. <a href="https://doi.org/10.1158/1078-0432.CCR-18-1965">10.1158/1078-0432.CCR-18-1965</a></li>
<li>Reitman ZJ, et al. Mitogenic and progenitor gene programmes in single pilocytic astrocytoma cells. <i>Nat Commun.</i> 2019;10(1):3731. <a href="https://doi.org/10.1038/s41467-019-11493-2">10.1038/s41467-019-11493-2</a></li>
<li>Lambert SR, et al. Differential expression and methylation of brain developmental genes define location‑specific subsets of pilocytic astrocytoma. <i>Acta Neuropathol.</i> 2013;126(2):291–301. <a href="https://doi.org/10.1007/s00401-013-1124-7">10.1007/s00401-013-1124-7</a></li>
<li>Klichinsky M, et al. Human chimeric antigen receptor macrophages for cancer immunotherapy. <i>Nat Biotechnol.</i> 2020;38(8):947–953. <a href="https://doi.org/10.1038/s41587-020-0462-y">10.1038/s41587-020-0462-y</a></li>
<li>Fletcher‑Sananikone E, et al. Elimination of Radiation‑Induced Senescence in the Brain Tumor Microenvironment Attenuates Glioblastoma Recurrence. <i>Cancer Res.</i> 2021;81(23):5935–5947. <a href="https://doi.org/10.1158/0008-5472.CAN-21-0752">10.1158/0008-5472.CAN-21-0752</a></li>
<li>Khan F, et al. Macrophages and microglia in glioblastoma: heterogeneity, plasticity, and therapy. <i>J Clin Invest.</i> 2023;133(1):e163446. <a href="https://doi.org/10.1172/JCI163446">10.1172/JCI163446</a></li>
<li>Guo X, Pan Y, Gutmann DH. Genetic and genomic alterations differentially dictate low‑grade glioma growth... <i>Neuro Oncol.</i> 2019;21(10):1250–1262. <a href="https://doi.org/10.1093/neuonc/noz080">10.1093/neuonc/noz080</a></li>
<li>Guo X, et al. Midkine activation of CD8⁺ T cells establishes a neuron‑immune‑cancer axis... <i>Nat Commun.</i> 2020;11(1):2177. <a href="https://doi.org/10.1038/s41467-020-15770-3">10.1038/s41467-020-15770-3</a></li>
<li>Wang Q, et al. Tumor Evolution of Glioma‑Intrinsic Gene Expression Subtypes... <i>Cancer Cell.</i> 2017;32(1):42–56.e6. <a href="https://doi.org/10.1016/j.ccell.2017.06.003">10.1016/j.ccell.2017.06.003</a></li>
</ol>
<p class=legend>Структуры: PDB 8F7O (BRAF–товорафениб), 7M0T (BRAF:MEK1–селуметиниб). Данные экспрессии: GSE44971 (NCBI GEO), SCP271 (Broad Single Cell Portal). Предсказания структур: AlphaFold DB.</p>
</body></html>"""
open(f"{OUT}/full_report.html","w",encoding="utf-8").write(html)
print("combined HTML:",len(html),"bytes")
