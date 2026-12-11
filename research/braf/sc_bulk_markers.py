import gzip, statistics as st

# Probe -> gene (GPL570 well-known probes)
probes = {
 "202803_s_at":"CD68", "203645_s_at":"CD163","215049_x_at":"CD163",
 "215051_x_at":"AIF1/IBA1","209901_x_at":"AIF1/IBA1",
 "207039_at":"CDKN2A/p16","209644_x_at":"CDKN2A/p16","211156_at":"CDKN2A/p16",
 "205067_at":"IL1B","39402_at":"IL1B",
 "205207_at":"IL6",
 "202859_x_at":"CXCL8/IL8","211506_s_at":"CXCL8/IL8",
 "212022_s_at":"MKI67","212023_s_at":"MKI67",
 "204533_at":"CXCL10","6373_at":"CXCL11",
 "203236_s_at":"LGALS9",
 "1555852_at":"CD163",
}

# parse sample titles and mapk hit
titles=[]; mapk=[]
with open("GSE44971_series_matrix.txt",encoding="latin-1") as f:
    for line in f:
        if line.startswith("!Sample_title"):
            titles=[x.strip().strip('"') for x in line.rstrip("\n").split("\t")[1:]]
        if line.startswith("!Sample_characteristics_ch1") and "mapk hit" in line:
            mapk=[x.strip().strip('"').replace("mapk hit: Pilocytic astrocytoma: ","").replace("mapk hit: ","") for x in line.rstrip("\n").split("\t")[1:]]

n=len(titles)
is_pa=[t.startswith("PA_") for t in titles]
is_ctrl=[t.startswith("CTRL") for t in titles]
is_braf=[("KIAA1549:BRAF" in (mapk[i] if i<len(mapk) else "")) for i in range(n)]

print(f"samples={n}  PA={sum(is_pa)}  CTRL={sum(is_ctrl)}  KIAA1549:BRAF={sum(is_braf)}")

# parse table
data={}
intable=False
with open("GSE44971_series_matrix.txt",encoding="latin-1") as f:
    for line in f:
        if line.startswith("!series_matrix_table_begin"): intable=True; continue
        if line.startswith("!series_matrix_table_end"): break
        if intable:
            parts=line.rstrip("\n").split("\t")
            pid=parts[0].strip('"')
            if pid in probes:
                try: vals=[float(x) for x in parts[1:]]
                except: continue
                data[pid]=vals

def mean(xs): return sum(xs)/len(xs) if xs else float("nan")

# aggregate by gene: take max-variance probe
print(f"\n{'Gene':14}{'PA mean':>10}{'CTRL mean':>11}{'PA/CTRL':>9}{'BRAF+':>9}{'BRAF-':>9}")
genes={}
for pid,vals in data.items():
    genes.setdefault(probes[pid],[]).append((pid,vals))

order=["CD68","CD163","AIF1/IBA1","IL1B","IL6","CXCL8/IL8","CXCL10","CDKN2A/p16","MKI67"]
for g in order:
    if g not in genes: continue
    # pick probe with highest mean expression
    pid,vals=max(genes[g],key=lambda kv: mean(kv[1]))
    pa=[vals[i] for i in range(n) if is_pa[i]]
    ct=[vals[i] for i in range(n) if is_ctrl[i]]
    bp=[vals[i] for i in range(n) if is_braf[i]]
    bn=[vals[i] for i in range(n) if is_pa[i] and not is_braf[i]]
    pm,cm=mean(pa),mean(ct)
    ratio=(2**pm)/(2**cm) if pm==pm and cm==cm else float("nan")
    print(f"{g:14}{pm:>10.2f}{cm:>11.2f}{ratio:>9.1f}{mean(bp):>9.2f}{mean(bn):>9.2f}  [{pid}]")

# correlation CD68 vs p16 and vs Ki67 across PA
def corr(a,b):
    ma,mb=mean(a),mean(b); 
    num=sum((x-ma)*(y-mb) for x,y in zip(a,b))
    da=sum((x-ma)**2 for x in a)**.5; db=sum((y-mb)**2 for y in b)**.5
    return num/(da*db) if da and db else float("nan")

def gvals(g):
    pid,vals=max(genes[g],key=lambda kv: mean(kv[1]))
    return [vals[i] for i in range(n) if is_pa[i]]

cd68=gvals("CD68")
print("\n--- Correlations across the 49 PA tumours ---")
for g in ["CDKN2A/p16","IL1B","MKI67","CD163","IL6"]:
    if g in genes:
        print(f"CD68 vs {g:12}: r = {corr(cd68,gvals(g)):+.2f}")
