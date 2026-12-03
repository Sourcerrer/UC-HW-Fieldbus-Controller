"""UC footprints from manufacturer land patterns. Run: python3 mkfp.py  -> lib/footprints/UC.pretty/"""
import os
import uuid

from sexpr import Q, dump

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "lib", "footprints", "UC.pretty"))


def U():
    return ["uuid", Q(str(uuid.uuid4()))]


def txt_prop(name, val, x, y, layer, hide=False, size=1.0):
    p = ["property", Q(name), Q(val), ["at", x, y, 0], ["layer", Q(layer)]]
    if hide:
        p.append(["hide", "yes"])
    p += [U(), ["effects", ["font", ["size", size, size], ["thickness", 0.15]]]]
    return p


def line(x1, y1, x2, y2, layer, w):
    return ["fp_line", ["start", x1, y1], ["end", x2, y2], ["stroke", ["width", w], ["type", "solid"]],
            ["layer", Q(layer)], U()]


def rect(x1, y1, x2, y2, layer, w):
    return ["fp_rect", ["start", x1, y1], ["end", x2, y2], ["stroke", ["width", w], ["type", "solid"]],
            ["fill", "no"], ["layer", Q(layer)], U()]


def smd(num, x, y, w, h, layers=("F.Cu", "F.Mask", "F.Paste"), rr=0.25, shape="roundrect"):
    p = ["pad", Q(num), "smd", shape, ["at", round(x, 4), round(y, 4)], ["size", w, h],
         ["layers"] + [Q(l) for l in layers]]
    if shape == "roundrect":
        p.append(["roundrect_rratio", rr])
    p.append(U())
    return p


def tht(num, x, y, size, drill, shape="circle"):
    return ["pad", Q(num), "thru_hole", shape, ["at", round(x, 4), round(y, 4)], ["size", size, size],
            ["drill", drill], ["layers", Q("*.Cu"), Q("*.Mask")], ["remove_unused_layers", "no"], U()]


def footprint(name, descr, tags, items, attr="smd", ref_y=-3.5, val_y=3.5):
    fp = ["footprint", Q(name), ["version", 20241229], ["generator", Q("uc_mkfp")], ["generator_version", Q("1.0")],
          ["layer", Q("F.Cu")], ["descr", Q(descr)], ["tags", Q(tags)],
          txt_prop("Reference", "REF**", 0, ref_y, "F.SilkS"),
          txt_prop("Value", name, 0, val_y, "F.Fab"),
          txt_prop("Footprint", "", 0, 0, "F.Fab", hide=True),
          txt_prop("Datasheet", "", 0, 0, "F.Fab", hide=True),
          txt_prop("Description", "", 0, 0, "F.Fab", hide=True),
          ["attr", attr]]
    fp += items
    fp.append(["fp_text", "user", Q("${REFERENCE}"), ["at", 0, 0, 0], ["layer", Q("F.Fab")], U(),
               ["effects", ["font", ["size", 0.6, 0.6], ["thickness", 0.09]]]])
    fp.append(["embedded_fonts", "no"])
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".kicad_mod")
    open(path, "w", encoding="utf-8").write(dump(fp) + "\n")
    return path


def tps274160b():
    """TI RLH0028A WQFN-28 4x5 mm, 0.5 mm pitch (SLVSF05A land pattern example)."""
    items = []
    pw, pl = 0.24, 0.6
    for k in range(8):                       # pins 1-8 left, top to bottom
        items.append(smd(str(1 + k), -1.9, -1.75 + 0.5 * k, pl, pw))
    for k in range(6):                       # pins 9-14 bottom, left to right
        items.append(smd(str(9 + k), -1.25 + 0.5 * k, 2.4, pw, pl))
    for k in range(8):                       # pins 15-22 right, bottom to top
        items.append(smd(str(15 + k), 1.9, 1.75 - 0.5 * k, pl, pw))
    for k in range(6):                       # pins 23-28 top, right to left
        items.append(smd(str(23 + k), 1.25 - 0.5 * k, -2.4, pw, pl))
    items.append(smd("29", 0, 0, 2.55, 3.55, layers=("F.Cu", "F.Mask"), shape="rect"))
    for x in (-0.665, 0.665):                # 6 paste windows, 76 % coverage (TI stencil example)
        for y in (-1.22, 0, 1.22):
            items.append(smd("", x, y, 1.13, 1.02, layers=("F.Paste",)))
    for x in (-0.61, 0.61):                  # thermal vias between the paste windows
        for y in (-0.61, 0.61):
            items.append(tht("29", x, y, 0.5, 0.2))
    # body (fab), silk corners, courtyard
    items.append(line(-1.5, -2.5, 2.0, -2.5, "F.Fab", 0.1))
    items.append(line(2.0, -2.5, 2.0, 2.5, "F.Fab", 0.1))
    items.append(line(2.0, 2.5, -2.0, 2.5, "F.Fab", 0.1))
    items.append(line(-2.0, 2.5, -2.0, -2.0, "F.Fab", 0.1))
    items.append(line(-2.0, -2.0, -1.5, -2.5, "F.Fab", 0.1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            items.append(line(sx * 2.11, sy * 2.61, sx * 1.61, sy * 2.61, "F.SilkS", 0.12))
            items.append(line(sx * 2.11, sy * 2.61, sx * 2.11, sy * 2.11, "F.SilkS", 0.12))
    items.append(line(-2.45, -2.11, -2.45, -1.61, "F.SilkS", 0.12))  # pin-1 mark
    items.append(rect(-2.45, -2.95, 2.45, 2.95, "F.CrtYd", 0.05))
    return footprint("TI_WQFN-28-1EP_4x5mm_P0.5mm_EP2.55x3.55mm_RLH0028A",
                     "TI RLH0028A WQFN-28 4x5 mm 0.5 mm pitch, EP 2.55x3.55 (pad 29), land pattern and 76 % paste per TI SLVSF05A, https://www.ti.com/lit/ds/symlink/tps274160.pdf",
                     "WQFN QFN 28 RLH0028A TPS274160", items)


def cais2062a():
    """Chipanalog CA-IS2062A LGA16 4.65 x 5.2 mm, 0.65 mm pitch (datasheet v1.01, recommended land pattern)."""
    items = []
    for k in range(8):                       # pins 1-8 left (logic side), top to bottom
        items.append(smd(str(1 + k), -2.425, -2.275 + 0.65 * k, 1.10, 0.35))
    for k in range(8):                       # pins 9-16 right (bus side), bottom to top
        items.append(smd(str(9 + k), 2.425, 2.275 - 0.65 * k, 1.10, 0.35))
    items.append(line(-1.825, -2.6, 2.325, -2.6, "F.Fab", 0.1))
    items.append(line(2.325, -2.6, 2.325, 2.6, "F.Fab", 0.1))
    items.append(line(2.325, 2.6, -2.325, 2.6, "F.Fab", 0.1))
    items.append(line(-2.325, 2.6, -2.325, -2.1, "F.Fab", 0.1))
    items.append(line(-2.325, -2.1, -1.825, -2.6, "F.Fab", 0.1))
    items.append(line(-1.7, -2.71, 1.7, -2.71, "F.SilkS", 0.12))
    items.append(line(-1.7, 2.71, 1.7, 2.71, "F.SilkS", 0.12))
    items.append(line(-3.1, -2.75, -2.6, -2.75, "F.SilkS", 0.12))   # pin-1 mark
    # isolation barrier: no copper between the two pad rows
    items.append(["zone", ["net", 0], ["net_name", Q("")], ["layers", Q("F.Cu"), Q("B.Cu"), Q("In1.Cu"), Q("In2.Cu")],
                  U(), ["name", Q("isolation gap")], ["hatch", "edge", 0.5],
                  ["connect_pads", ["clearance", 0]], ["min_thickness", 0.25], ["filled_areas_thickness", "no"],
                  ["keepout", ["tracks", "not_allowed"], ["vias", "not_allowed"], ["pads", "allowed"],
                   ["copperpour", "not_allowed"], ["footprints", "allowed"]],
                  ["fill", ["thermal_gap", 0.5], ["thermal_bridge_width", 0.5]],
                  ["polygon", ["pts", ["xy", -1.7, -2.6], ["xy", 1.7, -2.6], ["xy", 1.7, 2.6], ["xy", -1.7, 2.6]]]])
    items.append(rect(-3.25, -2.95, 3.25, 2.95, "F.CrtYd", 0.05))
    return footprint("Chipanalog_LGA-16_4.65x5.2mm_P0.65mm",
                     "Chipanalog LGA16 (CA-IS2062A) 4.65x5.2 mm, 0.65 mm pitch, pads 1.10x0.35, rows 4.85 mm apart (datasheet v1.01 land pattern); keep-out between the isolation sides, https://e.chipanalog.com/Public/Uploads/uploadfile/files/20250325/CAIS2062AdatasheetVersion1.01en20250325.pdf",
                     "LGA 16 CA-IS2062A isolated CAN", items)


def hf115f_1zs3():
    """Hongfa HF115F/xxx-1Z(S)3: 1 Form C, 5 mm pinning, 16 A (datasheet HF115F_en, PCB layout bottom view, mirrored)."""
    items = []
    rows = (0.0, 7.56)
    items.append(tht("A1", 0.0, rows[0], 2.2, 1.3, shape="rect"))
    items.append(tht("A2", 0.0, rows[1], 2.2, 1.3))
    for name, x in (("12", 15.12), ("11", 20.16), ("14", 25.20)):   # NC, COM, NO; both rows of each pair
        for y in rows:
            items.append(tht(name, x, y, 2.8, 1.3))
    # body 29 x 12.7, coil end 2.6 mm beyond the coil pins, centred on the two rows
    x0, x1, y0, y1 = -2.6, 26.4, 3.78 - 6.35, 3.78 + 6.35
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        items.append(line(a[0], a[1], b[0], b[1], "F.Fab", 0.1))
    s, sr = 0.12, 0.55   # right silk edge kept clear of the NO pads (body ends 1.2 mm past them)
    for a, b in (((x0 - s, y0 - s), (x1 + sr, y0 - s)), ((x1 + sr, y0 - s), (x1 + sr, y1 + s)),
                 ((x1 + sr, y1 + s), (x0 - s, y1 + s)), ((x0 - s, y1 + s), (x0 - s, y0 - s))):
        items.append(line(a[0], a[1], b[0], b[1], "F.SilkS", 0.12))
    items.append(["fp_text", "user", Q("COIL"), ["at", 4.0, 3.78, 90], ["layer", Q("F.Fab")], U(),
                  ["effects", ["font", ["size", 0.8, 0.8], ["thickness", 0.12]]]])
    # reinforced isolation coil <-> contacts (5 kV, SAF-2): no copper between the coil column and the NC column
    items.append(["zone", ["net", 0], ["net_name", Q("")], ["layers", Q("F.Cu"), Q("B.Cu"), Q("In1.Cu"), Q("In2.Cu")],
                  U(), ["name", Q("coil-contact isolation")], ["hatch", "edge", 0.5],
                  ["connect_pads", ["clearance", 0]], ["min_thickness", 0.25], ["filled_areas_thickness", "no"],
                  ["keepout", ["tracks", "not_allowed"], ["vias", "not_allowed"], ["pads", "allowed"],
                   ["copperpour", "not_allowed"], ["footprints", "allowed"]],
                  ["fill", ["thermal_gap", 0.5], ["thermal_bridge_width", 0.5]],
                  ["polygon", ["pts", ["xy", 2.0, y0], ["xy", 13.4, y0], ["xy", 13.4, y1], ["xy", 2.0, y1]]]])
    items.append(rect(x0 - 0.5, y0 - 0.5, x1 + 0.85, y1 + 0.5, "F.CrtYd", 0.05))
    return footprint("Relay_SPDT_Hongfa_HF115F-1ZS3",
                     "Hongfa HF115F 1 Form C 16 A, 5 mm pinning (order code version 3), 8 x 1.3 mm holes, contact pins paired; "
                     "copper keep-out between coil and contacts for the 5 kV reinforced rating, "
                     "https://source.hongfa.com/Uploads/Product/PDF/HF115F_en.pdf",
                     "relay SPDT 16A HF115F", items, attr="through_hole", ref_y=-4.0, val_y=11.5)


if __name__ == "__main__":
    for f in (tps274160b, cais2062a, hf115f_1zs3):
        print("wrote", f())
