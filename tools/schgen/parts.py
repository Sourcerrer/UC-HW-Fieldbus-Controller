"""Part specs (symbol, value, footprint, fields) used by the board drawings."""

FPR = {"0603": "Resistor_SMD:R_0603_1608Metric", "1206": "Resistor_SMD:R_1206_3216Metric",
       "1W": "Resistor_THT:R_Axial_DIN0414_L11.9mm_D4.5mm_P15.24mm_Horizontal"}
FPC = {"0603": "Capacitor_SMD:C_0603_1608Metric", "0805": "Capacitor_SMD:C_0805_2012Metric",
       "1206": "Capacitor_SMD:C_1206_3216Metric", "CP8x10": "Capacitor_SMD:CP_Elec_8x10",
       "X2": "Capacitor_THT:C_Rect_L13.0mm_W5.0mm_P10.00mm_FKS3_FKP3_MKS4"}
SOT23 = "Package_TO_SOT_SMD:SOT-23"


def S(lib, val, fp, mpn="", mfr="", alt="", notes="", dnp=False, in_bom=True):
    return {"lib": lib, "val": val, "fp": fp, "dnp": dnp, "in_bom": in_bom,
            "f": {"MPN": mpn, "Manufacturer": mfr, "MPN_Alt": alt, "Notes": notes}}


def rcode(val):
    """Yageo value code: the multiplier letter replaces the decimal point (4.7k -> 4K7, 10k -> 10K, 100 -> 100R)."""
    v = val.upper()
    if v[-1] not in "KM":
        return v.replace(".", "R") if "." in v else v + "R"
    return v[:-1].replace(".", v[-1]) if "." in v else v


def R(val, size="0603", mpn=None, mfr="Yageo", notes="", dnp=False):
    if mpn is None:
        code = rcode(val)
        mpn = {"0603": "RC0603FR-07%sL", "1206": "RC1206FR-07%sL"}.get(size, "%s") % code
    return S("Device:R", val, FPR[size], mpn, mfr, notes=notes, dnp=dnp)


def C(val, size="0603", mpn=None, mfr=None, notes=""):
    lib = "Device:C_Polarized" if size == "CP8x10" else "Device:C"
    d = {("100n", "0603"): ("CC0603KRX7R9BB104", "Yageo"), ("10u", "0805"): ("CL21B106KAYQNNE", "Samsung"),
         ("10u", "1206"): ("CL31B106KBHNNNE", "Samsung"), ("47u", "CP8x10"): ("EEE-FK1H470P", "Panasonic"),
         ("1u", "0603"): ("CL10B105KA8NNNC", "Samsung"), ("10n", "0603"): ("CC0603KRX7R9BB103", "Yageo"),
         ("1n", "0603"): ("CC0603KRX7R9BB102", "Yageo"), ("4.7n", "0603"): ("CC0603KRX7R9BB472", "Yageo"),
         ("22n", "0603"): ("CC0603KRX7R9BB223", "Yageo"), ("2.2u", "0603"): ("CL10B225KO8NNNC", "Samsung"),
         ("4.7u", "0805"): ("CL21B475KAFNNNE", "Samsung")}
    if mpn is None:
        mpn, mfr = d.get((val, size), ("", ""))
    return S(lib, val, FPC[size], mpn, mfr or "", notes=notes)


def LED(colour):
    mpn = {"green": "150060GS75000", "red": "150060RS75000", "yellow": "150060YS75000"}[colour]
    return S("Device:LED", colour, "LED_SMD:LED_0603_1608Metric", mpn, "Wurth Elektronik")


SCHOTTKY = S("Device:D_Schottky", "B360B", "Diode_SMD:D_SMB", "B360B-13-F", "Diodes Inc", alt="onsemi MBRS360T3G")
TVS33 = S("Device:D_Zener", "SMBJ33A", "Diode_SMD:D_SMB", "SMBJ33A", "Littelfuse", alt="Vishay SMBJ33A-E3/52",
          notes="D-42c open: 53 V clamp vs 38 V buck / 48 V switch abs max")
TVS33CA = S("Device:D_TVS", "SMBJ33CA", "Diode_SMD:D_SMB", "SMBJ33CA-E3/52", "Vishay")
ZENER12 = S("Device:D_Zener", "12V", "Diode_SMD:D_SOD-123", "MMSZ5242BT1G", "onsemi", notes="gate clamp")
D4148 = S("Device:D", "1N4148W", "Diode_SMD:D_SOD-123", "1N4148W-7-F", "Diodes Inc")
BAT54S = S("Diode:BAT54S", "BAT54S", SOT23, "BAT54S,215", "Nexperia")
PFET_REV = S("Transistor_FET:ZXMP4A16G", "DMP6023LE-13", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "DMP6023LE-13",
             "Diodes Inc", notes="reverse-polarity P-FET; symbol ZXMP4A16G (same G-D-S pinout)")
AO3400 = S("Transistor_FET:AO3400A", "AO3400A", SOT23, "AO3400A", "Alpha & Omega")
AO3401 = S("Transistor_FET:AO3401A", "AO3401A", SOT23, "AO3401A", "Alpha & Omega")
PTC185 = S("Device:Polyfuse", "1.85A", "Fuse:Fuse_2920_7451Metric", "MF-LSMF185/33X-2", "Bourns")
RSURGE_56 = S("Device:R", "56", FPR["1206"], "ERJ-P08F56R0V", "Panasonic", "Vishay CRCW120656R0FKEAHP (pulse-proof, drop-in)",
              notes="half of the 120 R termination, 0.66 W pulse-proof: stands 24 V until the PTC trips")
PTC50 = S("Device:Polyfuse", "50mA", "Fuse:Fuse_1206_3216Metric", "MF-NSMF005/60X-2", "Bourns",
          alt="Littelfuse 1206L005/60 (check hold current)", notes="60 V, 50 mA hold, 1206")
PTC100 = S("Device:Polyfuse", "100mA", "Fuse:Fuse_1206_3216Metric", "MF-NSMF010/60X-2", "Bourns", notes="60 V, 100 mA hold, 1206")
FB220 = S("Device:FerriteBead", "220R@100MHz", "Inductor_SMD:L_0603_1608Metric", "BLM18PG221SN1D", "Murata")
TB = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1-%d-3.81_1x%02d_P3.81mm_Horizontal"


def TERM(n, val, mpn, notes=""):
    return S("Connector:Screw_Terminal_01x%02d" % n, val, TB % (n, n), mpn, "Phoenix Contact", notes=notes)


TERM5 = S("Connector:Screw_Terminal_01x03", "NC NO COM",
          "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", "1715734",
          "Phoenix Contact", notes="300 V terminal, 8 mm from SELV (SAF-2)")
