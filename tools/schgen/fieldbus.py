"""Fieldbus controller - three schematic files, one per board.

  fieldbus-controller.kicad_sch  base card (project root), with the two MCU cards as sheets
  mcu_card_h5.kicad_sch          MCU card STM32H563 / H573 (model with Ethernet)
  mcu_card_c5.kicad_sch          MCU card STM32C5A3 (model without Ethernet)

Run:  python3 fieldbus.py <KiCad share/kicad/symbols dir>
"""
import glob
import os

from ctx import D, REPO
import board_base
from pack import make_page

OUT = os.path.join(REPO, "fieldbus-controller")
os.makedirs(OUT, exist_ok=True)

top, nxt = make_page(D, "fieldbus-controller", "Fieldbus controller - base card (MCU cards on pages 2 and 3)",
                     board_base.blocks(D, REPO), 100)
import board_mcu
h5, c5 = board_mcu.pages(D, REPO)
y = top.page_h - 40
top.child(h5, "MCU card H5", 30, y, w=70)
top.child(c5, "MCU card C5", 120, y, w=70)

refs, dup = D.write(OUT, top)
bad = {r: v for r, v in dup.items() if len({(p, u) for (_, p, u) in v}) != len(v)}
keep = {"fieldbus-controller.kicad_sch", "mcu_card_h5.kicad_sch", "mcu_card_c5.kicad_sch"}
for f in glob.glob(os.path.join(OUT, "*.kicad_sch")):
    if os.path.basename(f) not in keep:
        os.remove(f)
print("pages (mm):", ["%dx%d" % (s.page_w, s.page_h) for s in (top, h5, c5)])
print("references:", len([r for r in refs if not r.startswith("#")]))
if bad:
    print("DUPLICATE REFERENCES:", sorted(bad)[:30])
