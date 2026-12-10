# /// script
# requires-python = ">=3.10, <3.13"
# dependencies = [
#     "pymol-open-source-whl",
# ]
# ///
"""Structural 'experiment': where and how firmly each drug binds.

For tovorafenib in the BRAF kinase dimer (PDB 8F7O) and selumetinib in
MEK1 bound to BRAF (PDB 7M0T): contact residues (<=4 A), polar contacts,
fraction of ligand surface buried, and whether every BRAF contact residue
lies in the part kept by the KIAA1549::BRAF 16-9 fusion (BRAF 381-766).
Also renders a close-up of tovorafenib in its pocket.
"""
import json
import os
import sys

os.environ["PYOPENGL_PLATFORM"] = "osmesa"
import pymol  # pytype: disable=import-error

pymol.pymol_argv = ["pymol", "-cq"]
pymol.finish_launching()
from pymol import cmd, stored  # pytype: disable=import-error

os.makedirs("output", exist_ok=True)
results = {}


def contacts(lig_sel, prot_sel):
    stored.r = set()
    cmd.iterate(f"byres (({prot_sel}) within 4.0 of ({lig_sel}))",
                "stored.r.add((chain, int(resi), resn))")
    return sorted(stored.r, key=lambda x: (x[0], x[1]))


def polar(lig_sel, prot_sel):
    stored.p = set()
    cmd.iterate(f"({prot_sel}) and (elem N+O) within 3.5 of (({lig_sel}) and elem N+O)",
                "stored.p.add((chain, int(resi), resn, name))")
    return sorted(stored.p)


def buried_fraction(obj, lig_sel):
    cmd.set("dot_solvent", 1)
    cmd.set("dot_density", 3)
    cmd.create("lig_alone", lig_sel)
    free = cmd.get_area("lig_alone")
    complex_area = cmd.get_area(f"{obj} and ({lig_sel})")
    cmd.delete("lig_alone")
    return free, complex_area, 1 - complex_area / free if free else 0.0


def analyse(tag, path, lig, prot_chain_sel, fusion_check):
    cmd.reinitialize()
    cmd.load(path, tag)
    if cmd.count_atoms(tag) == 0:
        print("ERROR load", path)
        cmd.quit()
        sys.exit(1)
    cmd.remove("solvent or hydro")
    out = {}
    # analyse each ligand copy separately (one per chain)
    stored.cp = set()
    cmd.iterate(f"resn {lig}", "stored.cp.add((chain, resi))")
    for ch, resi in sorted(stored.cp):
        lsel = f"resn {lig} and chain {ch} and resi {resi}"
        n_heavy = cmd.count_atoms(lsel)
        res = contacts(lsel, f"polymer and ({prot_chain_sel})")
        pol = polar(lsel, f"polymer and ({prot_chain_sel})")
        free, cpx, bur = buried_fraction(tag, lsel)
        cmd.remove("hydro")
        d = {
            "heavy_atoms": n_heavy,
            "contact_residues": [f"{c}:{n}{r}" for c, r, n in res],
            "n_contact_residues": len(res),
            "chains_touched": sorted({c for c, _, _ in res}),
            "polar_contacts": [f"{c}:{n}{r}.{a}" for c, r, n, a in pol],
            "ligand_SASA_free_A2": round(free, 1),
            "ligand_SASA_in_complex_A2": round(cpx, 1),
            "fraction_buried": round(bur, 3),
        }
        if fusion_check:
            braf = [r for c, r, n in res if c in fusion_check]
            d["all_BRAF_contacts_in_fusion_381_766"] = all(381 <= r <= 766 for r in braf)
            d["BRAF_contact_range"] = [min(braf), max(braf)] if braf else None
        out[f"{lig}_chain{ch}"] = d
    results[tag] = out


analyse("8F7O_tovorafenib", "data/8F7O.cif", "QOP", "chain A+B", fusion_check={"A", "B"})
analyse("7M0T_selumetinib", "data/7M0T.cif", "3EW", "chain A+B", fusion_check={"A"})

# also: distance from selumetinib to ATP analogue in MEK1, and MEK1 activation loop
cmd.reinitialize()
cmd.load("data/7M0T.cif", "m")
cmd.remove("solvent or hydro")
d = cmd.distance("dd", "resn 3EW", "resn ANP and chain B", mode=0)
stored.mind = []
results["7M0T_selumetinib"]["min_distance_to_ATP_A"] = round(
    min(cmd.get_distance(f"resn 3EW and id {a}", f"resn ANP and chain B and id {b}")
        for a in [x.id for x in cmd.get_model("resn 3EW").atom]
        for b in [x.id for x in cmd.get_model("resn ANP and chain B").atom]), 2)

# close-up render of tovorafenib pocket
cmd.reinitialize()
cmd.bg_color("white"); cmd.set("ray_opaque_background", 1); cmd.set("ray_shadows", 0)
cmd.load("data/8F7O.cif", "t")
cmd.remove("solvent")
cmd.hide("everything")
cmd.show("cartoon", "polymer")
cmd.color("marine", "chain A and polymer"); cmd.color("lightblue", "chain B and polymer")
cmd.set("cartoon_transparency", 0.35)
cmd.show("sticks", "resn QOP and chain A")
cmd.color("magenta", "resn QOP and elem C"); cmd.util.cnc("resn QOP")
cmd.show("sticks", "chain A and polymer and byres (resn QOP and chain A around 4) and not name N+C+O")
cmd.color("orange", "chain A and polymer and byres (resn QOP and chain A around 4) and elem C")
cmd.show("sticks", "polymer and resi 594-596 and chain A and not name N+C+O")   # DFG motif
cmd.color("red", "polymer and resi 594-596 and chain A and elem C")
cmd.orient("resn QOP and chain A")
cmd.zoom("resn QOP and chain A", 7)
cmd.png("output/5_tovorafenib_pocket.png", width=1600, height=1200, dpi=150, ray=1)
cmd.save("output/5_tovorafenib_pocket.pse")

json.dump(results, open("output/pocket_analysis.json", "w"), indent=1)
for k, v in results.items():
    print("==", k)
    for kk, vv in v.items():
        if isinstance(vv, dict):
            print("  ", kk, {x: y for x, y in vv.items() if x != "contact_residues"})
            print("     contacts:", " ".join(vv["contact_residues"]))
        else:
            print("  ", kk, vv)
cmd.quit()
