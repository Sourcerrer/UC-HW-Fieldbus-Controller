"""Check every card connector against docs/card-interface.csv using KiCad's netlist.

Run: for b in fieldbus-controller mcu_card_h5 mcu_card_c5; do
         kicad-cli sch export netlist --format kicadxml -o $b.xml $b/$b.kicad_sch; done
     python3 check_interface.py fieldbus-controller.xml mcu_card_h5.xml mcu_card_c5.xml
One project per board (owner, 2026-12-07): every netlist holds one card connector.
"""
import csv
import os
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
rows = {r["pin"]: r for r in csv.DictReader(open(os.path.join(REPO, "docs", "card-interface.csv")))}
connectors, pinnet = {}, {}
for f in sys.argv[1:]:
    tree = ET.parse(f).getroot()
    board = os.path.splitext(os.path.basename(f))[0]
    for comp in tree.iter("comp"):
        if comp.findtext("value") in ("MCU CARD", "TO BASE CARD"):
            connectors[(board, comp.get("ref"))] = board
    for net in tree.iter("net"):
        for node in net.iter("node"):
            if (board, node.get("ref")) in connectors:
                pinnet[((board, node.get("ref")), node.get("pin"))] = net.get("name")
bad = 0
for ref, sheet in sorted(connectors.items()):
    label = "%s %s" % ref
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
            print("MISMATCH %s pin %s: net %r, expected %r" % (label, pin, net, want))
    print("%-26s checked %d pins" % (label, len(rows)))
print("interface check:", "PASS" if bad == 0 and len(connectors) >= 3 else "FAIL (%d mismatches)" % bad)
