# 10CH Logic Level Shifter (`v1.0`)

A production-ready, **10-channel 3.3V to 5V bidirectional logic level shifter** PCB designed in **KiCad 10** using dual-supply, direction-controlled push-pull transceivers (**SN74LVC8T245PWR** + **SN74LVC2T45DCTR**) for high speed, clean edges, and reliable noise immunity.

---

## 3D PCB Preview

### Top View
![10CH Logic Level Shifter Top 3D View](images/pcb_top_3d.jpg)

### Bottom View
![10CH Logic Level Shifter Bottom 3D View](images/pcb_bottom_3d.jpg)

---

## Key Features

- **Dual-Supply Push-Pull Transceivers:**
  - **U1:** `SN74LVC8T245PWR` (8-channel, TSSOP-24) — Channels 1–8 (`A1`–`A8` ↔ `B1`–`B8`)
  - **U2:** `SN74LVC2T45DCTR` (2-channel, VSSOP-8 / SM8) — Channels 9–10 (`A9`–`A10` ↔ `B9`–`B10`)
- **Direction & Output Enable Control:**
  - `DIR1`, `DIR2`, and `OE` (active-low) broken out to the 3.3V header (`J1`)
  - **10 kΩ** pull-up/pull-down resistors so the board works out of the box without floating inputs (`OE` pulled to `GND` = enabled; `DIR1` & `DIR2` pulled to `VCCA` = A → B, 3.3V → 5V)
- **Power Integrity & Decoupling:**
  - Dedicated **100 nF (0603 X7R)** ceramic decoupling capacitors placed within `< 2 mm` of every `VCCA` and `VCCB` pin
  - **4.7 µF (0805)** bulk ceramic capacitors at both `VCCA` (`+3V3`) and `VCCB` (`+5V`) power headers
- **ESD Protection & Signal Integrity:**
  - **22 Ω (0603)** series damping resistors on all 10 B-side I/O lines to minimize ringing
  - **3× `TPD4E05U06DQAR`** (USON-10) ultra-low-capacitance ESD protection arrays covering all 10 external B-side lines
  - **0603 Green (`3.3V`) & Blue (`5V`)** power indicator LEDs with **1 kΩ** current-limiting resistors
- **PCB Layout & Stackup:**
  - **2-Layer FR-4**, compact **34.50 mm × 44.50 mm** footprint with breadboard-compatible **27.94 mm (1.1")** `2.54 mm` header spacing
  - Continuous, unbroken **Bottom Layer (`B.Cu`) GND pour** (`84.4%` fill ratio, `0` disconnected pairs) with `0.3 mm / 0.6 mm` GND stitching vias
  - **0.50 mm** power rails (`+3V3`, `+5V`), **0.25 mm** signal traces, and straight-through `A1`–`A10` ↔ `B1`–`B10` alignment
  - Clear **Top & Bottom silkscreen** labels (`3V3`, `5V`, `GND`, `A1`–`A10`, `B1`–`B10`, `DIR1`, `DIR2`, `OE`)

---

## Pinout

| Left Header `J1` (3.3V Side) | Right Header `J2` (5V Side) |
| :--- | :--- |
| `3V3` (`VCCA`) | `5V` (`VCCB`) |
| `GND` | `GND` |
| `A1` – `A10` | `B1` – `B10` |
| `GND` | `GND` |
| `DIR1` (Ch 1–8) | — |
| `DIR2` (Ch 9–10) | — |
| `OE` (Active-Low, Ch 1–8) | — |

---

## Bill of Materials (BOM)

| Designator | Qty | Value | Footprint | MPN | LCSC | DigiKey |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| `U1` | 1 | `SN74LVC8T245PWR` | `TSSOP-24_4.4x7.8mm_P0.65mm` | `SN74LVC8T245PWR` | `C27643` | `296-21970-1-ND` |
| `U2` | 1 | `SN74LVC2T45DCTR` | `VSSOP-8_3x3mm_P0.65mm` | `SN74LVC2T45DCTR` | `C22672` | `296-21966-1-ND` |
| `D1–D3` | 3 | `TPD4E05U06DQA` | `USON-10_2.5x1.0mm_P0.5mm` | `TPD4E05U06DQAR` | `C2827646` | `296-37863-1-ND` |
| `C1–C5` | 5 | `100nF` | `C_0603_1608Metric` | `CC0603KRX7R9BB104` | `C14663` | `311-1344-1-ND` |
| `C6, C7` | 2 | `4.7uF` | `C_0805_2012Metric` | `CL21A475KAQNNNE` | `C1779` | `1276-1046-1-ND` |
| `R1–R3` | 3 | `10k` | `R_0603_1608Metric` | `0603WAF1002T5E` | `C25804` | `311-10.0KHRCT-ND` |
| `R4–R13` | 10 | `22R` | `R_0603_1608Metric` | `0603WAF220JT5E` | `C23345` | `311-22GRCT-ND` |
| `R14, R15` | 2 | `1k` | `R_0603_1608Metric` | `0603WAF1001T5E` | `C21190` | `311-1.00KHRCT-ND` |
| `D4` | 1 | `Green_3V3` | `LED_0603_1608Metric` | `19-217/GHC-YR1S2/3T` | `C72043` | `160-1443-1-ND` |
| `D5` | 1 | `Blue_5V` | `LED_0603_1608Metric` | `19-217/BHC-ZL1M2RY/3T` | `C72041` | `160-1445-1-ND` |
| `J1` | 1 | `Conn_01x16_3V3` | `PinHeader_1x16_P2.54mm_Vertical` | `61301611121` | `C2337` | `732-5329-ND` |
| `J2` | 1 | `Conn_01x13_5V` | `PinHeader_1x13_P2.54mm_Vertical` | `61301311121` | `C124375` | `732-5326-ND` |

---

## Repository Structure & Deliverables

- `level_shifter_10ch.kicad_pro` / `.kicad_sch` / `.kicad_pcb` — KiCad 10 project, schematic, and PCB layout
- `deliverables/level_shifter_10ch_schematic.pdf` — Full schematic PDF
- `deliverables/level_shifter_10ch_bom.csv` — Complete BOM with MPN, LCSC, and DigiKey part numbers
- `deliverables/level_shifter_10ch_cpl.csv` — Pick-and-Place (CPL) file for SMT assembly
- `deliverables/level_shifter_10ch_gerbers.zip` & `deliverables/gerbers/` — Fabrication-ready Gerbers & Excellon drill files
- `erc_report.json` & `drc_report.json` — Verified **0 ERC violations**, **0 DRC errors**, **0 unconnected items**, and **0 schematic parity issues**

---

**Developer:** Gourab Dutta  
**College:** Academy of Technology  
**Club ID:** BCL-AOT-0081
