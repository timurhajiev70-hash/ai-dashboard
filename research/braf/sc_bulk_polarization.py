probes = {
 # pan-macrophage
 "202803_s_at":"CD68",
 # M2 / pro-tumor / permissive
 "203645_s_at":"CD163","204438_at":"MRC1/CD206",
 # M1 / inflammatory-phagocytic
 "210037_s_at":"NOS2","205686_s_at":"CD86","207176_s_at":"CD80",
 # efferocytosis machinery (active clearance)
 "206028_s_at":"MERTK","202177_at":"GAS6","204122_at":"TYROBP",
 "219725_at":"TREM2",
 # "don't eat me" axis
 "211075_s_at":"CD47","202897_at":"SIRPA",
 # apoptosis resistance of senescent cells
 "203685_at":"BCL2",
 # NK clearance
 "205890_s_at":"GNLY","206666_at":"NKG7","210288_at":"KLRK1/NKG2D",
 # senescence / SASP
 "209644_x_at":"CDKN2A/p16","205067_at":"IL1B","205207_at":"IL6",
}
import math
def mean(xs): return sum(xs)/len(xs) if xs else float("nan")
def corr(a,b):
    ma,mb=mean(a),mean(b)
    num=sum((x-ma)*(y-mb) for x,y in zip(a,b))
    da=sum((x-ma)**2 for x in a)**.5; db=sum((y-mb)**2 for y in b)**.5
    return num/(da*db) if da and db else float("nan")

titles=[]
with open("GSE44971_series_matrix.txt",encoding="latin-1") as f:
    for line in f:
        if line.startswith("!Sample_title"):
            titles=[x.strip().strip('"') for x in line.rstrip("\n").split("\t")[1:]]; break
n=len(titles)
is_pa=[t.startswith("PA_") for t in titles]; is_ctrl=[t.startswith("CTRL") for t in titles]

data={}; intable=False
with open("GSE44971_series_matrix.txt",encoding="latin-1") as f:
    for line in f:
        if line.startswith("!series_matrix_table_begin"): intable=True; continue
        if line.startswith("!series_matrix_table_end"): break
        if intable:
            p=line.rstrip("\n").split("\t"); pid=p[0].strip('"')
            if pid in probes:
                try: data[pid]=[float(x) for x in p[1:]]
                except: pass

genes={}
for pid,v in data.items(): genes.setdefault(probes[pid],[]).append(v)
def gv(g,mask=None):
    v=max(genes[g],key=mean)
    return [v[i] for i in range(n) if (mask[i] if mask else True)]

print(f"{'Gene':14}{'PA':>8}{'CTRL':>8}{'PA/CTRL x':>11}{'r vs CD68':>11}")
cd68_pa=gv("CD68",is_pa)
order=["CD68","CD163","MRC1/CD206","CD80","CD86","NOS2",
       "MERTK","GAS6","TYROBP","TREM2","CD47","SIRPA","BCL2",
       "GNLY","NKG7","KLRK1/NKG2D","CDKN2A/p16","IL1B","IL6"]
for g in order:
    if g not in genes: continue
    pm=mean(gv(g,is_pa)); cm=mean(gv(g,is_ctrl))
    ratio=(2**pm)/(2**cm)
    r=corr(cd68_pa,gv(g,is_pa))
    print(f"{g:14}{pm:>8.2f}{cm:>8.2f}{ratio:>11.1f}{r:>11.2f}")
