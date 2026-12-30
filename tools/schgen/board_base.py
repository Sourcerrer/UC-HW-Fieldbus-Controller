"""Base card: each function drawn as a wired circuit block."""
import csv
import os

from draw import Block, G
from pinmap import mcu_note
from parts import (S, R, C, LED, SCHOTTKY, TVS33, TVS33CA, ZENER12, D4148, BAT54S, PFET_REV, AO3400, AO3401, PTC185,
                   PTC50, PTC100, RSURGE_56, TERM, TERM5, SOT23)


def rev_pfet_input(b, ref_j, ref_f, ref_q, ref_r, ref_d, term_spec, ptc, x, y):
    """Terminal (pin 2 = +, pin 1 = 0 V) -> optional PTC -> reverse-polarity P-FET. Returns the FET source point."""
    j = b.add_at(term_spec, ref_j, "2", (x, y), rot=180)
    p1 = b.P(j, "1")
    b.gnd(b.w(p1, (p1[0] + G, p1[1])))
    a = b.P(j, "2")
    if ptc:
        _, a = b.series(ptc, ref_f, a, gap=2 * G)
    q = b.add_at(PFET_REV, ref_q, "D", (a[0] + 2 * G, y), rot=90)
    b.w(a, b.P(q, "D"))
    s, g = b.P(q, "S"), b.P(q, "G")
    gn = b.w(g, (g[0], g[1] + G))
    b.shunt(R("100k"), ref_r, gn)
    xz = s[0] + G
    d = b.add_at(ZENER12, ref_d, "K", (xz, y + G), rot=270)
    b.w((xz, y), b.P(d, "K"))
    b.w(b.P(d, "A"), (xz, gn[1]), gn)
    return s


def pull_down(b, net, ref, x, y, val="100k", note="keeps the line off while the MCU is in reset", dnp=False):
    r = b.add(R(val, notes=note, dnp=dnp), ref, x, y)
    b.lab(net, b.w(b.P(r, "1"), (b.P(r, "1")[0], b.P(r, "1")[1] - G)), "u")
    b.gnd(b.P(r, "2"))


def pull_up(b, net, ref, x, y, val="10k", note=""):
    r = b.add(R(val, notes=note), ref, x, y)
    b.rail("+3V3", b.P(r, "1"), "u")
    b.lab(net, b.w(b.P(r, "2"), (b.P(r, "2")[0], b.P(r, "2")[1] + G)), "d")


# ====================================================================== power input
def power_input(D):
    b = Block(D, "power_input", "Power input - DC IN, stack-bus feed, USB OR, field 24 V")
    y = 20.32
    s = rev_pfet_input(b, "J1", "F1", "Q1", "R1", "D1",
                       TERM(2, "DC IN 5-32V", "1727010", "pin 1 = 0 V, pin 2 = +; pluggable 3.81 mm per D-34"),
                       PTC185, 15.24, y)
    xt = s[0] + 5 * G
    b.shunt(TVS33, "D2", (xt, y), top="K", bot="A", rot=270)
    xc = xt + 4 * G
    b.shunt(C("47u", "CP8x10"), "C1", (xc, y))
    d3 = b.add_at(SCHOTTKY, "D3", "A", (xc + 4 * G, y), rot=180)
    b.w(s, b.P(d3, "A"))
    b.lab("VIN_DC", (xc + 2 * G, y), "u")
    k = b.P(d3, "K")
    b.rail("BUS_V", b.w(k, (k[0] + 2 * G, y)), "u")
    b.gnd((5.08, y + 12 * G))
    b.flag((5.08, y + 12 * G), "u")                  # GND is driven only by connectors

    # stack bus and USB into VIN_SYS
    y2 = y + 30.48
    x0 = 20.32
    b.rail("BUS_V", (x0, y2), "u")
    b.flag((x0 + G, y2), "u")
    b.shunt(TVS33, "D6", (x0 + 3 * G, y2), top="K", bot="A", rot=270)
    d4 = b.add_at(SCHOTTKY, "D4", "A", (x0 + 7 * G, y2), rot=180)
    b.w((x0, y2), b.P(d4, "A"))
    k4 = b.P(d4, "K")
    xv = k4[0] + 3 * G
    b.w(k4, (xv + 4 * G, y2))
    b.rail("VIN_SYS", (xv + 4 * G, y2), "u")
    b.flag((xv + 2 * G, y2), "u")
    y3 = y2 + 10.16
    b.lab("IF_VBUS_USB", (x0, y3), "l")
    d5 = b.add_at(SCHOTTKY, "D5", "A", (x0 + 7 * G, y3), rot=180)
    b.w((x0, y3), b.P(d5, "A"))
    b.w(b.P(d5, "K"), (xv, y3), (xv, y2))

    # field 24 V for the high-side outputs
    y4 = y3 + 25.4
    s2 = rev_pfet_input(b, "J2", None, "Q2", "R2", "D7",
                        TERM(2, "FIELD 24V", "1727010", "pin 1 = 0 V, pin 2 = +24 V field supply (PWR-3)"),
                        None, 15.24, y4)
    xt = s2[0] + 5 * G
    b.shunt(TVS33, "D8", (xt, y4), top="K", bot="A", rot=270)
    b.shunt(C("10u", "1206"), "C2", (xt + 4 * G, y4))
    b.shunt(C("47u", "CP8x10"), "C3", (xt + 8 * G, y4))
    end = (xt + 13 * G, y4)
    b.w(s2, end)
    b.rail("24V_FIELD", end, "u")
    b.flag((xt + 11 * G, y4), "u")
    b.explain('HOW IT WORKS', 'DC IN 5-32 V -> F1 (PTC, 1.85 A) -> Q1 reverse-polarity P-FET: it conducts only when + is on J1 pin 2; D1 holds the gate-source at 12 V max.', 'D2 clamps surges on VIN_DC (D-42c open). D3 lets this module feed the stack bus BUS_V; D4 takes power from the bus.', 'VIN_SYS = diode-OR of the stack bus (D4) and VBUS from the USB-C on the MCU card (D5): the module runs from its own input, the bus or USB.', 'Field 24 V (J2) -> Q2 reverse protection -> 24V_FIELD, used only by the high-side outputs (PWR-3).', 'Open: D-42c - SMBJ33A clamps at 53 V, above the buck (38 V) and the high-side switch (48 V) ratings.', 'Proposed, not fitted: a direct DC IN -> VIN_SYS diode and a PTC on VIN_SYS (02_Specifications 4.2).')
    return b.finish()


# ====================================================================== 5 V buck, 3.3 V LDO, input monitor
def power_rails(D):
    b = Block(D, "power_rails", "5 V buck (LMR51420) - 3.3 V LDO (TLV757P) - input voltage monitor")
    ux, uy = 76.2, 30.48
    u = b.add(S("Regulator_Switching:LMR51430", "LMR51420XDDCR", "Package_TO_SOT_SMD:TSOT-23-6", "LMR51420XDDCR",
                "Texas Instruments", alt="Diodes AP64200SP-13 (footprint change)",
                notes="symbol LMR51430 (same SOT-23-6 pinout); VFB 0.6 V"), "U1", ux, uy)
    vin = b.P(u, "VIN")
    x_in0 = vin[0] - 55.88
    b.w(vin, (x_in0, vin[1]))
    b.rail("VIN_SYS", (x_in0, vin[1]), "u")
    for i, (ref, spec) in enumerate((("C4", C("47u", "CP8x10")), ("C1", C("10u", "1206")), ("C2", C("10u", "1206")),
                                     ("C3", C("100n")))):
        b.shunt(spec, ref, (x_in0 + (3 + 2 * i) * G, vin[1]))
    x_en = vin[0] - 7 * G
    r1 = b.add_at(R("100k", notes="UVLO about 4.4 V"), "R1", "1", (x_en, vin[1]))
    r2 = b.add_at(R("39k"), "R2", "1", b.P(r1, "2"))
    b.gnd(b.P(r2, "2"))
    en = b.P(u, "EN")
    tap = b.P(r1, "2")
    b.w(tap, (en[0] - G, tap[1]), (en[0] - G, en[1]), en)
    b.gnd(b.P(u, "GND"))
    cb, sw, fb = b.P(u, "CB"), b.P(u, "SW"), b.P(u, "FB")
    c5 = b.add_at(C("100n"), "C5", "2", (cb[0] + 2 * G, cb[1]))
    b.w(cb, b.P(c5, "2"))
    c5t = b.P(c5, "1")
    b.w(c5t, (c5t[0] + 2 * G, c5t[1]), (c5t[0] + 2 * G, sw[1]))
    l1 = b.add_at(S("Device:L", "10uH", "Inductor_SMD:L_Wuerth_HCI-1040", "74437346100", "Wurth Elektronik",
                    notes="footprint to check against 74437346100"), "L1", "1", (sw[0] + 6 * G, sw[1]), rot=90)
    b.w(sw, b.P(l1, "1"))
    out = b.P(l1, "2")
    x_fb = out[0] + 3 * G
    r3 = b.add_at(R("100k"), "R3", "1", (x_fb, out[1]))
    r4 = b.add_at(R("13.7k", notes="Vout = 0.6 x (1 + 100k / 13.7k) = 4.98 V"), "R4", "1", b.P(r3, "2"))
    b.gnd(b.P(r4, "2"))
    fbn = b.P(r3, "2")
    b.w(fb, (x_fb - G, fb[1]), (x_fb - G, fbn[1]), fbn)
    x_end = x_fb + 10 * G
    b.w(out, (x_end, out[1]))
    for i, ref in enumerate(("C6", "C7", "C8")):
        b.shunt(C("10u", "0805"), ref, (x_fb + (3 + 2 * i) * G, out[1]))
    b.rail("+5V", (x_end, out[1]), "u")
    b.flag((x_end - G, out[1]), "u")

    # LDO
    lx, ly = ux + 5 * G, uy + 30.48
    u2 = b.add(S("Regulator_Linear:TLV75733PDBV", "TLV75733PDYDR", "Package_TO_SOT_SMD:SOT-23-5", "TLV75733PDYDR",
                 "Texas Instruments", alt="Diodes AP7361C-33E-13 (footprint change)",
                 notes="DYD package with thermal pad - footprint to make; 3V3 budget about 0.25 A (S-5)"), "U2", lx, ly)
    pin = b.P(u2, "IN")
    xi = pin[0] - 8 * G
    b.rail("+5V", (xi, pin[1]), "u")
    b.w((xi, pin[1]), pin)
    pe = b.P(u2, "EN")
    b.w((pin[0] - G, pin[1]), (pin[0] - G, pe[1]), pe)
    b.shunt(C("10u", "0805"), "C9", (xi + 2 * G, pin[1]))
    po = b.P(u2, "OUT")
    xo = po[0] + 9 * G
    b.w(po, (xo, po[1]))
    b.shunt(C("10u", "0805"), "C10", (po[0] + 3 * G, po[1]))
    b.shunt(C("100n"), "C11", (po[0] + 5 * G, po[1]))
    b.rail("+3V3", (xo, po[1]), "u")
    b.nc(u2, "NC")
    b.gnd(b.P(u2, "GND"))

    # input voltage monitor
    t, bt, tap = b.divider(R("140k", notes="0-36 V -> 0-2.4 V"), "R5", R("10k"), "R6", 20.32, ly - 2.54, rail="VIN_SYS")
    n2 = b.w(tap, (tap[0] + 2 * G, tap[1]))
    b.shunt(C("100n"), "C12", n2)
    _, e = b.series(R("1k"), "R7", n2, gap=2 * G)
    b.lab("IF_VIN_MON", b.w(e, (e[0] + 2 * G, e[1])), "r")
    b.explain('HOW IT WORKS', 'U1 buck: VIN_SYS (5-32 V) -> +5V, 2 A. R1/R2 start it at about 4.4 V; R3/R4 set 0.6 V x (1 + 100k/13.7k) = 4.98 V; C5 bootstraps the high-side switch.', 'U2 LDO: +5V -> +3V3 for the MCU card and logic (keep the 3V3 load near 0.25 A: LDO heat, 02_Specifications S-5).', "R5/R6 scale VIN_SYS 0-36 V to 0-2.4 V for the MCU ADC: power-fail detect and the 'no relays below x V' rule.")
    b.explain('', 'CONNECTS TO THE MCU', *mcu_note(['IF_VIN_MON'], CONN_PIN))
    return b.finish()


# ====================================================================== output enable, relay coil supply
def output_enable(D):
    b = Block(D, "output_enable", "Output enable - relay coil supply cut (IO-4)")
    qx, qy = 30.48, 25.4
    q1 = b.add(AO3401, "Q1", qx, qy, rot=180)
    b.rail("+5V", b.P(q1, "S"), "u")
    d = b.P(q1, "D")
    n_rly = b.w(d, (d[0], d[1] + 2 * G))
    b.shunt(C("10u", "0805"), "C4", n_rly)
    e = b.w(n_rly, (n_rly[0] - 3 * G, n_rly[1]))
    b.rail("5V_RLY", e, "l")
    b.flag((n_rly[0] - G, n_rly[1]), "u")
    g = b.P(q1, "G")
    pg = b.w(g, (g[0] + 6 * G, g[1]))
    b.pullup(R("10k"), "R6", pg, "+5V")
    q2 = b.add_at(AO3400, "Q2", "D", (pg[0], pg[1] + 3 * G))
    b.w(pg, b.P(q2, "D"))
    b.gnd(b.P(q2, "S"))
    _, e = b.series(R("100"), "R7", b.P(q2, "G"), gap=G, d="l", a="2", b="1")
    b.lab("IF_OUT_EN", b.w(e, (e[0], e[1] + G)), "d")
    r5 = b.add(R("100k", notes="outputs off while the MCU is in reset or absent"), "R5", qx + 2 * G, qy + 16 * G)
    b.lab("IF_OUT_EN", b.w(b.P(r5, "1"), (b.P(r5, "1")[0], b.P(r5, "1")[1] - G)), "u")
    b.gnd(b.P(r5, "2"))
    b.explain("HOW IT WORKS",
              "There is no external watchdog: the MCU's own IWDG (hardware mode, started by option byte, cannot be stopped by firmware)",
              "resets the MCU on a hang. While the MCU is in reset its pins float: R5 pulls OUT_EN low, Q2 turns off and Q1 opens",
              "the relay coil supply 5V_RLY; the high-side outputs turn off through the TPS4H160B's internal IN pull-downs (IO-4).")
    b.explain('', 'CONNECTS TO THE MCU', *mcu_note(['IF_OUT_EN'], CONN_PIN))
    return b.finish()


# ====================================================================== relays
def relay_row(b, k, x, y):
    """Relay channel k: coil + LED from 5V_RLY to the driver output, contacts to the fused terminal."""
    n = 10 * k
    rel = b.add(S("Relay:FINDER-40.31", "HF115F/005-1ZS3", "UC:Relay_SPDT_Hongfa_HF115F-1ZS3", "HF115F/005-1ZS3", "Hongfa",
                  alt="HF115F/005-1ZS3A (AgSnO2, same footprint) / Omron G2RL-1 DC5",
                  notes="symbol FINDER-40.31: A1/A2 coil, 11 COM, 12 NC, 14 NO; owner's quote only"), "K%d" % k, x, y)
    b.pin_rail(rel, "A1", "5V_RLY")
    a2 = b.P(rel, "A2")
    drv = b.w(a2, (a2[0], a2[1] + G))
    b.lab("RLY%d_DRV" % k, b.w(drv, (drv[0], drv[1] + G)), "d")
    # coil LED
    xl = x - 6 * G
    r1 = b.add(R("1.5k"), "R%d" % (n + 1), xl, y - 2 * G)
    b.rail("5V_RLY", b.P(r1, "1"), "u")
    led = b.add_at(LED("green"), "D%d" % (n + 1), "A", b.P(r1, "2"), rot=90)
    kk = b.P(led, "K")
    b.w(kk, (kk[0], drv[1]), drv)
    # contacts
    nc, no, com = b.P(rel, "12"), b.P(rel, "14"), b.P(rel, "11")
    xt = x + 34 * G
    t = b.add_at(TERM5, "J%d" % k, "1", (xt, y - G))
    p_nc, p_no, p_com = b.P(t, "1"), b.P(t, "2"), b.P(t, "3")
    b.w(nc, (nc[0], y - 5 * G), (xt - 5 * G, y - 5 * G), (xt - 5 * G, p_nc[1]), p_nc)
    xs = x + 5 * G
    b.w(no, (no[0], y - 4 * G), (xt - 7 * G, y - 4 * G), (xt - 7 * G, p_no[1]), p_no)
    yc = y + 5 * G
    f = b.add_at(S("Device:Fuse", "T10A", "Fuse:Fuseholder_Clip-5x20mm_Keystone_3517_Inline_P23.11x6.76mm_D1.70mm_Horizontal",
                   "0215010.MXP", "Littelfuse",
                   notes="5x20 time-lag in shock-safe holder 696309001002 (footprint to check); owner's quote only"),
                 "F%d" % k, "1", (x + 16 * G, yc), rot=90)
    b.w(com, (com[0], yc), b.P(f, "1"))
    fe = b.P(f, "2")
    b.w(fe, (xt - 3 * G, yc), (xt - 3 * G, p_com[1]), p_com)
    # contact snubber between NO and COM (relay side of the fuse)
    r2 = b.add_at(S("Device:R", "100 1W", "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal",
                    "PR01000101000JR500", "Vishay", notes="contact snubber"), "R%d" % (n + 2), "1", (xs + 3 * G, y - 4 * G))
    c1 = b.add_at(S("Device:C", "100n X2", "Capacitor_THT:C_Rect_L13.0mm_W5.0mm_P10.00mm_FKS3_FKP3_MKS4",
                    "890324023023", "Wurth Elektronik", notes="275 VAC X2 snubber"), "C%d" % (n + 1), "1", b.P(r2, "2"))
    b.w(b.P(c1, "2"), (b.P(c1, "2")[0], yc))


def relays(D):
    b = Block(D, "relays", "Relays RL1-RL6 - SPDT 16 A, coil LED, contact snubber, front fuse (SAF-2)")
    u = b.add(S("Transistor_Array:TPL7407LAD", "TPL7407LDR", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "TPL7407LDR",
                "Texas Instruments", alt="ST ULN2003D1013TR", notes="COM to 5V_RLY for the coil clamps"), "U1", 25.4, 50.8)
    for i in range(1, 7):
        b.pin_lab(u, "IN%d" % i, "RLY%d" % i, 2)
        b.pin_lab(u, "OUT%d" % i, "RLY%d_DRV" % i, 2)
    e7 = b.stub(u, "IN7", 1)
    b.gnd(e7)
    b.nc(u, "OUT7")
    b.pin_rail(u, "COM", "5V_RLY")
    b.gnd(b.P(u, "GND"))
    b.decap(C("100n"), "C1", 15.24, 85.0, rail="5V_RLY")
    for i in range(6):
        pull_down(b, "RLY%d" % (i + 1), "R%d" % (2 + i), 7.62 + i * 6 * G, 112.0)
    for k in range(1, 7):
        col, row = (k - 1) // 3, (k - 1) % 3
        relay_row(b, k, 88.9 + col * 116.84, 33.02 + row * 43.18)
    b.explain('HOW IT WORKS', 'U1 sinks each coil current when its RLYx line (from the MCU) is high; its COM pin clamps the coil kick to 5V_RLY. 100 k pull-downs hold the lines low in reset.', 'Per channel: the LED across the coil shows the drive; the 100 R / 100 nF X2 snubber across COM-NO saves the contact;', 'the 10 A time-lag fuse in COM is reachable from the front; the 300 V terminal stays 8 mm from SELV parts (SAF-2).', '5V_RLY is switched off by the watchdog block whenever the MCU is not running.')
    return b.finish()


# ====================================================================== digital inputs
def di_row(b, k, x, y, out_net, com_net="DI_COM", in_net=None, n=None):
    n = 10 * k if n is None else n
    ya = y - G
    b.lab(in_net or "DI%d_IN" % k, (x, ya), "l")
    _, n1 = b.series(R("3.9k", "1206", mpn="ERJ-P08F3901V", mfr="Panasonic", notes="anti-surge"), "R%d" % (n + 1),
                     (x, ya), gap=G)
    n1 = b.w(n1, (n1[0] + G, ya))
    led = b.add_at(LED("green"), "D%d" % (n + 1), "A", (n1[0] + G, ya), rot=180)
    b.w(n1, b.P(led, "A"))
    u = b.add(S("Isolator:LTV-817S", "LTV-217-TP1-B-G", "Package_SO:SOP-4_3.8x4.1mm_P2.54mm", "LTV-217-TP1-B-G", "Lite-On",
                notes="symbol LTV-817S (same pinout)"), "U%d" % (n + 1), x + 16 * G, y)
    pa, pk, pc, pe = b.P(u, "1"), b.P(u, "2"), b.P(u, "4"), b.P(u, "3")
    b.w(b.P(led, "K"), pa)
    xr = pa[0] - 2 * G
    r2 = b.add_at(R("2.2k", notes="OFF threshold - value to confirm"), "R%d" % (n + 2), "1", (xr, ya))
    yb = b.P(r2, "2")[1]
    b.w(pk, (pk[0] - G, pk[1]), (pk[0] - G, yb), b.P(r2, "2"))
    d2 = b.add_at(D4148, "D%d" % (n + 2), "K", n1, rot=270)
    b.w(b.P(r2, "2"), b.P(d2, "A"))
    b.lab(com_net, b.w(b.P(d2, "A"), (b.P(d2, "A")[0], yb + G)), "d")
    b.gnd(b.w(pe, (pe[0], pe[1] + G)))
    node = b.w(pc, (pc[0] + 2 * G, pc[1]))
    b.pullup(R("4.7k"), "R%d" % (n + 3), node)
    b.shunt(C("1n"), "C%d" % (n + 1), node)
    b.lab(out_net, b.w(node, (node[0] + 3 * G, node[1])), "r")


def digital_inputs(D):
    b = Block(D, "digital_inputs", "Digital inputs DI1-DI6 - 24 V IEC 61131-2, opto-isolated, LED in the current path")
    t = b.add(TERM(7, "DI1-DI6 COM", "1727065"), "J1", 20.32, 40.64)
    for i in range(1, 7):
        b.pin_lab(t, str(i), "DI%d_IN" % i, 2)
    b.pin_lab(t, "7", "DI_COM", 2)
    b.note("DI1-DI2: pulse counters", 7.62, 63.5)
    for k in range(1, 7):
        col, row = (k - 1) // 3, (k - 1) % 3
        di_row(b, k, 45.72 + col * 96.52, 25.4 + row * 27.94, "IF_DI%d" % k)
    b.explain('HOW IT WORKS (one channel)', '24 V input (IEC 61131-2): R1 3.9 k limits the current to about 5 mA; D1 in the current path shows the input state; U1 isolates it.', 'R2 across the opto LED sets the OFF threshold; D2 takes the current if the input is wired in reverse.', 'Output: open collector with 4.7 k pull-up to 3V3 and 1 nF filter - input ON reads low. DI1-DI2 go to timer inputs (pulse counters).')
    b.explain('', 'CONNECTS TO THE MCU', *mcu_note(['IF_DI1', 'IF_DI2', 'IF_DI3', 'IF_DI4', 'IF_DI5', 'IF_DI6'], CONN_PIN))
    return b.finish()


# ====================================================================== analog inputs
def ai_row(b, k, x, y, mode_net, led_net, b_net, n=None, in_net=None):
    """AI front end: PTC, TVS, 4-20 mA shunt + mode FET, 0-10 V divider, clamp, LED. Ends at node b_net (to the buffer)."""
    n = 10 * k if n is None else n
    b.lab(in_net or "AI%d_IN" % k, (x, y), "l")
    _, ap = b.series(PTC50, "F%d" % (n + 1), (x, y), gap=G)
    b.shunt(S("Device:D_TVS", "SMF12CA", "Diode_SMD:D_SOD-123F", "SMF12CA", "Littelfuse"), "D%d" % (n + 1),
            (ap[0] + 2 * G, y), top="A2", bot="A1", rot=90)
    xr = ap[0] + 6 * G
    r1 = b.add_at(R("100", "1206", mpn="TNPW1206100RBEEA", mfr="Vishay", notes="4-20 mA shunt, 0.1 %"),
                  "R%d" % (n + 1), "1", (xr, y))
    q = b.add_at(AO3400, "Q%d" % (n + 1), "D", b.P(r1, "2"))
    b.gnd(b.P(q, "S"))
    b.lab(mode_net, b.stub(q, "G", 1), "l")
    r2 = b.add_at(R("31.6k", mpn="RT0603BRD0731K6L", notes="0.1 %: 10 V -> 2.40 V"), "R%d" % (n + 2), "1",
                  (xr + 4 * G, y), rot=90)
    bn = (b.P(r2, "2")[0] + 2 * G, y)
    b.w(ap, b.P(r2, "1"))
    b.w(b.P(r2, "2"), bn)
    b.shunt(R("10k", mpn="RT0603BRD0710KL", notes="0.1 %"), "R%d" % (n + 3), bn)
    b.shunt(C("10n"), "C%d" % (n + 1), (bn[0] + 4 * G, y))
    xn = bn[0] + 11 * G
    cl = b.add_at(BAT54S, "D%d" % (n + 2), "COM", (xn, y + 5 * G), rot=90)
    b.w((xn, y), b.P(cl, "COM"))
    b.rail("+3V3", b.P(cl, "K"), "u")
    b.gnd(b.P(cl, "A"))
    end = (xn + 2 * G, y)
    b.w(bn, end)
    b.lab(b_net, end, "r")
    # input LED (signal present / fault, from the expander)
    rl = b.add_at(R("1k"), "R%d" % (n + 4), "1", (x + G, y + 8 * G), rot=90)
    b.lab(led_net, b.w((x, y + 8 * G), b.P(rl, "1")), "l") if False else None
    b.lab(led_net, b.P(rl, "1"), "l")
    led = b.add_at(LED("green"), "D%d" % (n + 3), "A", (b.P(rl, "2")[0] + G, y + 8 * G), rot=180)
    b.w(b.P(rl, "2"), b.P(led, "A"))
    b.gnd(b.w(b.P(led, "K"), (b.P(led, "K")[0] + G, y + 8 * G)))


def buffer_stage(b, ref, unit, x, y, in_net, out_net, rref, cref, opamp_spec):
    """Unity buffer + 100 R / 10 nF to the ADC."""
    a = b.add(opamp_spec, ref, x, y + G, unit=unit)
    pp, pm = b.P(a, "+") if False else None, None
    pins = [p for p in a.pins()]
    plus = next(p["num"] for p in pins if p["name"] == "+")
    minus = next(p["num"] for p in pins if p["name"] == "-")
    outp = next(p["num"] for p in pins if p["name"] == "" and p["type"] == "output")
    b.lab(in_net, b.stub(a, plus, 2), "l")
    o = b.P(a, outp)
    m = b.P(a, minus)
    b.w(o, (o[0] + G, o[1]), (o[0] + G, m[1] + 2 * G), (m[0] - G, m[1] + 2 * G), (m[0] - G, m[1]), m)
    _, e = b.series(R("100"), rref, (o[0] + G, o[1]), gap=2 * G)
    node = b.w(e, (e[0] + 2 * G, e[1]))
    b.shunt(C("10n"), cref, node)
    b.lab(out_net, b.w(node, (node[0] + 3 * G, node[1])), "r")


OPA4 = S("Amplifier_Operational:LM2902", "TLV9064IPWR", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", "TLV9064IPWR",
         "Texas Instruments", alt="ST TSV914IPT", notes="symbol LM2902 (standard quad pinout)")


def analog_inputs(D):
    b = Block(D, "analog_inputs", "Analog inputs AI1-AI4 - 0-10 V / 4-20 mA, buffered to the MCU ADC (2.5 V full scale)")
    t = b.add(TERM(6, "AI1-AI4 GND", "1727052"), "J1", 20.32, 35.56)
    for i in range(1, 5):
        b.pin_lab(t, str(i), "AI%d_IN" % i, 2)
    for p in ("5", "6"):
        b.rail("GND", b.stub(t, p, 2), "l")
    for k in range(1, 5):
        ai_row(b, k, 50.8, 20.32 + (k - 1) * 33.02, "AI%d_MODE" % k, "AI%d_LED" % k, "AI%d_B" % k)
        buffer_stage(b, "U1", k, 162.56, 20.32 + (k - 1) * 33.02, "AI%d_B" % k, "IF_AI%d" % k,
                     "R%d" % (60 + k), "C%d" % (60 + k), OPA4)
    for i in range(4):
        pull_down(b, "AI%d_MODE" % (i + 1), "R%d" % (65 + i), 50.8 + i * 6 * G, 160.0,
                  note="0-10 V mode while the MCU is in reset")
    p = b.add(OPA4, "U1", 25.4, 120.0, unit=5)
    b.pin_rail(p, "V+", "+3V3")
    b.gnd(b.P(p, "V-"))
    b.decap(C("100n"), "C5", 35.56, 120.0)
    b.explain('HOW IT WORKS (one channel)', 'AIx_MODE (from the MCU, pulled low in reset) selects the input type: Q on = 4-20 mA through the 100 R shunt (2.0 V at 20 mA); Q off = 0-10 V.', '31.6 k / 10 k scales 10 V to 2.40 V (4-20 mA gives 0.10-0.48 V, resolved with ADC oversampling).', 'F1 PTC, D1 TVS and the BAT54S clamp survive mis-wiring to 24 V (IO-5). The op-amp buffers the divider; 100 R / 10 nF feed the MCU ADC.', 'The ADC reference (2.5 V) sits on the MCU card.')
    b.explain('', 'CONNECTS TO THE MCU', *mcu_note(['IF_AI1', 'IF_AI2', 'IF_AI3', 'IF_AI4'], CONN_PIN))
    return b.finish()


# ====================================================================== high-side outputs
def hs_outputs(D):
    b = Block(D, "hs_outputs", "High-side outputs HS1-HS4 - TPS4H160B, current sense, fault, field 24 V")
    ux, uy = 71.12, 50.8
    u = b.add(S("UC:TPS4H160B", "TPS4H160BQPWPRQ1",
                "Package_SO:HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP2.85x5.4mm_ThermalVias",
                "TPS4H160BQPWPRQ1", "Texas Instruments",
                alt="TI TPS274160BRLHR (same functions, WQFN, not pin-compatible)",
                notes="quad 40 V AEC-Q100; PWM: keep to a few hundred Hz; TI thermal pad 2.94 x 5.62 mm - footprint EP to check"),
              "U1", ux, uy)
    u.field_at = {"Value": (0, 0, None)}       # part number inside the body: the pins below carry R8, R9 and grounds
    # MCU side: fan the 2.54 mm pins out to 5.08 mm rows
    rows = [("3", "IF_HS_IN1", "R1", "10k", "TI: 10 k series in every MCU line"), ("4", "IF_HS_IN2", "R2", "10k", ""),
            ("5", "IF_HS_IN3", "R3", "10k", ""), ("6", "IF_HS_IN4", "R4", "10k", ""),
            ("7", "HS_SEL1", "R5", "10k", "SEH:SEL 00=CH1 01=CH2 10=CH3 11=CH4"), ("8", "HS_SEL2", "R6", "10k", ""),
            ("14", "+3V3", "R7", "10k", "DIAG_EN: diagnostics always on")]
    starts = b.fanout([b.P(u, r[0]) for r in rows], "l", pitch=3 * G, anchor="bottom")    # FAULT and CS below stay free
    xc = min(s[0] for s in starts) - G
    for (pin, net, ref, val, nt), st in zip(rows, starts):
        st = b.w(st, (xc, st[1]))
        _, e = b.series(R(val, notes=nt), ref, st, gap=G, d="l", a="2", b="1")
        e = b.w(e, (e[0] - G, e[1]))
        if net == "+3V3":
            b.rail("+3V3", e, "l")
        else:
            b.lab(net, e, "l")
    b.pin_lab(u, "9", "HS_FLT_N", 2)
    pull_up(b, "HS_FLT_N", "R12", ux - 12 * G, uy + 14 * G, note="FAULT is open drain")
    cs = b.P(u, "10")
    n1 = b.w(cs, (cs[0] - 2 * G, cs[1]))
    b.shunt(R("536", notes="1 %: 1.35 A -> 2.41 V (K_CS 300)"), "R10", n1)
    b.shunt(C("1n"), "C1", (n1[0] - 2 * G, n1[1]))
    b.w(n1, (n1[0] - 2 * G, n1[1]))
    _, e = b.series(R("4.7k", notes="limits current when CS rises to 4.5-6.5 V on a fault"), "R11",
                    (n1[0] - 2 * G, n1[1]), gap=2 * G, d="l", a="2", b="1")
    xa = e[0] - 2 * G
    b.w(e, (xa, e[1]))
    cl = b.add_at(BAT54S, "D1", "COM", (xa, e[1] + 7 * G), rot=90)
    b.w((xa, e[1]), b.P(cl, "COM"))
    b.rail("+3V3", b.P(cl, "K"), "u")
    b.gnd(b.P(cl, "A"))
    b.lab("IF_HS_IS", b.w((xa, e[1]), (xa - 3 * G, e[1])), "l")
    # straps and ground (bottom pins)
    r8 = b.shunt(R("10k", notes="auto-retry after thermal shutdown"), "R8", b.P(u, "13"))
    r8.field_at = {"Reference": (-2.54, -1.27, "right"), "Value": (-2.54, 1.27, "right")}      # text left of R8
    b.shunt(R("1k", notes="I_LIM = 2000 V / R_CL = 2.0 A per channel"), "R9", b.P(u, "11"), drop=2 * G)
    gp = [b.P(u, p) for p in ("1", "12", "29")]          # GND, GND, EP joined to one ground symbol
    yb = gp[0][1] + G
    for p in gp:
        b.w(p, (p[0], yb))
    b.w((gp[0][0], yb), (gp[-1][0], yb))
    b.gnd((gp[-1][0], yb))
    for p in ("2", "19", "24"):
        b.nc(u, p)
    # field supply
    vs = [b.P(u, p) for p in ("20", "21", "22", "23")]
    top = vs[0][1] - G
    for p in vs:
        b.w(p, (p[0], top))
    b.w((vs[0][0], top), (vs[-1][0], top))
    b.rail("24V_FIELD", (vs[0][0], top), "u")
    b.decap(C("10n", notes="50 V"), "C2", ux + 40 * G, uy - 12 * G, rail="24V_FIELD")
    b.decap(C("100n", notes="50 V"), "C3", ux + 46 * G, uy - 12 * G, rail="24V_FIELD")
    # outputs: pair the pins, fan out into lanes
    pairs = [("28", "27"), ("26", "25"), ("18", "17"), ("16", "15")]
    lane_y = [None, uy + 4 * G, uy + 10 * G, uy + 16 * G]
    xj = b.P(u, "28")[0] + G
    x_fan = [None, xj + 5 * G, xj + 3 * G, xj + G]
    for k, (pa, pb) in enumerate(pairs):
        p1, p2 = b.P(u, pa), b.P(u, pb)
        b.w(p1, (xj, p1[1]), (xj, p2[1]), p2)
        if k == 0:
            start = (xj, p1[1])
            ly = p1[1]
        else:
            ly = lane_y[k]
            b.w((xj, p1[1]), (x_fan[k], p1[1]), (x_fan[k], ly))
            start = (x_fan[k], ly)
        x0 = xj + 8 * G
        end = (x0 + 20 * G, ly)
        b.w(start, end)
        b.shunt(TVS33CA, "D%d" % (10 + k + 1), (x0, ly), top="A2", bot="A1", rot=90)
        b.shunt(C("22n", notes="50 V"), "C%d" % (10 + k + 1), (x0 + 6 * G, ly))
        ln = (x0 + 10 * G, ly)
        br = b.w(ln, (ln[0], ly + 2 * G))
        _, e = b.series(R("10k"), "R%d" % (20 + k + 1), br, gap=G)
        led = b.add_at(LED("green"), "D%d" % (20 + k + 1), "A", (e[0] + G, br[1]), rot=180)
        b.w(e, b.P(led, "A"))
        b.gnd(b.w(b.P(led, "K"), (b.P(led, "K")[0] + G, br[1])))
        b.lab("HS_OUT%d" % (k + 1), end, "r")
    t = b.add(TERM(6, "HS1-HS4 0V", "1727052"), "J1", ux + 62 * G, uy)
    for i in range(1, 5):
        b.pin_lab(t, str(i), "HS_OUT%d" % i, 2)
    for p in ("5", "6"):
        b.rail("GND", b.stub(t, p, 2), "l")
    b.explain('HOW IT WORKS', 'U1 switches the field 24 V to four loads (1.35 A each; current limit 2.0 A set by R9). IN1-IN4 come straight from MCU timer pins through 10 k; in reset they float and the internal pull-downs keep the outputs off.', 'Current sense: SEL/SEH (from the MCU) pick a channel; CS sources I_out / 300 into R10 (2.41 V at 1.35 A). R11 + D1 keep the 6.5 V fault level off the ADC.', 'FAULT (open drain, pulled up by R12) goes to the MCU. Each output: TVS for inductive kick and surge, 22 nF, LED driven from the output.')
    b.explain('', 'CONNECTS TO THE MCU', *mcu_note(['IF_HS_IN1', 'IF_HS_IN2', 'IF_HS_IN3', 'IF_HS_IN4', 'IF_HS_IS'], CONN_PIN))
    return b.finish()


# ====================================================================== isolated RS-485
def rs485_iso(D):
    b = Block(D, "rs485_iso", "Isolated RS-485 field port - CA-IS2092W, surge, switchable termination and bias")
    ux, uy = 55.88, 33.02
    u = b.add(S("UC:CA-IS2092W", "CA-IS2092W", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm", "CA-IS2092W", "Chipanalog",
                notes="VCC 5 V, VISO 5 V; logic referenced to VCC: DI/DE take 3.3 V, ~RE tied low, RO divided down"),
              "U1", ux, uy)
    b.pin_lab(u, "6", "IF_RS485_TX", 2)
    b.pin_lab(u, "5", "IF_RS485_DE", 2)
    b.gnd(b.stub(u, "4", 1))
    ro = b.P(u, "3")
    _, e = b.series(R("10k", notes="RO swings to 5 V: divider to 3.3 V"), "R1", ro, gap=3 * G, d="l", a="2", b="1")
    nd = b.w(e, (e[0] - G, e[1]))
    b.shunt(R("20k"), "R2", nd)
    b.lab("IF_RS485_RX", b.w(nd, (nd[0] - 3 * G, nd[1])), "l")
    b.pin_rail(u, "1", "+5V")
    b.pin_rail(u, "16", "VISO_485")
    b.rail("VISO_485", b.stub(u, "10", 2), "r")
    for p in ("2", "8"):
        b.gnd(b.P(u, p))
    for p in ("9", "15"):
        b.gnd(b.P(u, p), "d", "GND_485")
    for p in ("7", "11", "14"):
        b.nc(u, p)
    b.flag(b.w(b.P(u, "15"), (b.P(u, "15")[0] + 2 * G, b.P(u, "15")[1])), "u")
    # A and B lanes
    pa, pb = b.P(u, "12"), b.P(u, "13")
    ya, yb = pa[1], pa[1] + 10 * G
    xb = pb[0] + G
    b.w(pb, (xb, pb[1]), (xb, yb))
    # PTCs at the terminal; TVS, termination and bias behind them, so a 24 V miswire trips the PTCs before anything burns
    xs = pa[0] + 11 * G
    sm = b.add_at(S("Diode:SM712_SOT23", "SM712", SOT23, "SM712.TCT", "Semtech"), "D1", "A1", (xs, ya + 4 * G))
    b.w((xs, ya), b.P(sm, "A1"))
    a2 = b.P(sm, "A2")
    b.w(a2, (a2[0], yb))
    b.gnd(b.P(sm, "common"), "d", "GND_485")
    xf = a2[0] + 3 * G
    b.w(pa, (xf, ya))
    b.w((xb, yb), (xf, yb))
    b.lab("485_A", (xs - 2 * G, ya), "u")
    b.lab("485_B", (xs - 2 * G, yb), "u")
    _, at = b.series(PTC100, "F1", (xf, ya), gap=G)
    _, bt = b.series(PTC100, "F2", (xf, yb), gap=G)
    xe = xs + 24 * G
    b.w(at, (xe, ya))
    b.w(bt, (xe, yb))
    b.lab("RS485_A", (xe - 2 * G, ya), "u")
    b.lab("RS485_B", (xe - 2 * G, yb), "u")
    t = b.add_at(TERM(3, "A B GND", "1727023"), "J1", "1", (xe + 3 * G, ya + 3 * G))
    pt1, pt2, pt3 = b.P(t, "1"), b.P(t, "2"), b.P(t, "3")
    b.w((xe, ya), (xe, pt1[1]), pt1)
    b.w((xe, yb), (xe + G, yb), (xe + G, pt2[1]), pt2)
    b.gnd(b.stub(t, "3", 1), "d", "GND_485")
    # termination and bias (DIP switch)
    sw = b.add(S("Switch:SW_DIP_x03", "TERM BIAS", "Button_Switch_SMD:SW_DIP_SPSTx03_Slide_6.7x9.18mm_W8.61mm_P2.54mm_LowProfile",
                 "219-3MSTR", "CTS", notes="1 = 120 R termination, 2 = bias A up, 3 = bias B down"), "SW1", ux + 2 * G, uy + 35.56)
    for pin, net in (("1", "485_TERM"), ("2", "485_BIAS_A"), ("3", "485_BIAS_B")):
        b.pin_lab(sw, pin, net, 1)
    b.lab("485_B", b.stub(sw, "6", 1), "r")
    b.lab("485_A", b.stub(sw, "5", 1), "r")
    b.gnd(b.stub(sw, "4", 3), "d", "GND_485")
    # termination 2 x 56 R + PTC (24 V across A and B is 0.2 A: the PTC trips in about 1 s), bias 2 x 680 R
    xr, yr = ux + 20 * G, uy + 35.56 - G
    b.lab("485_A", (xr, yr), "l")
    _, e = b.series(PTC50, "F3", (xr, yr), gap=G)
    _, e = b.series(RSURGE_56, "R3", e, gap=G)
    _, e = b.series(RSURGE_56, "R6", e, gap=G)
    b.lab("485_TERM", b.w(e, (e[0] + G, e[1])), "r")
    for ref, net, out, dy in (("R4", None, "485_BIAS_A", 4 * G), ("R5", "485_B", "485_BIAS_B", 8 * G)):
        p = (xr, yr + dy)
        if net:
            b.lab(net, p, "l")
        else:
            b.rail("VISO_485", p, "u")
        _, e = b.series(R("680", notes="fail-safe bias"), ref, p, gap=G)
        b.lab(out, b.w(e, (e[0] + G, e[1])), "r")
    b.decap(C("100n"), "C1", ux - 12 * G, uy - 10 * G, rail="+5V")
    b.decap(C("10u", "0805"), "C2", ux - 9 * G, uy - 10 * G, rail="+5V")
    b.decap(C("100n"), "C3", ux + 12 * G, uy - 10 * G, rail="VISO_485", gnd="GND_485")
    b.decap(C("10u", "0805"), "C4", ux + 15 * G, uy - 10 * G, rail="VISO_485", gnd="GND_485")
    b.explain('HOW IT WORKS', 'U1 isolates the field RS-485 (3.75 kVrms) and makes its own bus-side supply (VISO 5 V). DI/DE come from UART5 (hardware DE).', '~RE is tied low, so the receiver always listens; RO swings to 5 V and R1/R2 divide it to 3.3 V for the MCU.', 'Bus side: F1/F2 PTCs at the terminal, the SM712 TVS, termination and bias behind them, so a 24 V miswire trips the PTCs before',
              'anything burns. SW1 switches the 120 R termination (1: F3, R3, R6) and the fail-safe bias (2, 3: R4, R5) (FB-4).')
    b.explain('', 'CONNECTS TO THE MCU', *mcu_note(['IF_RS485_TX', 'IF_RS485_RX', 'IF_RS485_DE'], CONN_PIN))
    return b.finish()


# ====================================================================== isolated CAN
def can_iso(D):
    b = Block(D, "can_iso", "Isolated CAN FD port - CA-IS2062A, ESD, switchable split termination")
    ux, uy = 55.88, 30.48
    u = b.add(S("UC:CA-IS2062A", "CA-IS2062A", "UC:Chipanalog_LGA-16_4.65x5.2mm_P0.65mm", "CA-IS2062A", "Chipanalog",
                notes="LGA-16 0.65 mm - check the CM's capability; VDDP 5 V, VDDL 3.3 V"), "U1", ux, uy)
    b.pin_lab(u, "4", "IF_CAN_TX", 2)
    b.pin_lab(u, "1", "IF_CAN_RX", 2)
    b.pin_rail(u, "6", "+5V")
    b.pin_rail(u, "7", "+3V3")
    vo, vi = b.P(u, "11"), b.P(u, "10")
    top = vo[1] - G
    b.w(vo, (vo[0], top), (vi[0], top), vi)
    b.rail("VISO_CAN", (vo[0], top), "u")
    for p in ("5", "8"):
        b.gnd(b.P(u, p))
    for p in ("12", "9"):
        b.gnd(b.P(u, p), "d", "GND_CAN")
    for p in ("2", "3", "13", "16"):
        b.nc(u, p)
    b.flag(b.w(b.P(u, "9"), (b.P(u, "9")[0] + 2 * G, b.P(u, "9")[1])), "u")
    ph, pl = b.P(u, "15"), b.P(u, "14")
    yh, yl = ph[1], ph[1] + 17 * G
    xl = pl[0] + G
    b.w(pl, (xl, pl[1]), (xl, yl))
    xs = xl + 7 * G
    es = b.add_at(S("Device:D_TVS_Dual_AAC", "ESD2CANFD24DBZR", SOT23, "ESD2CANFD24DBZR", "Texas Instruments"), "D1",
                  "A1", (xs, yh + 4 * G))
    b.w((xs, yh), b.P(es, "A1"))
    a2 = b.P(es, "A2")
    b.w(a2, (a2[0], yl))
    b.gnd(b.P(es, "common"), "d", "GND_CAN")
    # split termination: CANH - R1 - SW1(1-4) - SPLIT - SW1(2-3) - R2 - CANL; SPLIT - 4.7 nF - GND_CAN
    xr = a2[0] + 6 * G
    r1 = b.add_at(RSURGE_56, "R1", "1", (xr, yh))
    sw = b.add_at(S("Switch:SW_DIP_x02", "TERM", "Button_Switch_SMD:SW_DIP_SPSTx02_Slide_6.7x6.64mm_W8.61mm_P2.54mm_LowProfile",
                    "219-2MSTR", "CTS", notes="both on = 120 R split termination"), "SW1", "4",
                  (xr, b.P(r1, "2")[1] + G), rot=90)
    b.w(b.P(r1, "2"), b.P(sw, "4"))
    p1, p2, p3 = b.P(sw, "1"), b.P(sw, "2"), b.P(sw, "3")
    sp = b.w(p1, (p1[0], p1[1] + G), (p2[0], p1[1] + G))
    b.w(p2, sp)
    b.shunt(C("4.7n"), "C7", sp, to="GND_CAN")
    xr2 = p3[0] + 3 * G
    r2 = b.add_at(RSURGE_56, "R2", "1", (xr2, yl), rot=180)
    f1 = b.add_at(PTC50, "F1", "1", b.P(r2, "2"), rot=180)        # 24 V across the lines is 0.2 A: trips in about 1 s
    for c in (r2, f1):                                            # turned 180 degrees: justification flips
        c.field_at = {"Reference": (2.54, -1.27, "right"), "Value": (2.54, 1.27, "right")}
    b.w(b.P(f1, "2"), (xr2, p3[1] - G), (p3[0], p3[1] - G), p3)
    xe = xr2 + 6 * G
    b.w(ph, (xe, yh))
    b.w((xl, yl), (xe, yl))
    t = b.add_at(TERM(3, "CANH CANL GND", "1727023"), "J1", "1", (xe + 3 * G, yh + 3 * G))
    pt1, pt2 = b.P(t, "1"), b.P(t, "2")
    b.w((xe, yh), (xe, pt1[1]), pt1)
    b.w((xe, yl), (xe + G, yl), (xe + G, pt2[1]), pt2)
    b.gnd(b.stub(t, "3", 1), "d", "GND_CAN")
    b.decap(C("100n"), "C1", ux - 14 * G, uy - 9 * G, rail="+5V")
    b.decap(C("10u", "0805"), "C2", ux - 11 * G, uy - 9 * G, rail="+5V")
    b.decap(C("1u"), "C3", ux - 8 * G, uy - 9 * G, rail="+3V3")
    b.decap(C("100n"), "C4", ux + 11 * G, uy - 9 * G, rail="VISO_CAN", gnd="GND_CAN")
    b.decap(C("10u", "0805"), "C5", ux + 14 * G, uy - 9 * G, rail="VISO_CAN", gnd="GND_CAN")
    b.decap(C("1u", notes="VISOIN"), "C6", ux + 17 * G, uy - 9 * G, rail="VISO_CAN", gnd="GND_CAN")
    b.explain('HOW IT WORKS', 'U1 isolates CAN FD (2.5 kVrms) with its own DC-DC (VISO 5 V). TXD/RXD run at 3.3 V (VDDL) from FDCAN1.', 'D1 protects CANH/CANL against ESD. SW1 switches the split termination: 2 x 56 R with 4.7 nF to the bus ground (FB-4).',
              'With the termination on, a 24 V miswire trips F1 in about 1 s and saves R1 / R2 (calculated; place F1 next to them).')
    b.explain('', 'CONNECTS TO THE MCU', *mcu_note(['IF_CAN_TX', 'IF_CAN_RX'], CONN_PIN))
    return b.finish()


# ====================================================================== stack bus
def stack_bus(D):
    b = Block(D, "stack_bus", "Stack bus - 2 x Micro-Fit 3.0, non-isolated RS-485 (02_Specifications 1)")
    u = b.add(S("Interface_UART:THVD1420D", "THVD1420DR", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "THVD1420DR",
                "Texas Instruments", alt="ST ST3485EBDR"), "U1", 45.72, 30.48)
    b.pin_lab(u, "RO", "IF_SB_RX", 2)
    b.rail("GND", b.stub(u, "~{RE}", 4), "l")
    b.pin_lab(u, "DE", "IF_SB_DE", 2)
    b.pin_lab(u, "DI", "IF_SB_TX", 2)
    b.pin_lab(u, "A", "SB_A", 2)
    b.pin_lab(u, "B", "SB_B", 2)
    b.pin_rail(u, "VCC", "+3V3")
    b.gnd(b.P(u, "GND"))
    b.decap(C("100n"), "C1", 66.04, 15.24)
    r1 = b.add(R("10k", notes="driver off in reset"), "R1", 20.32, 55.88)
    b.lab("IF_SB_DE", b.w(b.P(r1, "1"), (b.P(r1, "1")[0], b.P(r1, "1")[1] - G)), "u")
    b.gnd(b.P(r1, "2"))
    r2 = b.add(R("120", "1206", dnp=True, notes="termination option only if the S-1 test needs it"), "R2", 76.2, 40.64, rot=90)
    b.lab("SB_A", b.P(r2, "1"), "l")
    b.lab("SB_B", b.P(r2, "2"), "r")
    hdr = S("Connector_Generic:Conn_01x04", "STACK BUS", "Connector_Molex:Molex_Micro-Fit_3.0_43650-0400_1x04_P3.00mm_Horizontal",
            "43650-0400", "Molex", alt="Wurth 66200411022", notes="pin 1 BUS_V, 2 GND, 3 A, 4 B; single vs dual row open (D-34)")
    for i, ref in enumerate(("J1", "J2")):
        j = b.add(hdr, ref, 116.84 + i * 30.48, 30.48)
        b.rail("BUS_V", b.stub(j, "1", 2), "u")
        b.rail("GND", b.stub(j, "2", 2), "l")
        b.pin_lab(j, "3", "SB_A", 2)
        b.pin_lab(j, "4", "SB_B", 2)
    b.explain('HOW IT WORKS', 'Non-isolated RS-485 between modules at 115,200 baud: DI/RO/DE from USART3 (hardware DE); ~RE low = always listening.', 'J1 and J2 pass BUS_V, GND, A, B straight through, so modules stack in any order. R1 keeps the driver off in reset;', 'R2 (unfitted) is a termination option, only if the 5-module signal test needs it (02_Specifications S-1).',
              'Only modules connect here, the 4G modem card included; never field devices (owner, 2026-12-28). Token passing, encrypted',
              '(02_Specifications 1.4, 1.5).')
    b.explain('', 'CONNECTS TO THE MCU', *mcu_note(['IF_SB_TX', 'IF_SB_RX', 'IF_SB_DE'], CONN_PIN))
    return b.finish()


# ====================================================================== 4G link
def modem_link(D):
    b = Block(D, "modem_link", "4G UART link - NOT FITTED, fallback only (02_Specifications 2)")
    sigs = [("IF_4G_TXD", "L_TXD"), ("IF_4G_RXD", "L_RXD"), ("IF_4G_RTS", "L_RTS"), ("IF_4G_CTS", "L_CTS"),
            ("4G_PWRKEY", "L_PWRKEY"), ("4G_RESET", "L_RESET")]
    for i, (a, l) in enumerate(sigs):
        y = 15.24 + i * 2 * G
        b.lab(a, (20.32, y), "l")
        _, e = b.series(R("100", notes="series resistor, ESD current limit", dnp=True), "R%d" % (i + 1), (20.32, y), gap=G)
        b.lab(l, b.w(e, (e[0] + 2 * G, y)), "r")
    j = b.add(S("Connector_Generic:Conn_02x04_Odd_Even", "4G LINK",
                "Connector_Molex:Molex_Micro-Fit_3.0_43045-0800_2x04_P3.00mm_Horizontal", "43045-0800", "Molex",
                notes="pin map per 02_Specifications 2.3; check the numbering", dnp=True), "J1", 96.52, 22.86)
    for p, n in (("2", "L_TXD"), ("3", "L_RXD"), ("4", "L_RTS"), ("5", "L_CTS"), ("6", "L_PWRKEY"), ("7", "L_RESET")):
        b.pin_lab(j, p, n, 2)
    b.rail("GND", b.stub(j, "1", 2), "l")
    b.rail("GND", b.stub(j, "8", 2), "r")
    pull_down(b, "4G_PWRKEY", "R7", 2.54, 63.5, note="modem key not pressed while the MCU is in reset", dnp=True)
    pull_down(b, "4G_RESET", "R8", 12.7, 63.5, note="modem not reset while the MCU is in reset", dnp=True)
    esd = S("Power_Protection:TPD4E05U06DQA", "TPD4E05U06DQAR", "Package_SON:USON-10_2.5x1.0mm_P0.5mm", "TPD4E05U06DQAR",
            "Texas Instruments", alt="Semtech RClamp0524PATCT", dnp=True)
    for k, (ref, nets) in enumerate((("U1", ("L_TXD", "L_RXD", "L_RTS", "L_CTS")), ("U2", ("L_PWRKEY", "L_RESET", None, None)))):
        e = b.add(esd, ref, 45.72 + k * 50.8, 60.96)
        for p, n in zip(("1", "2", "4", "5"), nets):
            if n:
                b.pin_lab(e, p, n, 2)
            else:
                b.nc(e, p)
        b.gnd(b.P(e, "3"))
        b.gnd(b.P(e, "8"))
        for p in ("6", "7", "9", "10"):
            b.nc(e, p)
    b.explain('HOW IT WORKS', 'Not fitted (owner, 2026-12-28): the 4G modem card joins the stack bus like every other module. The footprints stay as a fallback',
              'until the modem test passes (02_Specifications S-9); then this block is removed.',
              'If fitted: UART with RTS/CTS (921.6 kbit/s), PWRKEY and RESET, 100 R series resistors and TVS arrays on every line (EMC-2).')
    b.explain('', 'CONNECTS TO THE MCU', *mcu_note(['IF_4G_TXD', 'IF_4G_RXD', 'IF_4G_RTS', 'IF_4G_CTS'], CONN_PIN))
    return b.finish()


# ====================================================================== battery socket and I2C port
def battery_i2c(D):
    b = Block(D, "battery_i2c", "Battery-board socket (02_Specifications 3) and I2C port for the motor-control card")
    j = b.add(S("Connector_Generic:Conn_02x04_Odd_Even", "BATTERY", "Connector_PinSocket_2.54mm:PinSocket_2x04_P2.54mm_Vertical",
                "SSW-104-01-G-D", "Samtec", alt="CJT A2541HWV-2x4P", notes="pin map per 02_Specifications 3.2"),
              "J1", 30.48, 25.4)
    b.rail("+5V", b.stub(j, "1", 2), "u")
    b.rail("+5V", b.stub(j, "2", 2), "u")
    b.rail("GND", b.stub(j, "3", 2), "l")
    b.rail("GND", b.stub(j, "4", 2), "r")
    b.pin_lab(j, "5", "IF_I2C_SDA", 2)
    b.pin_lab(j, "6", "IF_I2C_SCL", 2)
    b.pin_lab(j, "7", "IF_I2C_INT_N", 2)
    b.pin_lab(j, "8", "BAT_DET_N", 2)
    p = b.add(S("Connector_Generic:Conn_01x05", "I2C PORT", "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
                notes="kept open for the motor-control card (D-41b); unfitted", dnp=True), "J2", 101.6, 25.4)
    b.rail("+3V3", b.stub(p, "1", 2), "u")
    b.rail("GND", b.stub(p, "2", 2), "l")
    for pin, net, ref in (("3", "IF_I2C_SDA", "R1"), ("4", "IF_I2C_SCL", "R2")):
        _, e = b.series(R("100", dnp=True), ref, b.P(p, pin), gap=G, d="l", a="2", b="1")
        b.lab(net, b.w(e, (e[0] - G, e[1])), "l")
    b.pin_lab(p, "5", "IF_I2C_INT_N", 2)
    for i, (net, ref, val, note) in enumerate((("IF_I2C_SCL", "R3", "2.2k", "I2C pull-up (one pair for the bus)"),
                                               ("IF_I2C_SDA", "R4", "2.2k", ""), ("IF_I2C_INT_N", "R5", "10k", "wired-OR interrupt"),
                                               ("BAT_DET_N", "R6", "10k", "low = battery board fitted"))):
        pull_up(b, net, ref, 20.32 + i * 7 * G, 50.8, val=val, note=note)
    b.explain('HOW IT WORKS', 'Battery board: 5 V both ways (charging from the module, backup into it), I2C status, interrupt, and presence (BAT_DET_N low = fitted).', 'J2 (unfitted) is the I2C port kept for the motor-control card (D-41b).')
    return b.finish()


# ====================================================================== card connector
def card_connector(D, rows):
    b = Block(D, "card_connector", "MCU-card connector - card interface v1 (docs/card-interface.csv)")
    j = b.add(S("Connector_Generic:Conn_02x25_Odd_Even", "MCU CARD", "Connector_PinSocket_2.54mm:PinSocket_2x25_P2.54mm_Vertical",
                "SSW-125-01-G-D", "Samtec", notes="local gold berg strip to quote"), "J1", 45.72, 50.8)
    for r in rows:
        pin, sig = r["pin"], r["signal"]
        side = "l" if int(pin) % 2 else "r"
        if r["function"] == "SPARE":
            b.nc(j, pin)
        elif sig in ("GND", "+3V3", "+5V"):
            b.rail(sig, b.stub(j, pin, 2), side)
        else:
            b.pin_lab(j, pin, sig, 2)
    for i in range(1, 5):
        h = b.add(S("Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", in_bom=False),
                  "H%d" % i, 20.32 + i * 12.7, 101.6)
        b.gnd(b.P(h, "1"))
    for i, (ref, rl, colour, net) in enumerate((("D1", "R1", "red", "LED_ERR"), ("D2", "R2", "yellow", "LED_BUS"))):
        r = b.add(R("1k"), rl, 101.6 + i * 6 * G, 76.2)
        b.lab(net, b.w(b.P(r, "1"), (b.P(r, "1")[0], b.P(r, "1")[1] - G)), "u")
        led = b.add_at(LED(colour), ref, "A", b.P(r, "2"), rot=90)
        b.gnd(b.P(led, "K"))
    x = b.add(S("Connector_Generic:Conn_01x03", "EXTRA OUT", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
                notes="placeholder for the 2 extra outputs until their type is chosen (D-41a)", dnp=True), "J2", 101.6, 50.8)
    b.pin_lab(x, "1", "IF_XO1", 2)
    b.pin_lab(x, "2", "IF_XO2", 2)
    b.rail("GND", b.stub(x, "3", 2), "l")
    b.explain('HOW IT WORKS', '50-pin socket for the MCU card; every pin follows docs/card-interface.csv (power on both ends, ground around the analog pins).', 'J2 (unfitted) holds the two extra outputs of the model without Ethernet until their type is chosen (D-41a). D1/D2: ERR and BUS status LEDs.', '', 'OPEN (owner): the I2C expanders are removed, so these 22 lines need card-connector pins and MCU pins - connector size to choose:', 'RLY1-RLY6, AI1-AI4_MODE, AI1-AI4_LED, HS_SEL1, HS_SEL2, HS_FLT_N, 4G_PWRKEY, 4G_RESET, LED_ERR, LED_BUS, BAT_DET_N.')
    return b.finish()


CONN_PIN = {}


def blocks(D, repo):
    rows = list(csv.DictReader(open(os.path.join(repo, "docs", "card-interface.csv"))))
    CONN_PIN.update({r["signal"]: r["pin"] for r in rows})
    D.globals |= set()
    return [card_connector(D, rows), power_input(D), power_rails(D), output_enable(D), relays(D),
            digital_inputs(D), analog_inputs(D), hs_outputs(D), rs485_iso(D), can_iso(D), stack_bus(D), modem_link(D),
            battery_i2c(D)]
