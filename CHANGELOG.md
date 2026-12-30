# Changelog

## Unreleased

- 2026-12-29: schematics regenerated (base 294 parts, H5 card 86, C5 card 110; ERC 0 errors; interface check PASS).
  - 4G UART link marked not fitted (owner; PRD D-29): the 4G card joins the stack bus. The footprints stay until the modem test S-9 passes. Items 52 and 53 of the draft BOM are now unfitted.
  - Fault fixed, field RS-485: the SM712 clamp and the termination sat on the terminal side of the PTCs, so 24 V on the terminals would have destroyed the clamp (PRD IO-5). The PTCs are now at the terminal.
  - Terminations of RS-485 and CAN: 2 x 56 R pulse-proof with a 50 mA PTC, so 24 V across the lines does not burn them. About +INR 40 at 100 units (ESTIMATE).
  - PTC part numbers corrected: MF-USMF005-2 / MF-USMF010-2 are 1210 size and 30 V on a 1206 footprint; now MF-NSMF005/60X-2 and MF-NSMF010/60X-2 (1206, 60 V).
  - Yageo resistor codes corrected (4.7k is 4K7, 120 is 120R). Stack-bus notes: 115,200 baud, modules only.
- 2026-12-07: One KiCad project per board (owner): base card stays in `fieldbus-controller/`, MCU cards move to `mcu_card_h5/` and `mcu_card_c5/` (no sheet symbols on the base card any more). References numbered from 1 on each board (were block x 100, cards 5000 / 7000). Notes now name the references printed on the page. PWR_FLAGs on each card's supply entry (+3V3, +5V, GND) and on the C5 card's VREF_2V5. `check_interface.py` takes the three netlists. Connectivity unchanged on all three boards (netlists compared); ERC: base 0 errors, cards 0 errors 0 warnings; interface check PASS.
- 2026-11-24: repository created (skeleton).
