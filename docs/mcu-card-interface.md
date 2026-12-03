# MCU-card interface — v1 (draft)

The contract between the Fieldbus base card and every MCU card (PRD BASE-11). It is MCU-neutral: every signal is a function that any candidate MCU provides (STM32C5A3VGT6, STM32H563 / H573VIT6, later others), so a new MCU only ever needs a new MCU card. v1 freezes with the first base-card fab; a breaking change becomes v2 with a new base-card revision.

Status, 2026-11-29: the pin table `card-interface.csv` is drafted for pin-budget option A (below), which waits on the owner's choice. The MCU pin maps follow that choice.

## Electrical

- **Connector:** 2.54 mm gold pin-header pair, 2 × 25 (D-36b), board spacing about 11 mm. The draft BOM lists Samtec TSW-125-07-G-D / SSW-125-01-G-D; a local gold berg-strip quote is still needed (R33).
- **Power from the base card** (no converter on the MCU card):
  - +3V3 on 2 pins. The MCU card's budget is about 0.25 A, set by the base-card LDO's dissipation (`02_Specifications.md` S-5).
  - +5V on 1 pin, at most 0.1 A, only for a future card that needs another rail.
  - The MCU card returns its USB-C VBUS to the base-card power path on `IF_VBUS_USB`.
- **Ground:** 7 pins: at both ends of the connector, and on both sides of the analog block.
- **Logic level:** 3.3 V.
- **ADC full scale is 2.5 V.** Each MCU card has its own reference at VREF+: a TL431A (SOT-23) with REF tied to K, 2.495 V ±1 %, 390 Ω from +3V3 (≈ 2 mA) and 22 µF. The 22 µF keeps the TL431 stable (it may oscillate with 0.01–6 µF at K = REF). Owner, 2026-11-30: "use tl431 sot package for analog reference", circuit ≤ INR 5. The base-card AI front ends scale 0–10 V to 0–2.40 V and 4–20 mA to 0.10–0.48 V, inside the TL431's lowest full scale (2.47 V). VREF+ settles ≈ 15 ms after the 3.3 V rail: firmware runs the ADC calibration after that.
- **Outputs safe state (IO-4; owner 2026-11-30: no external watchdog):**
  - The MCU's own IWDG runs in hardware mode (option byte), so a hung MCU is reset.
  - `IF_OUT_EN` (MCU, push-pull, 100 k pull-down on the base card) switches the 5 V relay-coil supply through a P-FET: the relays drop whenever the MCU is in reset or unpowered.
  - The other output lines have pull-downs on the base card (relay-driver inputs, AI mode, 4G PWRKEY / RESET); the TPS274160B EN inputs have internal pull-downs.
  - The TPS3430 watchdog, the AND gate and the WDI / NRST connector lines are gone; pins 30–31 are spares.
- **Pin table:** one table, `card-interface.csv`, one row per connector pin:

| Column | Meaning |
|---|---|
| `pin` | Connector pin number (odd pins one row, even pins the other) |
| `signal` | Net name used on every card, prefix `IF_`. Power nets keep their global names (`GND`, `+3V3`, `+5V`) |
| `function` | UART_TX, UART_RX, UART_DE, UART_RTS, UART_CTS, SPI_SCK, SPI_MOSI, SPI_MISO, SPI_CS, I2C_SCL, I2C_SDA, CAN_TX, CAN_RX, ADC, PWM, GPIO_IN, GPIO_OUT, OD, PWR, GND, SPARE |
| `direction` | Seen from the MCU: in, out, bidir, power |
| `capability` | What the MCU pin must support, e.g. `ADC channel`, `timer PWM channel`, `FDCAN TX` |
| `notes` | Anything else |

## Pin budget — open (owner, 2026-11-30)

The owner removed the I²C expanders ("remove this completely"; BASE-11: every IO line goes straight to the MCU) and the external watchdog. The 2 × 25 connector in `card-interface.csv` now carries 34 signals and 5 spares. The 22 lines that sat on the expanders have no connector pin or MCU pin yet. They are drawn on the base card with their pull resistors and marked OPEN:

| Group | Lines | Base-card side |
|---|---|---|
| Relays | RLY1–RLY6 | TPL7407L inputs, 100 k pull-downs |
| AI mode | AI1_MODE–AI4_MODE | mode-FET gates, 100 k pull-downs (0–10 V while in reset) |
| AI LEDs | AI1_LED–AI4_LED | LED + resistor |
| High-side sense select and fault | HS_SEL1, HS_SEL2, HS_FLT_N | 10 k series; FAULT has a 10 k pull-up |
| 4G modem control | 4G_PWRKEY, 4G_RESET | 100 Ω series + ESD, 100 k pull-downs |
| Status LEDs | LED_ERR, LED_BUS | LED + 1 k |
| Battery board | BAT_DET_N | 10 k pull-up |

With these lines the connector needs about 67 pins (34 + 22 signals + 11 power and ground), against 50 today. The connector size and the MCU pins are the owner's call ("i will sort everything out"; PRD D-41h).

## LED drive (IO-9)

- **Digital inputs:** LED in the input current path, on both cards.
- **Relays:** LED across the coil, switched with it.
- **High-side and extra outputs:** LED driven from the output.
- **Analog inputs:** LED for signal present / fault, driven by MCU GPIOs: AI1–AI4 on the base card (pins open, see the pin budget), AI5–AI6 from C5 GPIOs.
- **ERR and BUS:** on the base card, from MCU GPIOs (pins open). **RUN:** on the MCU card.

## Front space per card (BASE-11 update 2026-11-29)

- **H5 card (model with Ethernet):** LAN8720AI, 25 MHz crystal, RJ45 with magnetics, ESD.
- **C5 card (model without Ethernet):** the AI5–AI6 and DI7–DI10 front ends, using the same circuits as the base card, plus their LEDs and a terminal block in the RJ45 position. They go to C5 pins directly; nothing crosses the connector. The terminal's fit is checked in the fit study (D-37).

## Mechanical

Card outline, connector position, standoff holes, height limits over the base card, and the RJ45 / USB-C / LED positions at the housing cut-outs come from the enclosure fit study and are set in the MCU-card sheets of `fieldbus-controller/`.

## Pin maps

| Signal | STM32C5A3VGT6 pin | STM32H573VIT6 pin |
|---|---|---|
| (filled once the owner picks the pin-budget option) | | |

## Card ID

Each MCU card carries an ID strap (resistors read by its MCU) giving card type and revision, so firmware and the test jig know which card is fitted.

## Version history

| Version | Date | Change |
|---|---|---|
| v1 draft | 2026-11-24 | Created |
| v1 draft | 2026-11-29 | Pin table drafted for option A; pin budget; LED drive; ADC reference on the MCU card; front space per card; safe-state wiring |
