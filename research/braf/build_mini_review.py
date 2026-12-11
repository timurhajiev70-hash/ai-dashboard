import markdown, base64, os, re
SRC="/home/user/ai-dashboard/research/braf/mini_review.md"
OUT="/home/user/ai-dashboard/research/braf/output"
FIGDIR=OUT

md=open(SRC,encoding="utf-8").read()
# strip the italic disclaimer line duplicate note; keep as is
html_body=markdown.markdown(md, extensions=["extra","sanitize_output" if False else "extra"])

def img64(path):
    with open(path,"rb") as f: return base64.b64encode(f.read()).decode()

def fig(path,cap,w="100%"):
    if not os.path.exists(path): return ""
    return f'<figure><img style="width:{w}" src="data:image/png;base64,{img64(path)}"><figcaption>{cap}</figcaption></figure>'

# Insert figures after their referenced sections
figs = {
 "### 4.2.": fig(f"{FIGDIR}/fig1_composition.png","Рис. 1. Клеточный состав ПА (SCP271, 931 клетка, 6 опухолей). 43% клеток — иммунные."),
 "### 4.4.": fig(f"{FIGDIR}/fig2_heatmap.png","Рис. 2. Маркёры по кластерам (z‑score log TPM). Макрофаги: TREM2/CSF1R/C1QA высоко, MRC1 низко. SASP‑лиганды (IL1B, CXCL8, CDKN1A) — в миелоидных кластерах. CD47 выше на опухолевых.", "72%"),
 "### 4.3.": fig(f"{FIGDIR}/fig3_bulk.png","Рис. 3. Bulk‑экспрессия, 49 ПА vs 9 норм. мозжечка (GSE44971). Иммунные маркёры ↑8–17×, пролиферация (MKI67) ↓."),
}
# place figures: append right after the heading paragraph block
for key,htmlfig in figs.items():
    # find the <h3> containing the section number text
    num=key.replace("### ","").strip()
    # headings rendered as <h3>4.2. ...</h3>
    pat=re.compile(r"(<h3>"+re.escape(num)+r"[^<]*</h3>)")
    m=pat.search(html_body)
    if m:
        html_body=html_body[:m.end()]+htmlfig+html_body[m.end():]

# structural figure appendix
struct=fig(f"{OUT}/2_braf_dimer_tovorafenib.png","Прил. Рис. S1. Димер BRAF с товорафенибом (3D‑модель, PDB 8F7O). Киназный домен сохранён в слиянии KIAA1549::BRAF.","70%")

tpl=f"""<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8">
<title>Иммунное микроокружение пилоцитарной астроцитомы — мини-обзор</title>
<style>
@page {{ size:A4; margin:18mm 16mm; }}
body {{ font-family:'Georgia','Times New Roman',serif; font-size:10.5pt; line-height:1.5; color:#1a1a1a; max-width:none; }}
h1 {{ font-size:19pt; line-height:1.25; color:#0b3d5c; border-bottom:3px solid #0b3d5c; padding-bottom:8px; margin-bottom:4px; }}
h2 {{ font-size:13.5pt; color:#0b3d5c; margin-top:22px; border-bottom:1px solid #cdd8df; padding-bottom:3px; }}
h3 {{ font-size:11.5pt; color:#17546e; margin-top:16px; }}
p,li {{ text-align:justify; }}
figure {{ margin:14px 0; text-align:center; page-break-inside:avoid; }}
figure img {{ border:1px solid #d9e1e6; border-radius:4px; }}
figcaption {{ font-size:8.8pt; color:#52616b; margin-top:5px; text-align:left; font-family:'Helvetica',sans-serif; }}
a {{ color:#1769aa; text-decoration:none; }}
code {{ background:#eef2f4; padding:1px 4px; border-radius:3px; font-size:9pt; }}
em {{ color:#444; }}
ol li {{ margin-bottom:5px; font-size:9.6pt; }}
sup {{ font-size:0.7em; }}
hr {{ border:none; border-top:1px solid #cdd8df; margin:16px 0; }}
</style></head><body>
{html_body}
<h2>Приложение: структурная основа</h2>
{struct}
</body></html>"""
open(f"{OUT}/mini_review.html","w",encoding="utf-8").write(tpl)
print("HTML written:", f"{OUT}/mini_review.html", len(tpl),"bytes")
