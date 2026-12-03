"""Check every card connector against docs/card-interface.csv using KiCad's netlist.

Run: kicad-cli sch export netlist --format kicadxml -o net.xml fieldbus-controller/fieldbus-controller.kicad_sch
     python3 check_interface.py net.xml
"""
import csv
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
rows = {r["pin"]: r for r in csv.DictReader(open(os.path.join(REPO, "docs", "card-interface.csv")))}
tree = ET.parse(sys.argv[1]).getroot()
connectors = {}
for comp in tree.iter("comp"):
    val = comp.findtext("value")
    if val in ("MCU CARD", "TO BASE CARD"):
        sheet = comp.find("sheetpath").get("names")
        connectors[comp.get("ref")] = sheet
pinnet = {}
for net in tree.iter("net"):
    name = net.get("name")
    for node in net.iter("node"):
        if node.get("ref") in connectors:
            pinnet[(node.get("ref"), node.get("pin"))] = name
bad = 0
for ref, sheet in sorted(connectors.items()):
    for pin, r in rows.items():
        net = pinnet.get((ref, pin), "")
        short = net.rsplit("/", 1)[-1]
        want = r["signal"]
        if r["function"] == "SPARE":
            ok = short in ("", want) or short.startswith("unconnected-")
        else:
            ok = short == want
        if not ok:
            bad += 1
            print("MISMATCH %s %s pin %s: net %r, expected %r" % (sheet, ref, pin, net, want))
    print("%-16s %-6s checked %d pins" % (sheet, ref, len(rows)))
print("interface check:", "PASS" if bad == 0 and len(connectors) >= 2 else "FAIL (%d mismatches)" % bad)
