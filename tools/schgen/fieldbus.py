"""Fieldbus controller - three boards, one KiCad project each (owner, 2026-12-07), references numbered from 1 per board.

  fieldbus-controller/fieldbus-controller.kicad_sch  base card
  mcu_card_h5/mcu_card_h5.kicad_sch                  MCU card STM32H563 / H573 (model with Ethernet)
  mcu_card_c5/mcu_card_c5.kicad_sch                  MCU card STM32C5A3 (model without Ethernet)

Run:  python3 fieldbus.py <KiCad share/kicad/symbols dir>
Then: check_interface.py on the three netlists (card connectors against docs/card-interface.csv).
"""
import glob
import json
import os

from ctx import D, REPO
import board_base
from pack import make_page

LIBTABLES = {
    "sym-lib-table": '(sym_lib_table\n  (version 7)\n  (lib (name "UC")(type "KiCad")(uri "${KIPRJMOD}/../lib/symbols/UC.kicad_sym")'
                     '(options "")(descr "UC-HW-Lib shared symbols"))\n)\n',
    "fp-lib-table": '(fp_lib_table\n  (version 7)\n  (lib (name "UC")(type "KiCad")(uri "${KIPRJMOD}/../lib/footprints/UC.pretty")'
                    '(options "")(descr "UC-HW-Lib shared footprints"))\n)\n',
    "design-block-lib-table": '(design_block_lib_table\n  (version 7)\n  (lib (name "UC")(type "KiCad")(uri "${KIPRJMOD}/../lib/blocks/UC.kicad_blocks")'
                              '(options "")(descr "UC-HW-Lib shared circuit blocks"))\n)\n',
}


def write_project(name, page, root_uuid):
    """One board = one KiCad project folder <repo>/<name>/ with <name>.kicad_pro and <name>.kicad_sch."""
    out = os.path.join(REPO, name)
    os.makedirs(out, exist_ok=True)
    pro = os.path.join(out, name + ".kicad_pro")
    if not os.path.exists(pro):
        json.dump({"meta": {"filename": name + ".kicad_pro", "version": 3}}, open(pro, "w"), indent=2)
    for fn, txt in LIBTABLES.items():
        if not os.path.exists(os.path.join(out, fn)):
            open(os.path.join(out, fn), "w").write(txt)
    D.project = name
    D.root_uuid = '"%s"' % root_uuid
    D._pwr = D._flg = 0
    refs, dup = D.write(out, page)
    for f in glob.glob(os.path.join(out, "*.kicad_sch")):
        if os.path.basename(f) != name + ".kicad_sch":
            os.remove(f)
    bad = {r: v for r, v in dup.items() if len({(p, u) for (_, p, u) in v}) != len(v)}
    print("%-20s page %dx%d mm, %d references" % (name, page.page_w, page.page_h,
                                                  len([r for r in refs if not r.startswith("#")])))
    if bad:
        print("DUPLICATE REFERENCES:", sorted(bad)[:30])


base, _ = make_page(D, "fieldbus-controller", "Fieldbus controller - base card (MCU cards: projects mcu_card_h5, mcu_card_c5)",
                    board_base.blocks(D, REPO), 100)
import board_mcu                                                     # noqa: E402
h5, c5 = board_mcu.pages(D, REPO)

write_project("fieldbus-controller", base, "5f1c3a52-8b0e-4f0b-9c55-0e3f6f2a7d10")
write_project("mcu_card_h5", h5, "8d2e6b14-3c7a-4f59-a0e1-6b9c2d4f7a35")
write_project("mcu_card_c5", c5, "c41f9a07-5e2b-4d83-b6a4-9f0e7c3d2b18")
