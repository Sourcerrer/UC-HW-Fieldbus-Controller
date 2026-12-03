"""Build UC library symbols from datasheet pin tables (CSV: number,name,type,description).

Run: python3 mksym.py <pinout-csv-dir>
Merges the symbols into lib/symbols/UC.kicad_sym (other symbols in the file are kept).
"""
import csv
import os
import sys

from sexpr import Q, dump, parse, findall

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
LIBFILE = os.path.join(REPO, "lib", "symbols", "UC.kicad_sym")
PITCH = 2.54
PLEN = 2.54


def eff():
    return ["effects", ["font", ["size", 1.27, 1.27]]]


def prop(name, val, x, y, hide=False):
    p = ["property", Q(name), Q(val), ["at", x, y, 0]]
    if hide:
        p.append(["hide", "yes"])
    p.append(eff())
    return p


def build(name, pins, sides, ref="U", footprint="", datasheet="", desc="", fields=None):
    """pins: dict num -> (name, type). sides: dict side -> list of pin numbers (top to bottom / left to right)."""
    L, R_, T, B = (sides.get(k, []) for k in ("left", "right", "top", "bottom"))
    nmax = max([len(pins[n][0]) for n in L + R_ if n] + [4])
    w = max(2 * round((nmax * 1.27 * 0.75 * 2 + 5.08) / 2.54) * 2.54 / 2, (max(len(T), len(B)) + 1) * PITCH, 15.24)
    w = round(w / PITCH) * PITCH
    h = (max(len(L), len(R_)) + 1) * PITCH
    h = max(h, 10.16)
    h = round(h / PITCH) * PITCH
    x0, x1, y0, y1 = -w / 2, w / 2, h / 2, -h / 2
    x0, x1 = round(x0 / 1.27) * 1.27, round(x1 / 1.27) * 1.27
    y0, y1 = round(y0 / 1.27) * 1.27, round(y1 / 1.27) * 1.27
    body = ["symbol", Q(name + "_0_1"),
            ["rectangle", ["start", x0, y0], ["end", x1, y1], ["stroke", ["width", 0.254], ["type", "default"]],
             ["fill", ["type", "background"]]]]
    pl = ["symbol", Q(name + "_1_1")]

    def pin(num, x, y, ang):
        nm, typ = pins[num]
        pl.append(["pin", typ, "line", ["at", round(x, 2), round(y, 2), ang], ["length", PLEN],
                   ["name", Q(nm), eff()], ["number", Q(num), eff()]])

    for i, n in enumerate(L):
        if n:
            pin(n, x0 - PLEN, y0 - PITCH * (i + 1), 0)
    for i, n in enumerate(R_):
        if n:
            pin(n, x1 + PLEN, y0 - PITCH * (i + 1), 180)
    for i, n in enumerate(T):
        if n:
            pin(n, x0 + PITCH * (i + 1), y0 + PLEN, 270)
    for i, n in enumerate(B):
        if n:
            pin(n, x0 + PITCH * (i + 1), y1 - PLEN, 90)
    placed = set(n for n in L + R_ + T + B if n)
    missing = set(pins) - placed
    if missing:
        raise ValueError("%s: pins not placed: %s" % (name, sorted(missing)))
    sym = ["symbol", Q(name), ["pin_names", ["offset", 1.016]], ["exclude_from_sim", "no"], ["in_bom", "yes"],
           ["on_board", "yes"],
           prop("Reference", ref, x0, y0 + 1.27 + (PLEN if T else 0)),
           prop("Value", name, x0, y1 - 1.27 - (PLEN if B else 0)),
           prop("Footprint", footprint, 0, 0, True), prop("Datasheet", datasheet, 0, 0, True),
           prop("Description", desc, 0, 0, True)]
    for k, v in (fields or {}).items():
        sym.append(prop(k, v, 0, 0, True))
    sym += [body, pl, ["embedded_fonts", "no"]]
    return sym


def load_csv(path):
    out = {}
    for r in csv.DictReader(open(path)):
        out[r["number"]] = (r["name"], r["type"])
    return out


def main(pdir):
    syms = []
    # TPS274160B --------------------------------------------------------
    p = load_csv(os.path.join(pdir, "TPS274160B.csv"))
    syms.append(build("TPS274160B", p, {
        "left": ["27", "28", "1", "2", "4", "3", "11", "5", "6"],
        "right": ["24", "25", "22", "23", "14", "15", "12", "13"],
        "top": [None, "17", "18", "19", "20"],
        "bottom": ["10", None, "7", None, "9", "26", "29", None, "8", "16", "21"]},
        footprint="UC:TI_WQFN-28-1EP_4x5mm_P0.5mm_EP2.55x3.55mm_RLH0028A",
        datasheet="https://www.ti.com/lit/ds/symlink/tps274160.pdf",
        desc="Quad 160 mOhm smart high-side switch, adjustable current limit, current sense mux (version B)",
        fields={"MPN": "TPS274160BRLHR", "Manufacturer": "Texas Instruments"}))
    # CA-IS2092W --------------------------------------------------------
    p = load_csv(os.path.join(pdir, "CA-IS2092W.csv"))
    syms.append(build("CA-IS2092W", p, {
        "left": ["6", "5", "3", "4"],
        "right": ["12", "13", "10"],
        "top": ["1", None, None, None, None, None, "16"],
        "bottom": ["2", "8", None, "7", "11", "14", None, "9", "15"]},
        footprint="Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
        datasheet="https://e.chipanalog.com/Public/Uploads/uploadfile/files/20250513/CAIS2092xdatasheetVersion1.07en20241217.pdf",
        desc="Isolated half-duplex RS-485 transceiver with integrated isolated DC-DC, 0.5 Mbps",
        fields={"MPN": "CA-IS2092W", "Manufacturer": "Chipanalog"}))
    # CA-IS2062A --------------------------------------------------------
    p = load_csv(os.path.join(pdir, "CA-IS2062A.csv"))
    syms.append(build("CA-IS2062A", p, {
        "left": ["4", "1"],
        "right": ["15", "14"],
        "top": ["6", "7", None, None, None, "11", "10"],
        "bottom": ["5", "8", None, "2", "3", "13", "16", None, "12", "9"]},
        footprint="UC:Chipanalog_LGA-16_4.65x5.2mm_P0.65mm",
        datasheet="https://e.chipanalog.com/Public/Uploads/uploadfile/files/20250325/CAIS2062AdatasheetVersion1.01en20250325.pdf",
        desc="Isolated CAN FD transceiver with integrated isolated DC-DC, 5 Mbps",
        fields={"MPN": "CA-IS2062A", "Manufacturer": "Chipanalog"}))
    # STM32C5A3VGTx -----------------------------------------------------
    p = load_csv(os.path.join(pdir, "STM32C5A3VGT6.csv"))

    def key(num):
        nm = p[num][0]
        port = nm[1] if nm.startswith("P") and len(nm) > 1 else "Z"
        digits = "".join(ch for ch in nm.split("-")[0][2:] if ch.isdigit())
        return (port, int(digits or 0))
    io = [n for n, (nm, t) in p.items() if nm.startswith("P")]
    left = sorted([n for n in io if p[n][0][1] in "ABH"], key=key)
    right = sorted([n for n in io if p[n][0][1] in "CDE"], key=key)
    nrst = [n for n, (nm, t) in p.items() if nm == "NRST"]
    top = [n for n, (nm, t) in p.items() if nm in ("VDD", "VREF+", "VCAP")]
    bottom = [n for n, (nm, t) in p.items() if nm in ("VSS", "VREF-")]
    syms.append(build("STM32C5A3VGTx", p, {"left": nrst + left, "right": right, "top": top, "bottom": bottom},
                      footprint="Package_QFP:LQFP-100_14x14mm_P0.5mm",
                      datasheet="https://www.st.com/resource/en/datasheet/stm32c5a3zg.pdf",
                      desc="STM32C5A3, Arm Cortex-M33 144 MHz, 1 MB flash, LQFP100 (DS15137 Rev 3)",
                      fields={"MPN": "STM32C5A3VGT6", "Manufacturer": "STMicroelectronics"}))

    # merge into the library file
    if os.path.exists(LIBFILE):
        lib = parse(open(LIBFILE, encoding="utf-8").read())
    else:
        lib = ["kicad_symbol_lib"]
    keep = [x for x in lib if not (isinstance(x, list) and x and x[0] == "symbol"
                                   and str(x[1]) in {str(s[1]) for s in syms})]
    head = [x for x in keep if not (isinstance(x, list) and x and x[0] == "symbol")]
    others = [x for x in keep if isinstance(x, list) and x and x[0] == "symbol"]
    out = ["kicad_symbol_lib", ["version", 20251024], ["generator", Q("kicad_symbol_editor")],
           ["generator_version", Q("10.0")]] + others + syms
    open(LIBFILE, "w", encoding="utf-8").write(dump(out) + "\n")
    print("wrote", LIBFILE, ":", ", ".join(str(s[1]) for s in syms))


if __name__ == "__main__":
    main(sys.argv[1])
