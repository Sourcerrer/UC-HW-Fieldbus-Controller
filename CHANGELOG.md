# Changelog

## Unreleased

- 2026-12-07: One KiCad project per board (owner): base card stays in `fieldbus-controller/`, MCU cards move to `mcu_card_h5/` and `mcu_card_c5/` (no sheet symbols on the base card any more). References numbered from 1 on each board (were block x 100, cards 5000 / 7000). Notes now name the references printed on the page. PWR_FLAGs on each card's supply entry (+3V3, +5V, GND) and on the C5 card's VREF_2V5. `check_interface.py` takes the three netlists. Connectivity unchanged on all three boards (netlists compared); ERC: base 0 errors, cards 0 errors 0 warnings; interface check PASS.
- 2026-11-24: repository created (skeleton).
