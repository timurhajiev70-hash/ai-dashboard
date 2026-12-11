import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

OUT="/home/user/ai-dashboard/research/braf/output"
genes=["CD68","AIF1","CSF1R","C1QA","TYROBP","TREM2","MERTK","CX3CR1","P2RY12","CD163","MRC1",
       "GFAP","OLIG2","SOX2","APOD","CDKN1A","CDKN2A","SERPINE1","IL1B","IL6","CXCL8",
       "CD47","SIRPA","BCL2","CD3E","CD8A","NKG7","GNLY"]
clusters=["0","1","2","3","4"]
cl_names={"0":"Опухоль A\n(GFAP/APOD)","1":"Опухоль B\n(GFAP/OLIG2)","2":"Макрофаги/\nмикроглия",
          "3":"T / NK","4":"Воспалит.\nмиелоид."}
def load(g):
    d=json.load(open(f"genes/{g}.json"))
    return {k:(sum(v["y"])/len(v["y"]) if v["y"] else 0, len(v["y"])) for k,v in d["values"].items()}
data={g:load(g) for g in genes}
sizes={k:data["CD68"][k][1] for k in clusters}
total=sum(sizes.values())

# ---- Figure 1: cellular composition ----
fig,ax=plt.subplots(figsize=(7,3.4))
comp={"Опухолевые клетки":sizes["0"]+sizes["1"],
      "Макрофаги/микроглия":sizes["2"],
      "T / NK":sizes["3"],
      "Воспалит. миелоид.":sizes["4"]}
cols=["#4C72B0","#C44E52","#55A868","#DD8452"]
left=0
for (lab,val),c in zip(comp.items(),cols):
    pct=100*val/total
    ax.barh(0,val,left=left,color=c,edgecolor="white")
    if pct>4: ax.text(left+val/2,0,f"{lab}\n{pct:.0f}%  (n={val})",ha="center",va="center",color="white",fontsize=9,fontweight="bold")
    left+=val
ax.set_xlim(0,total); ax.set_ylim(-0.5,0.5); ax.set_yticks([])
ax.set_xlabel(f"число клеток (всего {total}, набор SCP271 — 6 пилоцитарных астроцитом)")
ax.set_title("Клеточный состав пилоцитарной астроцитомы (single-cell)\n57% опухоль · 43% иммунные клетки",fontsize=11,fontweight="bold")
for s in ["top","right","left"]: ax.spines[s].set_visible(False)
plt.tight_layout(); plt.savefig(f"{OUT}/fig1_composition.png",dpi=150); plt.close()

# ---- Figure 2: marker heatmap (z-score of log TPM across clusters) ----
panel=["CD68","CSF1R","C1QA","TYROBP","TREM2","MERTK","CX3CR1","CD163","MRC1",
       "GFAP","OLIG2","APOD","CDKN1A","IL1B","CXCL8","CD47","SIRPA","CD3E","NKG7","GNLY"]
M=np.array([[np.log1p(data[g][c][0]) for c in clusters] for g in panel])
Z=(M-M.mean(1,keepdims=True))/(M.std(1,keepdims=True)+1e-9)
fig,ax=plt.subplots(figsize=(6.2,8))
im=ax.imshow(Z,aspect="auto",cmap="RdBu_r",vmin=-1.6,vmax=1.6)
ax.set_xticks(range(5)); ax.set_xticklabels([cl_names[c] for c in clusters],fontsize=8)
ax.set_yticks(range(len(panel))); ax.set_yticklabels(panel,fontsize=8)
ax.set_title("Маркёры по кластерам (z-score log TPM)",fontsize=11,fontweight="bold")
# group separators
for y in [8.5]: ax.axhline(y,color="k",lw=0.8)
cbar=plt.colorbar(im,ax=ax,fraction=0.046,pad=0.04); cbar.set_label("относит. экспрессия",fontsize=8)
plt.tight_layout(); plt.savefig(f"{OUT}/fig2_heatmap.png",dpi=150); plt.close()

# ---- Figure 3: bulk GSE44971 fold-change PA vs cerebellum ----
# values from analyze2.py (log2) -> fold
bulk={"CD68":10.1,"CD163":13.8,"AIF1/IBA1":17.5,"TYROBP":7.9,"TREM2":7.7,
      "MERTK":2.6,"IL1B":6.9,"IL6":2.8,"CDKN2A/p16":4.9,"CD47":2.1,"MKI67":0.3}
labels=list(bulk.keys()); vals=[bulk[k] for k in labels]
colors=["#C44E52" if "MKI67" in l else ("#55A868" if l in("TREM2","MERTK","TYROBP") else "#4C72B0") for l in labels]
fig,ax=plt.subplots(figsize=(7,3.8))
y=np.arange(len(labels))
ax.barh(y,[np.log2(v) for v in vals],color=colors,edgecolor="white")
ax.set_yticks(y); ax.set_yticklabels(labels,fontsize=9); ax.invert_yaxis()
ax.axvline(0,color="k",lw=0.8)
for i,v in enumerate(vals): ax.text(np.log2(v)+(0.1 if v>=1 else -0.1),i,f"{v:.1f}×",va="center",ha="left" if v>=1 else "right",fontsize=8)
ax.set_xlabel("log2(ПА / нормальный мозжечок)")
ax.set_title("Bulk-экспрессия, 49 ПА vs 9 норм (GSE44971)\nиммунные ↑ 8–17× · пролиферация (MKI67) ↓",fontsize=11,fontweight="bold")
for s in ["top","right"]: ax.spines[s].set_visible(False)
plt.tight_layout(); plt.savefig(f"{OUT}/fig3_bulk.png",dpi=150); plt.close()

# ---- save results json ----
res={"scp271":{"total_cells":total,"cluster_sizes":sizes,
     "cluster_identity":{"0":"tumor/glial (GFAP+ APOD+)","1":"tumor/glial (GFAP+ OLIG2+)",
        "2":"macrophage/microglia (CD68+ TREM2+)","3":"T/NK (CD3E+ NKG7+ GNLY+)",
        "4":"inflammatory myeloid (CXCL8-hi IL1B-hi)"},
     "immune_fraction":round((sizes['2']+sizes['3']+sizes['4'])/total,3),
     "mean_TPM":{g:{c:round(data[g][c][0],1) for c in clusters} for g in panel}}}
json.dump(res,open(f"{OUT}/scp271_results.json","w"),indent=2,ensure_ascii=False)
print("figures + results written to",OUT)
print("immune fraction =",res["scp271"]["immune_fraction"])
