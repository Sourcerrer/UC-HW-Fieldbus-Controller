"""MCU cards (STM32H5 with Ethernet, STM32C5A3 without), drawn as wired circuit blocks."""
import csv
import os

from draw import Block, G
from pack import make_page
from parts import S, R, C, LED, FB220, BAT54S, TERM, SOT23
from board_base import ai_row, di_row, buffer_stage, mcu_note

H5_PINS = {
    "24": "ETH_REF_CLK", "25": "ETH_MDIO", "16": "ETH_MDC", "32": "ETH_CRS_DV", "33": "ETH_RXD0", "34": "ETH_RXD1",
    "30": "ETH_TX_EN", "51": "ETH_TXD0", "54": "ETH_TXD1",
    "37": "QSPI_CLK", "47": "QSPI_NCS", "58": "QSPI_IO0", "59": "QSPI_IO1", "1": "QSPI_IO2", "60": "QSPI_IO3",
    "70": "USB_DM", "71": "USB_DP",
    "86": "IF_4G_TXD", "87": "IF_4G_RXD", "85": "IF_4G_RTS", "84": "IF_4G_CTS",
    "55": "IF_SB_TX", "56": "IF_SB_RX", "53": "IF_SB_DE", "80": "IF_RS485_TX", "83": "IF_RS485_RX", "65": "IF_RS485_DE",
    "82": "IF_CAN_TX", "81": "IF_CAN_RX", "95": "IF_I2C_SCL", "96": "IF_I2C_SDA",
    "40": "IF_HS_IN1", "42": "IF_HS_IN2", "44": "IF_HS_IN3", "45": "IF_HS_IN4", "63": "IF_XO1", "64": "IF_XO2",
    "92": "IF_DI1", "93": "IF_DI2", "2": "IF_DI3", "3": "IF_DI4", "4": "IF_DI5", "5": "IF_DI6",
    "23": "IF_AI1", "26": "IF_AI2", "29": "IF_AI3", "31": "IF_AI4", "35": "IF_HS_IS", "36": "IF_VIN_MON",
    "15": "IF_SPARE1", "57": "IF_SPARE2", "61": "IF_SPARE3", "17": "CARD_ID_TYPE", "18": "CARD_ID_REV",
    "41": "IF_OUT_EN", "43": "IF_SPARE4", "88": "IF_SPARE5", "46": "IF_I2C_INT_N", "62": "LED_RUN", "97": "PHY_NRST",
    "72": "SWDIO", "76": "SWCLK", "8": "OSC32_IN", "9": "OSC32_OUT", "12": "OSC_IN", "13": "OSC_OUT",
    "14": "NRST", "94": "BOOT0", "6": "VBAT", "21": "VREF_2V5", "20": "GND", "19": "GND", "22": "VDDA",
    "48": "VCAP1", "98": "VCAP2", "73": "+3V3",
    "11": "+3V3", "28": "+3V3", "50": "+3V3", "75": "+3V3", "100": "+3V3",
    "10": "GND", "27": "GND", "49": "GND", "74": "GND", "99": "GND",
}
C5_PINS = {
    "1": "QSPI_IO2", "2": "IF_DI3", "3": "IF_DI4", "4": "IF_DI5", "5": "IF_DI6", "8": "OSC32_IN", "9": "OSC32_OUT",
    "12": "OSC_IN", "13": "OSC_OUT", "15": "IF_HS_IS", "16": "AI5_MODE", "17": "AI6_MODE", "18": "AI5_LED",
    "23": "DI7", "24": "DI8", "25": "DI9", "26": "DI10", "29": "IF_AI1", "30": "IF_AI2", "31": "IF_AI3", "32": "IF_AI4",
    "33": "IF_VIN_MON", "34": "IF_SPARE1", "37": "QSPI_CLK", "38": "AI5_ADC", "39": "AI6_ADC", "40": "IF_HS_IN1",
    "41": "IF_OUT_EN", "42": "IF_HS_IN2", "43": "CARD_ID_TYPE", "44": "IF_HS_IN3", "45": "IF_HS_IN4", "46": "CARD_ID_REV",
    "47": "QSPI_NCS", "53": "IF_SB_DE", "55": "IF_SB_TX", "56": "IF_SB_RX", "57": "IF_SPARE2", "58": "QSPI_IO0",
    "59": "QSPI_IO1", "60": "QSPI_IO3", "61": "IF_SPARE3", "62": "LED_RUN", "63": "IF_XO1", "64": "IF_XO2",
    "65": "IF_RS485_DE", "67": "AI6_LED", "68": "RTC_INT", "70": "USB_DM", "71": "USB_DP", "72": "SWDIO", "76": "SWCLK",
    "80": "IF_RS485_TX", "81": "IF_CAN_RX", "82": "IF_CAN_TX", "83": "IF_RS485_RX", "84": "IF_4G_CTS",
    "85": "IF_4G_RTS", "86": "IF_4G_TXD", "87": "IF_4G_RXD", "92": "IF_DI1", "93": "IF_DI2", "94": "BOOT0",
    "95": "IF_I2C_SCL", "96": "IF_I2C_SDA", "97": "IF_SPARE4", "88": "IF_SPARE5", "98": "IF_I2C_INT_N",
    "11": "+3V3", "28": "+3V3", "50": "+3V3", "75": "+3V3", "100": "+3V3",
    "10": "GND", "27": "GND", "49": "GND", "74": "GND", "99": "GND", "20": "GND", "21": "VREF_2V5", "48": "VCAP1",
    "14": "NRST",
}
RAILS = {"+3V3", "GND", "VDDA", "VREF_2V5", "VBAT"}
SIDE = {(-1, 0): "l", (1, 0): "r", (0, -1): "u", (0, 1): "d"}


def label_group(b, net, spec, ref, x, y, to="GND"):
    """Net label - vertical part - rail: for straps, pull resistors and pin caps."""
    c = b.add(spec, ref, x, y)
    top = b.P(c, "1")
    b.lab(net, b.w(top, (top[0], top[1] - G)), "u")
    if to.startswith("GND"):
        b.gnd(b.P(c, "2"), "d", to)
    else:
        b.rail(to, b.P(c, "2"), "d")
    return c


def pull_group(b, net, spec, ref, x, y, rail="+3V3"):
    """Rail - vertical resistor - net label (pull-up)."""
    c = b.add(spec, ref, x, y)
    b.rail(rail, b.P(c, "1"), "u")
    bot = b.P(c, "2")
    b.lab(net, b.w(bot, (bot[0], bot[1] + G)), "d")
    return c


# ====================================================================== MCU
def mcu_block(D, card, lib_id, value, fp, f, pins):
    b = Block(D, "mcu", "%s - MCU (LQFP100), crystals, boot and debug" % value)
    u = b.add(S(lib_id, value, fp, **f), "U1", 76.2, 101.6)
    for p in u.pins():
        net = pins.get(p["num"])
        if net is None:
            b.nc(u, p["num"])
            continue
        d = SIDE[b.out(u, p["num"])]
        if net in RAILS:
            e = b.stub(u, p["num"], 1)
            if net == "GND":
                b.gnd(e, "d" if d == "d" else d)
            else:
                b.rail(net, e, "u" if d == "u" else d)
        else:
            b.pin_lab(u, p["num"], net, 2)
    x0, y0 = 160.0, 20.32
    for i in range(5):
        b.decap(C("100n"), "C%d" % (i + 1), x0 + i * 4 * G, y0)
    b.decap(C("4.7u", "0805"), "C6", x0 + 20 * G, y0)
    if card == "h5":
        b.decap(C("100n", notes="VDDUSB"), "C7", x0 + 24 * G, y0)
        label_group(b, "VCAP1", C("2.2u", notes="ESR < 20 mOhm"), "C8", x0, y0 + 25.4)
        label_group(b, "VCAP2", C("2.2u", notes="ESR < 20 mOhm"), "C9", x0 + 6 * G, y0 + 25.4)
        # VDDA filter
        fb = b.add(FB220, "FB1", x0 + 14 * G, y0 + 25.4, rot=90)
        b.rail("+3V3", b.w(b.P(fb, "1"), (b.P(fb, "1")[0] - G, b.P(fb, "1")[1])), "u")
        n = b.w(b.P(fb, "2"), (b.P(fb, "2")[0] + 8 * G, b.P(fb, "2")[1]))
        b.shunt(C("1u"), "C10", (b.P(fb, "2")[0] + 2 * G, n[1]))
        b.shunt(C("100n"), "C11", (b.P(fb, "2")[0] + 5 * G, n[1]))
        b.rail("VDDA", n, "u")
        b.flag((b.P(fb, "2")[0] + 7 * G, n[1]), "u")
    else:
        label_group(b, "VCAP1", C("2.2u", notes="ESR < 20 mOhm (DS15137)"), "C8", x0, y0 + 25.4)
    b.decap(C("100n", notes="at VREF+"), "C12", x0 + 24 * G, y0 + 25.4, rail="VREF_2V5")
    label_group(b, "NRST", C("100n"), "C13", x0, y0 + 50.8)
    label_group(b, "BOOT0", R("10k", notes="normal boot; jumper J1 to 3V3 = bootloader (USB DFU)"), "R1", x0 + 6 * G, y0 + 50.8)
    jb = b.add(S("Connector_Generic:Conn_01x02", "BOOT0", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
                 notes="factory / service: short to enter the bootloader", dnp=True), "J1", x0 + 14 * G, y0 + 50.8)
    b.pin_lab(jb, "1", "BOOT0", 2)
    b.rail("+3V3", b.stub(jb, "2", 2), "l")
    # crystals
    for k, (ref, cin, cout, a, z, val, mpn, mfr, fp_, cl) in enumerate((
            ("Y1", "C14", "C15", "OSC_IN", "OSC_OUT", "25MHz", "XRCGB25M000F0Z00R0", "Murata",
             "Crystal:Crystal_SMD_2016-4Pin_2.0x1.6mm", "8.2p"),
            ("Y2", "C16", "C17", "OSC32_IN", "OSC32_OUT", "32.768kHz", "ABS07-32.768KHZ-7-T", "Abracon",
             "Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm", "10p"))):
        xc, yc = x0 + 4 * G + k * 18 * G, y0 + 80
        lib = "Device:Crystal_GND24" if k == 0 else "Device:Crystal"
        y = b.add(S(lib, val, fp_, mpn, mfr, notes="HSE, CL 6 pF" if k == 0 else "LSE, CL 7 pF"), ref, xc, yc)
        p1, p2 = b.P(y, "1"), b.P(y, "3" if k == 0 else "2")
        l1 = b.w(p1, (p1[0] - 3 * G, p1[1]))
        l2 = b.w(p2, (p2[0] + 3 * G, p2[1]))
        b.lab(a, l1, "l")
        b.lab(z, l2, "r")
        cspec = C(cl, mpn="CC0603CRNPO9BN8R2" if k == 0 else "CC0603JRNPO9BN100", mfr="Yageo")
        b.shunt(cspec, cin, (p1[0] - G, p1[1]))
        b.shunt(cspec, cout, (p2[0] + G, p2[1]))
        if k == 0:
            b.gnd(b.P(y, "2"))
    sw = b.add(S("Connector_Generic:Conn_01x05", "SWD", "Connector_PinHeader_1.27mm:PinHeader_1x05_P1.27mm_Vertical",
                 notes="debug pads: 3V3, SWDIO, SWCLK, NRST, GND; fitted on prototypes only", dnp=True),
               "J2", x0 + 32 * G, y0 + 104)
    b.rail("+3V3", b.stub(sw, "1", 2), "l")
    b.pin_lab(sw, "2", "SWDIO", 2)
    b.pin_lab(sw, "3", "SWCLK", 2)
    b.pin_lab(sw, "4", "NRST", 2)
    b.rail("GND", b.stub(sw, "5", 2), "l")
    return b


# ====================================================================== card connector, card ID
def card_connector(D, rows, card, id_type, id_rev, conn):
    b = Block(D, "card_connector", "Card connector to the base card - card ID - supply entry")
    j = b.add(S("Connector_Generic:Conn_02x25_Odd_Even", "TO BASE CARD", "Connector_PinHeader_2.54mm:PinHeader_2x25_P2.54mm_Vertical",
                "TSW-125-07-G-D", "Samtec", notes="card interface v1 draft (docs/card-interface.csv)"), "J1", 45.72, 50.8)
    for r in rows:
        pin, sig = r["pin"], r["signal"]
        side = "l" if int(pin) % 2 else "r"
        if sig in ("GND", "+3V3", "+5V"):
            b.rail(sig, b.stub(j, pin, 2), side)
        else:
            b.pin_lab(j, pin, sig, 2)
    b.decap(C("10u", "0805", notes="3.3 V entry"), "C1", 106.68, 25.4)
    b.decap(C("10u", "0805", notes="5 V entry"), "C2", 116.84, 25.4, rail="+5V")
    # each card is its own project (owner, 2026-12-07): its supplies enter through J1, so flag them here for ERC
    for i, net in enumerate(("+3V3", "+5V", "GND")):
        p = (132.08 + i * 7.62, 20.32)
        if net == "GND":
            b.gnd(p)
            b.flag(p, "u")
        else:
            b.rail(net, p, "u")
            b.flag(p, "d")
    for k, (tag, net, (rt, rb), refs) in enumerate((("type", "CARD_ID_TYPE", id_type, ("R1", "R2")),
                                                   ("revision", "CARD_ID_REV", id_rev, ("R3", "R4")))):
        top = R(rt, dnp=rt == "DNP", notes="card ID: " + tag) if rt != "DNP" else R("10k", dnp=True, notes="card ID: " + tag)
        bot = R(rb, dnp=rb == "DNP") if rb != "DNP" else R("10k", dnp=True)
        t, bt, tap = b.divider(top, refs[0], bot, refs[1], 106.68 + k * 10 * G, 50.8)
        b.lab(net, b.w(tap, (tap[0] + 3 * G, tap[1])), "r")
    for i in range(1, 5):
        h = b.add(S("Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", in_bom=False),
                  "H%d" % i, 20.32 + i * 12.7, 101.6)
        b.gnd(b.P(h, "1"))
    b.explain("HOW IT WORKS",
              "J1 plugs into the base card; every pin follows docs/card-interface.csv. The card takes 3.3 V and 5 V from the base card",
              "and returns its USB-C VBUS on IF_VBUS_USB. The two dividers form the card ID the MCU reads at start-up:",
              "type %s, revision %s (top / bottom resistor)." % ("/".join(id_type), "/".join(id_rev)))
    return b.finish()


# ====================================================================== Ethernet (H5 card)
def ethernet(D):
    b = Block(D, "ethernet", "10/100 Ethernet - LAN8720A PHY (RMII, 50 MHz REF_CLK out) and RJ45 with magnetics")
    px, py = 76.2, 66.04
    p = b.add(S("Interface_Ethernet:LAN8720A", "LAN8720AI-CP-TR", "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm",
                "LAN8720AI-CP-TR", "Microchip"), "U1", px, py)
    for num, net in (("16", "ETH_TX_EN"), ("17", "ETH_TXD0"), ("18", "ETH_TXD1"), ("8", "ETH_RXD0"), ("7", "ETH_RXD1"),
                     ("11", "ETH_CRS_DV"), ("12", "ETH_MDIO"), ("13", "ETH_MDC"), ("14", "ETH_REF_CLK"), ("15", "PHY_NRST"),
                     ("10", "PHYAD0"), ("5", "XI"), ("4", "XO")):
        b.pin_lab(p, num, net, 2)
    for num in ("1", "19"):
        b.pin_rail(p, num, "VDDA_PHY")
    b.pin_rail(p, "9", "+3V3")
    b.pin_rail(p, "6", "VDDCR")
    b.gnd(b.P(p, "25"))
    # straps on the right side: REGOFF and nINTSEL low (regulator on, REF_CLK out)
    b.shunt(R("10k", notes="strap: internal regulator on"), "R3", b.stub(p, "3", 5))
    b.shunt(R("10k", notes="strap: nINT/REFCLKO outputs the 50 MHz REF_CLK"), "R2", b.stub(p, "2", 2))
    b.shunt(R("12.1k", notes="1 %"), "R1", b.stub(p, "24", 8))
    # line side: PHY pairs to the RJ45, lower lines jog first
    rj = b.add(S("Connector:RJ45_Wuerth_7499010121A", "RJ45", "Connector_RJ:RJ45_Wuerth_7499010121A_Horizontal",
                 "7499010121A", "Wurth Elektronik", alt="HanRun HR911105A",
                 notes="LED pins 9-12 open until the datasheet polarity is checked"), "J1", px + 60.96, py - 5.08)
    pairs = [("21", "1", 4), ("20", "3", 3), ("23", "4", 2), ("22", "6", 1)]
    for pp, rp, rank in pairs:
        a, z = b.P(p, pp), b.P(rj, rp)
        xj = a[0] + (1 + rank) * G
        b.w(a, (xj, a[1]), (xj, z[1]), z)
    b.pin_rail(rj, "2", "VDDA_PHY", 1)
    b.pin_lab(rj, "5", "RCT", 1)
    label_group(b, "RCT", C("100n", notes="receive centre tap"), "C10", 20.32 + 7 * 7 * G, 142.24)
    for num in ("8", "SH"):
        b.gnd(b.P(rj, num), "d", "ETH_CHASSIS")
    for num in ("7", "9", "10", "11", "12"):
        b.nc(rj, num)
    # supplies
    fb = b.add(FB220, "FB1", 20.32, 15.24, rot=90)
    b.rail("+3V3", b.w(b.P(fb, "1"), (b.P(fb, "1")[0] - G, b.P(fb, "1")[1])), "u")
    n = b.w(b.P(fb, "2"), (b.P(fb, "2")[0] + 12 * G, b.P(fb, "2")[1]))
    for i, (ref, spec) in enumerate((("C1", C("1u")), ("C2", C("100n")), ("C3", C("100n")), ("C11", C("100n", notes="TX centre tap")))):
        b.shunt(spec, ref, (b.P(fb, "2")[0] + (2 + 3 * i) * G, n[1]))
    b.rail("VDDA_PHY", n, "u")
    b.flag((b.P(fb, "2")[0] + G, n[1]), "u")
    b.decap(C("100n"), "C4", 76.2, 15.24)
    for i, (ref, spec) in enumerate((("C5", C("1u")), ("C6", C("470p", mpn="CC0603KRX7R9BB471", mfr="Yageo")))):
        b.decap(spec, ref, 86.36 + i * 3 * G, 15.24, rail="VDDCR")
    b.flag((99.06, 7.62), "u")
    b.rail("VDDCR", (99.06, 7.62), "d")
    c12 = b.decap(C("1n 2kV", "1206", mpn="CC1206KKX7RDBB102", mfr="Yageo", notes="Bob-Smith to chassis"), "C12",
                  px + 50.8, py + 30.48, rail="ETH_CHASSIS")
    b.flag((px + 58.42, py + 22.86), "u")
    b.gnd((px + 58.42, py + 22.86), "d", "ETH_CHASSIS")
    # crystal, terminations, ESD, straps on the RMII lines
    y = b.add(S("Device:Crystal_GND24", "25MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "ABM8G-25.000MHZ-18-D2Y-T",
                "Abracon", notes="CL 18 pF"), "Y1", 30.48, 116.84)
    p1, p3 = b.P(y, "1"), b.P(y, "3")
    b.lab("XI", b.w(p1, (p1[0] - 3 * G, p1[1])), "l")
    b.lab("XO", b.w(p3, (p3[0] + 3 * G, p3[1])), "r")
    b.shunt(C("27p", mpn="CC0603JRNPO9BN270", mfr="Yageo"), "C7", (p1[0] - G, p1[1]))
    b.shunt(C("27p", mpn="CC0603JRNPO9BN270", mfr="Yageo"), "C8", (p3[0] + G, p3[1]))
    b.gnd(b.P(y, "2"))
    for i, net in enumerate(("TXP", "TXN", "RXP", "RXN")):
        pull_group(b, net, R("49.9", notes="line termination, 1 %"), "R%d" % (10 + i), 60.96 + i * 6 * G, 116.84,
                   rail="VDDA_PHY")
    for i, (net, ref, val, rail, note) in enumerate((("ETH_RXD0", "R4", "10k", "+3V3", "MODE0 = 1"),
                                                     ("ETH_RXD1", "R5", "10k", "+3V3", "MODE1 = 1"),
                                                     ("ETH_CRS_DV", "R6", "10k", "+3V3", "MODE2 = 1: all capable, auto-neg"),
                                                     ("ETH_MDIO", "R8", "1.5k", "+3V3", "MDIO pull-up"),
                                                     ("PHY_NRST", "R9", "10k", "+3V3", "reset released by the MCU"))):
        pull_group(b, net, R(val, notes=note), ref, 20.32 + i * 7 * G, 142.24)
    label_group(b, "PHYAD0", R("10k", notes="PHY address 0"), "R7", 20.32 + 5 * 7 * G, 142.24)
    label_group(b, "PHY_NRST", C("100n"), "C9", 20.32 + 6 * 7 * G, 142.24)
    # ESD on the line pairs (PHY side of the magnetics)
    es = b.add(S("Power_Protection:TPD4E05U06DQA", "TPD4E05U06DQAR", "Package_SON:USON-10_2.5x1.0mm_P0.5mm",
                 "TPD4E05U06DQAR", "Texas Instruments"), "U2", 152.4, 116.84)
    # the ESD pins sit on the pair nets: label them
    for num, net in (("1", "TXP"), ("2", "TXN"), ("4", "RXP"), ("5", "RXN")):
        b.pin_lab(es, num, net, 2)
    for num in ("3", "8"):
        b.gnd(b.P(es, num))
    for num in ("6", "7", "9", "10"):
        b.nc(es, num)
    # name the pair nets on the drawn lines
    for pp, net in (("21", "TXP"), ("20", "TXN"), ("23", "RXP"), ("22", "RXN")):
        a = b.P(p, pp)
        b.lab(net, (a[0] + G, a[1]), "u")
    b.explain("HOW IT WORKS",
              "U1 is a 10/100 PHY on RMII. It runs from its own 25 MHz crystal and outputs the 50 MHz reference clock to the MCU (nINTSEL strap low).",
              "Straps at reset: MODE = 111 (all speeds, auto-negotiation), PHY address 0, internal 1.2 V regulator on (VDDCR).",
              "TX/RX pairs go straight to J1, whose magnetics isolate the cable; 49.9 R terminations to VDDA_PHY, TVS array U2,",
              "and the Bob-Smith network to chassis through C12 (2 kV).", "",
              "CONNECTS TO THE MCU (H5 card): RMII REF_CLK PA1, MDIO PA2, MDC PC1, CRS_DV PA7, RXD0 PC4, RXD1 PC5, TX_EN PA5, TXD0 PB12, TXD1 PB15; reset PE0.")
    return b.finish()


# ====================================================================== NOR flash
def nor_flash(D, card):
    b = Block(D, "nor_flash", "16 MB QSPI NOR - firmware update slot and data log (BASE-6)")
    u = b.add(S("Memory_Flash:W25Q128JVS", "W25Q128JVSIQ", "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm", "W25Q128JVSIQ", "Winbond"),
              "U1", 40.64, 30.48)
    for num, net in (("1", "QSPI_NCS"), ("6", "QSPI_CLK"), ("5", "QSPI_IO0"), ("2", "QSPI_IO1"), ("3", "QSPI_IO2"),
                     ("7", "QSPI_IO3")):
        b.pin_lab(u, num, net, 2)
    b.pin_rail(u, "8", "+3V3")
    b.gnd(b.P(u, "4"))
    b.decap(C("100n"), "C1", 60.96, 25.4)
    for i, (net, ref, note) in enumerate((("QSPI_NCS", "R1", "deselected while the MCU is in reset"),
                                          ("QSPI_IO2", "R2", "WP inactive"), ("QSPI_IO3", "R3", "HOLD inactive"))):
        pull_group(b, net, R("10k", notes=note), ref, 20.32 + i * 7 * G, 66.04)
    mcu = "OCTOSPI1" if card == "h5" else "XSPI1"
    b.explain("HOW IT WORKS",
              "W25Q128 on the quad-SPI bus (%s): MCUboot update slot (about 1 MB) and the LittleFS data log (about 15 MB)." % mcu,
              "Pull-ups keep the chip deselected and WP/HOLD inactive while the MCU is in reset.", "",
              "CONNECTS TO THE MCU: CLK PB2, NCS PB10, IO0 PD11, IO1 PD12, IO2 PE2, IO3 PD13 (same pins on both cards).")
    return b.finish()


# ====================================================================== USB-C
def usb_c(D):
    b = Block(D, "usb_c", "USB-C on the MCU card - firmware update and service port, 5 V, no PD (PWR-9)")
    j = b.add(S("Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", "Connector_USB:USB_C_Receptacle_GCT_USB4085",
                "USB4085-GF-A", "GCT", notes="through-hole USB 2.0 receptacle - every pin hand-solderable"), "J1", 30.48, 45.72)
    vb = b.P(j, "A4")
    xv = vb[0] + 20 * G
    b.w(vb, (xv, vb[1]))
    b.lab("IF_VBUS_USB", (xv, vb[1]), "r")
    b.shunt(C("10u", "0805"), "C2", (vb[0] + 18 * G, vb[1]))
    b.pin_lab(j, "A5", "CC1", 2)
    b.pin_lab(j, "B5", "CC2", 6)
    label_group(b, "CC1", R("5.1k", notes="Rd: sink, plain 5 V"), "R1", 101.6, 76.2)
    label_group(b, "CC2", R("5.1k"), "R2", 116.84, 76.2)
    dm1, dm2, dp1, dp2 = b.P(j, "A7"), b.P(j, "B7"), b.P(j, "A6"), b.P(j, "B6")
    xjn = dm1[0] + G
    b.w(dm1, (xjn, dm1[1]), (xjn, dm2[1]), dm2)
    b.w(dp1, (xjn, dp1[1]), (xjn, dp2[1]), dp2)
    e = b.add(S("Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "USBLC6-2SC6",
                "STMicroelectronics"), "U1", dm1[0] + 12 * G, dm2[1])
    i1, i2 = b.P(e, "1"), b.P(e, "3")
    b.w((xjn, dm2[1]), (i1[0], dm2[1])) if i1[1] == dm2[1] else b.w((xjn, dm2[1]), (xjn + G, dm2[1]), (xjn + G, i1[1]), i1)
    b.w((xjn, dp1[1]), (xjn + 3 * G, dp1[1]), (xjn + 3 * G, i2[1]), i2)
    b.pin_lab(e, "6", "USB_DM", 2)
    b.pin_lab(e, "4", "USB_DP", 2)
    vt = b.P(e, "5")
    b.w(vt, (vt[0], vb[1]))
    b.gnd(b.P(e, "2"))
    b.nc(j, "A8")
    b.nc(j, "B8")
    b.gnd(b.P(j, "A1"))
    sh = b.stub(j, "SH", 1)
    n = b.w(sh, (sh[0], sh[1] + 2 * G))
    b.shunt(C("4.7n"), "C1", n)
    b.shunt(R("1M"), "R4", b.w(n, (n[0] - 4 * G, n[1])))
    b.explain("HOW IT WORKS",
              "J1 is a through-hole USB-C (GCT USB4085, USB 2.0): every pin can be hand-soldered. 5.1 k on CC1/CC2 asks the charger",
              "for plain 5 V (no PD). VBUS goes to the base card (IF_VBUS_USB) and powers the module through the diode-OR there.",
              "U1 clamps ESD on D+/D-; the shield goes to ground through 1 M // 4.7 nF.", "",
              "CONNECTS TO THE MCU: D- PA11, D+ PA12 (USB full-speed device). Firmware update on every model - USB DFU (BOOT0 jumper)",
              "or MCUboot from the application - next to Ethernet on the H5 card and RS-485 / CAN on the model without Ethernet.")
    return b.finish()


# ====================================================================== RUN LED and ADC reference
def card_support(D, flag=True):
    b = Block(D, "card_support", "RUN LED and 2.5 V ADC reference - TL431 at VREF+")
    r = b.add(R("1k"), "R2", 20.32, 25.4)
    b.lab("LED_RUN", b.w(b.P(r, "1"), (b.P(r, "1")[0], b.P(r, "1")[1] - G)), "u")
    led = b.add_at(LED("green"), "D1", "A", b.P(r, "2"), rot=90)
    b.gnd(b.P(led, "K"))
    r3 = b.add(R("390", notes="about 2 mA - the TL431 needs at least 1 mA"), "R3", 45.72, 20.32)
    b.rail("+3V3", b.P(r3, "1"), "u")
    nd = b.P(r3, "2")
    ref = b.add_at(S("Reference_Voltage:TL431DBZ", "TL431A", SOT23, "TL431AIDBZR", "Texas Instruments",
                     alt="Nexperia TL431AIDBZR,215 / any SOT-23 TL431A or TL432A with the anode on pin 3",
                     notes="REF tied to K = 2.495 V"), "U1", "K", (nd[0], nd[1] + 2 * G), rot=90)
    b.w(nd, b.P(ref, "K"))
    rp = b.P(ref, "REF")
    b.w(rp, (rp[0], nd[1] + G), (nd[0], nd[1] + G))          # REF strapped to K
    b.gnd(b.P(ref, "A"))
    n2 = b.w(nd, (nd[0] + 8 * G, nd[1]))
    b.shunt(C("22u", "0805", notes="stability: the TL431 may oscillate with 0.01-6 uF; 22 uF keeps > 10 uF after DC bias"),
            "C2", (nd[0] + 5 * G, nd[1]))
    b.rail("VREF_2V5", n2, "u")
    if flag:      # one project per card (owner, 2026-12-07): each card flags its own VREF_2V5
        b.flag((nd[0] + 7 * G, nd[1]), "u")
    b.explain("HOW IT WORKS",
              "TL431 with REF tied to K: a 2.495 V shunt reference (A grade +-1 %) at VREF+, so the ADC full scale does not depend on the 3.3 V rail.",
              "R3 sets about 2 mA (the TL431 needs at least 1 mA; VREF+ takes well under 0.5 mA). C2 is required, not optional: with K = REF",
              "the TL431 may oscillate with 0.01-6 uF on its cathode (TI SLVS543S fig. 6-18), so VREF+ gets 22 uF plus the 100 nF at the pin.",
              "VREF+ settles about 15 ms after the 3.3 V rail: run the ADC calibration after that.",
              "Second source: any SOT-23 TL431 / TL432 with the anode on pin 3 - K and REF are tied, so their pin-1/2 swap does not matter.", "",
              "RUN LED: blinked by the MCU (PD15).")
    return b.finish()


# ====================================================================== RTC backup
def charge_cell(b, x, y, net="VBAT"):
    """3V3 - Schottky - 1 k - net, rechargeable coin cell to GND, PWR_FLAG and 100 nF."""
    b.rail("+3V3", (x, y), "u")
    d = b.add_at(S("Device:D_Schottky", "RB521S30", "Diode_SMD:D_SOD-523", "RB521S30T1G", "onsemi",
                   notes="blocks back-flow; drops the charge voltage to about 3.05 V"), "D1", "A", (x + 2 * G, y), rot=180)
    b.w((x, y), b.P(d, "A"))
    _, e = b.series(R("1k", notes="charge current limit"), "R1", b.P(d, "K"), gap=G)
    nd = b.w(e, (e[0] + 3 * G, e[1]))
    cell = b.add_at(S("Device:Battery_Cell", "MS621FE", "Battery:BatteryHolder_Seiko_MS621F", "MS621FE-FL11E", "Seiko",
                      alt="Panasonic ML621S/F9D", notes="rechargeable 3 V 5.5 mAh lithium coin cell, tab mount"),
                    "BT1", "+", (nd[0], nd[1] + G))
    b.w(nd, b.P(cell, "+"))
    b.gnd(b.P(cell, "-"))
    b.shunt(C("100n"), "C1", (nd[0] + 3 * G, nd[1]))
    end = b.w(nd, (nd[0] + 6 * G, nd[1]))
    b.rail(net, end, "u")
    b.flag((nd[0] + 5 * G, nd[1]), "u")
    return nd


def rtc_h5(D):
    b = Block(D, "rtc", "RTC backup - small rechargeable coin cell on VBAT")
    charge_cell(b, 20.32, 25.4)
    b.explain("HOW IT WORKS",
              "The MCU's own RTC runs from VBAT when the card has no power. MS621FE rechargeable cell (3 V, 5.5 mAh),",
              "trickle-charged from 3V3 through D1 (about 3.05 V, below the cell's 3.3 V limit) and R1.")
    return b.finish()


def rtc_c5(D):
    b = Block(D, "rtc", "RTC - PCF8523 with its own rechargeable coin cell (the C5A3 has no VBAT pin)")
    u = b.add(S("Timer_RTC:PCF8523T", "PCF8523T/1,118", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "PCF8523T/1,118", "NXP",
                notes="I2C address 0x68; battery switch-over"), "U1", 45.72, 40.64)
    b.pin_lab(u, "SCL", "IF_I2C_SCL", 2)
    b.pin_lab(u, "SDA", "IF_I2C_SDA", 2)
    b.pin_lab(u, "OSCI", "X1", 2)
    b.pin_lab(u, "OSCO", "X2", 2)
    b.pin_rail(u, "VDD", "+3V3")
    vb = b.stub(u, "VBAT", 1)
    b.rail("RTC_BAT", vb, "u")
    b.gnd(b.P(u, "VSS"))
    it = b.stub(u, "~{INT1}/CLKOUT" if any(p["name"] == "~{INT1}/CLKOUT" for p in u.pins()) else "7", 2)
    b.pullup(R("10k"), "R2", it)
    b.lab("RTC_INT", b.w(it, (it[0] + 3 * G, it[1])), "r")
    x = b.add(S("Device:Crystal", "32.768kHz", "Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm", "ABS07-32.768KHZ-7-T", "Abracon",
                notes="PCF8523 internal load capacitance"), "Y1", 25.4, 66.04)
    b.lab("X1", b.w(b.P(x, "1"), (b.P(x, "1")[0] - 2 * G, b.P(x, "1")[1])), "l")
    b.lab("X2", b.w(b.P(x, "2"), (b.P(x, "2")[0] + 2 * G, b.P(x, "2")[1])), "r")
    b.decap(C("100n"), "C2", 66.04, 25.4)
    charge_cell(b, 81.28, 50.8, net="RTC_BAT")
    b.explain("HOW IT WORKS",
              "The STM32C5A3 has no VBAT pin, so this card keeps time in an external PCF8523 on the I2C bus (address 0x68).",
              "It switches to its own MS621FE rechargeable cell when 3V3 is gone; D1 / R1 trickle-charge the cell (about 3.05 V).", "",
              "CONNECTS TO THE MCU: I2C1 SCL PB8 / SDA PB9 (shared with the base-card expanders), INT1 -> PA9 (RTC_INT).")
    return b.finish()


# ====================================================================== extra IO (C5 card)
OPA2 = S("Amplifier_Operational:LM2904", "TLV9062IDR", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "TLV9062IDR",
         "Texas Instruments", notes="symbol LM2904 (standard dual pinout)")


def extra_io(D):
    b = Block(D, "extra_io", "Model without Ethernet - AI5-AI6 and DI7-DI10 in the RJ45 space")
    t = b.add(TERM(8, "AI5 AI6 GND DI7-10 COM", "",
                   "8 poles in the RJ45 position: two-level block or wider cut-out (D-37 fit)"), "J1", 20.32, 50.8)
    for p, n in (("1", "AI5_IN"), ("2", "AI6_IN"), ("4", "DI7_IN"), ("5", "DI8_IN"), ("6", "DI9_IN"), ("7", "DI10_IN"),
                 ("8", "XDI_COM")):
        b.pin_lab(t, p, n, 2)
    b.rail("GND", b.stub(t, "3", 2), "l")
    for i, k in enumerate((5, 6)):
        ai_row(b, k, 50.8, 20.32 + i * 33.02, "AI%d_MODE" % k, "AI%d_LED" % k, "AI%d_B" % k, n=10 * (i + 1),
               in_net="AI%d_IN" % k)
        buffer_stage(b, "U1", i + 1, 162.56, 20.32 + i * 33.02, "AI%d_B" % k, "AI%d_ADC" % k,
                     "R%d" % (71 + i), "C%d" % (71 + i), OPA2)
    pw = b.add(OPA2, "U1", 172.72, 88.9, unit=3)
    b.pin_rail(pw, "V+", "+3V3")
    b.gnd(b.P(pw, "V-"))
    b.decap(C("100n"), "C5", 182.88, 88.9)
    for i, k in enumerate((7, 8, 9, 10)):
        di_row(b, k, 45.72 + (i % 2) * 96.52, 106.68 + (i // 2) * 27.94, "DI%d" % k, com_net="XDI_COM",
               in_net="DI%d_IN" % k, n=30 + 10 * i)
    b.explain("HOW IT WORKS",
              "The same front ends as the base card (see its analog and digital input blocks), on this card where the PHY and RJ45 sit on the H5 card.",
              "They wire straight to the C5A3, so they do not use card-connector pins.", "",
              "CONNECTS TO THE MCU: AI5 -> PE7 (ADC3_IN3), AI6 -> PE8 (ADC3_IN4), mode PC1 / PC2, LEDs PC3 / PA8,",
              "DI7-DI10 -> PA0-PA3 (GPIO).")
    return b.finish()


def pages(D, repo):
    rows = list(csv.DictReader(open(os.path.join(repo, "docs", "card-interface.csv"))))
    conn = {r["signal"]: r["pin"] for r in rows}
    h5_mcu = mcu_block(D, "h5", "MCU_ST_STM32H5:STM32H563VITx", "STM32H563VIT6", "Package_QFP:LQFP-100_14x14mm_P0.5mm",
                       dict(mpn="STM32H563VIT6", mfr="STMicroelectronics", alt="STM32H573VIT6 (same pinout, PSA L3)"), H5_PINS)
    h5_mcu.explain("HOW IT WORKS",
                   "Every MCU pin is labelled with its net; the card-interface nets (IF_...) go to {card_connector:J1}. The MCU's own IWDG (hardware mode, set by option byte)",
                   "resets it on a hang - there is no external watchdog. Decoupling per pin, 2 x 2.2 uF on VCAP,",
                   "VDDA through a ferrite, VREF+ = 2.5 V from the reference. HSE 25 MHz and LSE 32.768 kHz (RTC). BOOT0 jumper = USB DFU;",
                   "SWD pads for debugging. Pin map: docs/mcu-card-interface.md.")
    h5_blocks = [card_connector(D, rows, "h5", ("22k", "10k"), ("DNP", "10k"), conn), h5_mcu.finish(), ethernet(D),
                 nor_flash(D, "h5"), usb_c(D), card_support(D), rtc_h5(D)]
    c5_mcu = mcu_block(D, "c5", "UC:STM32C5A3VGTx", "STM32C5A3VGT6", "Package_QFP:LQFP-100_14x14mm_P0.5mm",
                       dict(mpn="STM32C5A3VGT6", mfr="STMicroelectronics", notes="DS15137 Rev 3"), C5_PINS)
    c5_mcu.explain("HOW IT WORKS",
                   "Every MCU pin is labelled with its net; the card-interface nets (IF_...) go to {card_connector:J1}. The MCU's own IWDG (hardware mode) resets it on a hang.",
                   "VDDA is bonded to VDD inside the C5A3;",
                   "VREF+ = 2.5 V from the reference; 2.2 uF on VCAP. No VBAT pin: the RTC is the PCF8523 block. BOOT0 jumper = bootloader.")
    c5_blocks = [card_connector(D, rows, "c5", ("10k", "10k"), ("DNP", "10k"), conn), c5_mcu.finish(), extra_io(D),
                 nor_flash(D, "c5"), usb_c(D), card_support(D), rtc_c5(D)]
    h5, _ = make_page(D, "mcu_card_h5", "MCU card - STM32H563 / H573 (model with Ethernet)", h5_blocks, 5000)
    c5, _ = make_page(D, "mcu_card_c5", "MCU card - STM32C5A3 (model without Ethernet)", c5_blocks, 7000)
    return h5, c5
