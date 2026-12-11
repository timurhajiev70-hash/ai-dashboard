# /// script
# requires-python = ">=3.10, <3.13"
# dependencies = [
#     "pymol-open-source-whl",
# ]
# ///
"""Renders BRAF / KIAA1549::BRAF-relevant structures for the research report."""
import os
import sys

os.environ["PYOPENGL_PLATFORM"] = "osmesa"
import pymol  # pytype: disable=import-error

pymol.pymol_argv = ["pymol", "-cq"]
pymol.finish_launching()
from pymol import cmd  # pytype: disable=import-error

D = "data"
O = "output"
os.makedirs(O, exist_ok=True)


def common():
    cmd.bg_color("white")
    cmd.set("ray_opaque_background", 1)
    cmd.set("cartoon_transparency", 0)
    cmd.set("antialias", 2)
    cmd.set("ray_shadows", 0)


def check(name):
    n = cmd.count_atoms(name)
    print(f"{name}: {n} atoms")
    if n == 0:
        print("ERROR: structure did not load")
        cmd.quit()
        sys.exit(1)


# ---- 1. Full-length BRAF (AlphaFold) : part lost vs kept in KIAA1549::BRAF 16-9 fusion
cmd.reinitialize(); common()
cmd.load(f"{D}/AF-P15056-F1-model_v6.cif", "braf")
check("braf")
cmd.hide("everything")
cmd.show("cartoon", "braf")
cmd.color("grey80", "braf and resi 1-380")          # lost in fusion (incl. RBD 155-227, CRD 234-280)
cmd.color("tv_red", "braf and resi 155-227")         # RBD (autoinhibition / RAS binding) - lost
cmd.color("salmon", "braf and resi 234-280")         # CRD - lost
cmd.color("lightblue", "braf and resi 381-456")      # kept linker
cmd.color("marine", "braf and resi 457-717")         # kept kinase domain
cmd.color("lightblue", "braf and resi 718-766")
cmd.set("cartoon_transparency", 0.55, "braf and resi 1-154+228-233+281-380")
cmd.orient("braf and resi 150-720")
cmd.png(f"{O}/1_braf_fusion_parts.png", width=1600, height=1200, dpi=150, ray=1)
cmd.save(f"{O}/1_braf_fusion_parts.pse")

# ---- 2. BRAF kinase dimer with tovorafenib (PDB 8F7O)
cmd.reinitialize(); common()
cmd.load(f"{D}/8F7O.cif", "c8f7o")
check("c8f7o")
cmd.remove("solvent")
cmd.hide("everything")
cmd.show("cartoon", "polymer")
cmd.color("marine", "chain A and polymer")
cmd.color("lightblue", "chain B and polymer")
cmd.show("sticks", "resn QOP")
cmd.color("magenta", "resn QOP and elem C")
cmd.util.cnc("resn QOP")
cmd.set("stick_radius", 0.3, "resn QOP")
cmd.show("sticks", "polymer and resi 509 and not name N+C+O")   # R509 dimer interface
cmd.color("orange", "polymer and resi 509 and elem C")
print("tovorafenib copies:", cmd.count_atoms("resn QOP and name C1") or cmd.count_atoms("resn QOP") )
cmd.orient("polymer")
cmd.png(f"{O}/2_braf_dimer_tovorafenib.png", width=1600, height=1200, dpi=150, ray=1)
cmd.save(f"{O}/2_braf_dimer_tovorafenib.pse")

# ---- 3. BRAF:MEK1 complex with selumetinib (PDB 7M0T)
cmd.reinitialize(); common()
cmd.load(f"{D}/7M0T.cif", "c7m0t")
check("c7m0t")
cmd.remove("solvent")
cmd.hide("everything")
cmd.show("cartoon", "polymer")
cmd.color("marine", "chain A and polymer")      # BRAF
cmd.color("forest", "chain B and polymer")      # MEK1
cmd.show("sticks", "resn 3EW")
cmd.color("yellow", "resn 3EW and elem C")
cmd.util.cnc("resn 3EW")
cmd.set("stick_radius", 0.35, "resn 3EW")
cmd.show("sticks", "resn ANP")
cmd.color("grey50", "resn ANP and elem C")
cmd.util.cnc("resn ANP")
d = cmd.distance("d", "resn 3EW", "resn ANP", mode=0)
print("selumetinib heavy atoms:", cmd.count_atoms("resn 3EW and not elem H"))
cmd.hide("labels", "d"); cmd.delete("d")
cmd.orient("polymer")
cmd.png(f"{O}/3_braf_mek1_selumetinib.png", width=1600, height=1200, dpi=150, ray=1)
# close-up of the allosteric MEK pocket
cmd.orient("resn 3EW or resn ANP")
cmd.zoom("resn 3EW or resn ANP", 9)
cmd.show("lines", "chain B and polymer and byres (resn 3EW around 4.5)")
cmd.png(f"{O}/4_selumetinib_pocket.png", width=1600, height=1200, dpi=150, ray=1)
cmd.save(f"{O}/3_braf_mek1_selumetinib.pse")
cmd.quit()
