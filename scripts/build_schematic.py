import json
import pathlib
import re
import uuid

PROJECT_DIR = pathlib.Path(r"C:\Users\goura\.gemini\antigravity\scratch\logic-level-shifter-10ch")
KICAD_SYM_DIR = pathlib.Path(r"C:\Program Files\KiCad\10.0\share\kicad\symbols")


def uid():
    return str(uuid.uuid4())


def extract_symbol_block(lib_name: str, sym_name: str) -> str:
    txt = (KICAD_SYM_DIR / f"{lib_name}.kicad_sym").read_text(encoding="utf-8")
    pattern = rf'\t\(symbol "{re.escape(sym_name)}"\n'
    m = re.search(pattern, txt)
    if not m:
        raise ValueError(f"Symbol {lib_name}:{sym_name} not found")
    start = m.start()
    depth = 0
    i = start
    in_str = False
    escape = False
    while i < len(txt):
        ch = txt[i]
        if escape:
            escape = False
        elif ch == "\\":
            escape = True
        elif ch == '"':
            in_str = not in_str
        elif not in_str:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return txt[start : i + 1]
        i += 1
    raise ValueError(f"Unclosed symbol block for {lib_name}:{sym_name}")


def prefix_symbol_name(block: str, lib_name: str, sym_name: str) -> str:
    # Replace top-level symbol name with Lib:SymName
    block = block.replace(f'(symbol "{sym_name}"', f'(symbol "{lib_name}:{sym_name}"', 1)
    return block


def build_custom_sym_lib():
    # Build LevelShifter.kicad_sym with SN74LVC8T245PWR and SN74LVC2T45DCTR
    # using exact TI datasheet pinouts.
    u1_pins_left = [
        ("1", "VCCA", "power_in", -12.7, 15.24),
        ("2", "DIR", "input", -12.7, 12.7),
        ("3", "A1", "bidirectional", -12.7, 7.62),
        ("4", "A2", "bidirectional", -12.7, 5.08),
        ("5", "A3", "bidirectional", -12.7, 2.54),
        ("6", "A4", "bidirectional", -12.7, 0.0),
        ("7", "A5", "bidirectional", -12.7, -2.54),
        ("8", "A6", "bidirectional", -12.7, -5.08),
        ("9", "A7", "bidirectional", -12.7, -7.62),
        ("10", "A8", "bidirectional", -12.7, -10.16),
        ("22", "~{OE}", "input", -12.7, -15.24),
    ]
    u1_pins_right = [
        ("23", "VCCB", "power_in", 12.7, 15.24),
        ("24", "VCCB", "power_in", 12.7, 12.7),
        ("21", "B1", "bidirectional", 12.7, 7.62),
        ("20", "B2", "bidirectional", 12.7, 5.08),
        ("19", "B3", "bidirectional", 12.7, 2.54),
        ("18", "B4", "bidirectional", 12.7, 0.0),
        ("17", "B5", "bidirectional", 12.7, -2.54),
        ("16", "B6", "bidirectional", 12.7, -5.08),
        ("15", "B7", "bidirectional", 12.7, -7.62),
        ("14", "B8", "bidirectional", 12.7, -10.16),
    ]
    u1_pins_bottom = [
        ("11", "GND", "power_in", -2.54, -20.32),
        ("12", "GND", "power_in", 0.0, -20.32),
        ("13", "GND", "power_in", 2.54, -20.32),
    ]

    def pin_str(num, name, ptype, x, y, rot, length=2.54):
        return f"""\t\t\t(pin {ptype} line
\t\t\t\t(at {x} {y} {rot})
\t\t\t\t(length {length})
\t\t\t\t(name "{name}"
\t\t\t\t\t(effects (font (size 1.27 1.27)))
\t\t\t\t)
\t\t\t\t(number "{num}"
\t\t\t\t\t(effects (font (size 1.27 1.27)))
\t\t\t\t)
\t\t\t)"""

    u1_pin_blocks = []
    for num, name, ptype, x, y in u1_pins_left:
        u1_pin_blocks.append(pin_str(num, name, ptype, x, y, 0))
    for num, name, ptype, x, y in u1_pins_right:
        u1_pin_blocks.append(pin_str(num, name, ptype, x, y, 180))
    for num, name, ptype, x, y in u1_pins_bottom:
        u1_pin_blocks.append(pin_str(num, name, ptype, x, y, 90))

    u2_pins = [
        ("1", "VCCA", "power_in", -10.16, 5.08, 0),
        ("2", "A1", "bidirectional", -10.16, 0.0, 0),
        ("3", "A2", "bidirectional", -10.16, -2.54, 0),
        ("7", "DIR", "input", -10.16, -7.62, 0),
        ("8", "VCCB", "power_in", 10.16, 5.08, 180),
        ("5", "B1", "bidirectional", 10.16, 0.0, 180),
        ("6", "B2", "bidirectional", 10.16, -2.54, 180),
        ("4", "GND", "power_in", 0.0, -12.7, 90),
    ]
    u2_pin_blocks = [pin_str(num, name, ptype, x, y, rot) for num, name, ptype, x, y, rot in u2_pins]

    esd_pins = [
        ("1", "D1+", "passive", -12.7, 2.54, 0, 5.08),
        ("2", "D1-", "passive", -12.7, -2.54, 0, 5.08),
        ("3", "GND", "power_in", 0.0, -12.7, 90, 5.08),
        ("4", "D2+", "passive", 12.7, 2.54, 180, 5.08),
        ("5", "D2-", "passive", 12.7, -2.54, 180, 5.08),
        ("6", "NC", "free", 12.7, -7.62, 180, 5.08),
        ("7", "NC", "free", 12.7, 7.62, 180, 5.08),
        ("8", "GND", "passive", 0.0, -12.7, 90, 5.08),
        ("9", "NC", "free", -12.7, -7.62, 0, 5.08),
        ("10", "NC", "free", -12.7, 7.62, 0, 5.08),
    ]
    esd_pin_blocks = [pin_str(num, name, ptype, x, y, rot, length=ln) for num, name, ptype, x, y, rot, ln in esd_pins]

    sym_lib = f"""(kicad_symbol_lib
\t(version 20251024)
\t(generator "kicad_symbol_editor")
\t(generator_version "10.0")
\t(symbol "SN74LVC8T245PWR"
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t(property "Reference" "U" (at -10.16 19.05 0) (effects (font (size 1.27 1.27))))
\t\t(property "Value" "SN74LVC8T245PWR" (at 0 19.05 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm" (at 0 -22.86 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(property "Datasheet" "https://www.ti.com/lit/ds/symlink/sn74lvc8t245.pdf" (at 0 -25.4 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(property "Description" "8-bit dual-supply translating transceiver, 3-state, TSSOP-24" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(symbol "SN74LVC8T245PWR_0_1"
\t\t\t(rectangle (start -10.16 17.78) (end 10.16 -17.78) (stroke (width 0.254) (type default)) (fill (type background)))
\t\t)
\t\t(symbol "SN74LVC8T245PWR_1_1"
{chr(10).join(u1_pin_blocks)}
\t\t)
\t\t(embedded_fonts no)
\t)
\t(symbol "SN74LVC2T45DCTR"
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t(property "Reference" "U" (at -7.62 11.43 0) (effects (font (size 1.27 1.27))))
\t\t(property "Value" "SN74LVC2T45DCTR" (at 0 11.43 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "Package_SO:VSSOP-8_3x3mm_P0.65mm" (at 0 -15.24 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(property "Datasheet" "https://www.ti.com/lit/ds/symlink/sn74lvc2t45.pdf" (at 0 -17.78 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(property "Description" "2-bit dual-supply translating transceiver, SM8/VSSOP-8" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(symbol "SN74LVC2T45DCTR_0_1"
\t\t\t(rectangle (start -7.62 10.16) (end 7.62 -10.16) (stroke (width 0.254) (type default)) (fill (type background)))
\t\t)
\t\t(symbol "SN74LVC2T45DCTR_1_1"
{chr(10).join(u2_pin_blocks)}
\t\t)
\t\t(embedded_fonts no)
\t)
\t(symbol "TPD4E05U06DQA"
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(in_pos_files yes)
\t\t(duplicate_pin_numbers_are_jumpers no)
\t\t(property "Reference" "D" (at -5.08 8.89 0) (effects (font (size 1.27 1.27))))
\t\t(property "Value" "TPD4E05U06DQA" (at 0 8.89 0) (effects (font (size 1.27 1.27))))
\t\t(property "Footprint" "Package_SON:USON-10_2.5x1.0mm_P0.5mm" (at 0 -12.7 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(property "Datasheet" "https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf" (at 0 -15.24 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(property "Description" "4-Channel ESD Protection Diode Array, USON-10" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
\t\t(symbol "TPD4E05U06DQA_0_1"
\t\t\t(rectangle (start -7.62 8.89) (end 7.62 -7.62) (stroke (width 0.254) (type default)) (fill (type background)))
\t\t)
\t\t(symbol "TPD4E05U06DQA_1_1"
{chr(10).join(esd_pin_blocks)}
\t\t)
\t\t(embedded_fonts no)
\t)
)
"""
    (PROJECT_DIR / "LevelShifter.kicad_sym").write_text(sym_lib, encoding="utf-8")
    sym_dir_str = "C:/Program Files/KiCad/10.0/share/kicad/symbols"
    fp_dir_str = "C:/Program Files/KiCad/10.0/share/kicad/footprints"
    sym_table = f"""(sym_lib_table
  (version 7)
  (lib (name "LevelShifter")(type "KiCad")(uri "${{KIPRJMOD}}/LevelShifter.kicad_sym")(options "")(descr ""))
  (lib (name "Device")(type "KiCad")(uri "{sym_dir_str}/Device.kicad_sym")(options "")(descr ""))
  (lib (name "Connector_Generic")(type "KiCad")(uri "{sym_dir_str}/Connector_Generic.kicad_sym")(options "")(descr ""))
  (lib (name "Power_Protection")(type "KiCad")(uri "{sym_dir_str}/Power_Protection.kicad_sym")(options "")(descr ""))
  (lib (name "power")(type "KiCad")(uri "{sym_dir_str}/power.kicad_sym")(options "")(descr ""))
)
"""
    fp_table = f"""(fp_lib_table
  (version 7)
  (lib (name "Package_SO")(type "KiCad")(uri "{fp_dir_str}/Package_SO.pretty")(options "")(descr ""))
  (lib (name "Package_SON")(type "KiCad")(uri "{fp_dir_str}/Package_SON.pretty")(options "")(descr ""))
  (lib (name "Resistor_SMD")(type "KiCad")(uri "{fp_dir_str}/Resistor_SMD.pretty")(options "")(descr ""))
  (lib (name "Capacitor_SMD")(type "KiCad")(uri "{fp_dir_str}/Capacitor_SMD.pretty")(options "")(descr ""))
  (lib (name "LED_SMD")(type "KiCad")(uri "{fp_dir_str}/LED_SMD.pretty")(options "")(descr ""))
  (lib (name "Connector_PinHeader_2.54mm")(type "KiCad")(uri "{fp_dir_str}/Connector_PinHeader_2.54mm.pretty")(options "")(descr ""))
)
"""
    (PROJECT_DIR / "sym-lib-table").write_text(sym_table, encoding="utf-8")
    (PROJECT_DIR / "fp-lib-table").write_text(fp_table, encoding="utf-8")


def build_project_file():
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.25,
                    "copper_text_size_h": 1.5,
                    "copper_text_size_v": 1.5,
                    "silk_line_width": 0.15,
                    "silk_text_size_h": 1.0,
                    "silk_text_size_v": 1.0,
                },
                "rules": {
                    "min_clearance": 0.127,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.5,
                    "min_silk_clearance": 0.1,
                    "min_text_height": 1.0,
                    "min_text_thickness": 0.15,
                    "min_track_width": 0.127,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.6,
                    "solder_mask_clearance": 0.0,
                    "solder_mask_min_width": 0.0,
                },
            },
            "layer_presets": [],
        },
        "meta": {"filename": "level_shifter_10ch.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.127,
                    "diff_pair_gap": 0.25,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.2,
                    "line_style": 0,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                    "name": "Default",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.25,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                    "wire_width": 6,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.127,
                    "diff_pair_gap": 0.25,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.2,
                    "line_style": 0,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                    "name": "Power",
                    "pcb_color": "rgba(0, 0, 0, 0.000)",
                    "schematic_color": "rgba(0, 0, 0, 0.000)",
                    "track_width": 0.5,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                    "wire_width": 6,
                },
            ],
            "netclass_assignments": {
                "+3V3": ["Power"],
                "+5V": ["Power"],
                "GND": ["Power"],
            },
        },
        "schematic": {
            "annotate_start_num": 0,
            "drawing": {
                "default_line_thickness": 6.0,
                "default_text_size": 50.0,
                "field_names": [],
                "intersheets_ref_own_page": False,
                "intersheets_ref_prefix": "",
                "intersheets_ref_short": False,
                "intersheets_ref_show": False,
                "intersheets_ref_suffix": "",
                "junction_size_choice": 3,
                "label_size_ratio": 0.375,
                "operating_point_overlay_i_precision": 3,
                "operating_point_overlay_i_range": "~A",
                "operating_point_overlay_v_precision": 3,
                "operating_point_overlay_v_range": "~V",
                "overbar_offset_ratio": 1.23,
                "pin_symbol_size": 25.0,
                "text_offset_ratio": 0.15,
            },
        },
    }
    (PROJECT_DIR / "level_shifter_10ch.kicad_pro").write_text(json.dumps(pro, indent=2), encoding="utf-8")


def build_schematic():
    # Extract required library symbols into lib_symbols
    custom_txt = (PROJECT_DIR / "LevelShifter.kicad_sym").read_text(encoding="utf-8")
    def extract_local(sym_name):
        m = re.search(rf'\t\(symbol "{re.escape(sym_name)}"\n', custom_txt)
        start = m.start()
        depth, i, in_str, esc = 0, start, False, False
        while i < len(custom_txt):
            ch = custom_txt[i]
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': in_str = not in_str
            elif not in_str:
                if ch == "(": depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        return custom_txt[start : i + 1].replace(f'(symbol "{sym_name}"', f'(symbol "LevelShifter:{sym_name}"', 1)
            i += 1
        raise RuntimeError(sym_name)

    lib_syms = [
        extract_local("SN74LVC8T245PWR"),
        extract_local("SN74LVC2T45DCTR"),
        extract_local("TPD4E05U06DQA"),
        prefix_symbol_name(extract_symbol_block("Device", "R"), "Device", "R"),
        prefix_symbol_name(extract_symbol_block("Device", "C"), "Device", "C"),
        prefix_symbol_name(extract_symbol_block("Device", "LED"), "Device", "LED"),
        prefix_symbol_name(extract_symbol_block("Connector_Generic", "Conn_01x16"), "Connector_Generic", "Conn_01x16"),
        prefix_symbol_name(extract_symbol_block("Connector_Generic", "Conn_01x13"), "Connector_Generic", "Conn_01x13"),
        prefix_symbol_name(extract_symbol_block("power", "+3V3"), "power", "+3V3"),
        prefix_symbol_name(extract_symbol_block("power", "+5V"), "power", "+5V"),
        prefix_symbol_name(extract_symbol_block("power", "GND"), "power", "GND"),
        prefix_symbol_name(extract_symbol_block("power", "PWR_FLAG"), "power", "PWR_FLAG"),
    ]

    instances = []
    wires = []
    labels = []
    no_connects = []
    junctions = []

    def add_wire(x1, y1, x2, y2):
        wires.append(f'\t(wire (pts (xy {x1:.3f} {y1:.3f}) (xy {x2:.3f} {y2:.3f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')

    def add_label(name, x, y, rot=0):
        labels.append(f'\t(label "{name}" (at {x:.3f} {y:.3f} {rot}) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "{uid()}"))')

    def add_nc(x, y):
        no_connects.append(f'\t(no_connect (at {x:.3f} {y:.3f}) (uuid "{uid()}"))')

    def add_junction(x, y):
        junctions.append(f'\t(junction (at {x:.3f} {y:.3f}) (diameter 0) (color 0 0 0 0) (uuid "{uid()}"))')

    def add_sym(lib_id, ref, val, fp, x, y, rot=0, mpn="", lcsc="", digikey="", dnp=False, hide_val=False):
        props = [
            f'\t\t(property "Reference" "{ref}" (at {x:.3f} {y - 2.54:.3f} 0) (effects (font (size 1.27 1.27))))',
            f'\t\t(property "Value" "{val}" (at {x:.3f} {y + 2.54:.3f} 0) (effects (font (size 1.27 1.27)){" (hide yes)" if hide_val else ""}))',
            f'\t\t(property "Footprint" "{fp}" (at {x:.3f} {y:.3f} 0) (effects (font (size 1.27 1.27)) (hide yes)))',
            f'\t\t(property "Datasheet" "~" (at {x:.3f} {y:.3f} 0) (effects (font (size 1.27 1.27)) (hide yes)))',
        ]
        if mpn:
            props.append(f'\t\t(property "MPN" "{mpn}" (at {x:.3f} {y:.3f} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        if lcsc:
            props.append(f'\t\t(property "LCSC" "{lcsc}" (at {x:.3f} {y:.3f} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        if digikey:
            props.append(f'\t\t(property "DigiKey" "{digikey}" (at {x:.3f} {y:.3f} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
        instances.append(f"""\t(symbol
\t\t(lib_id "{lib_id}")
\t\t(at {x:.3f} {y:.3f} {rot})
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp {"yes" if dnp else "no"})
\t\t(fields_autoplaced yes)
\t\t(uuid "{uid()}")
{chr(10).join(props)}
\t\t(instances (project "level_shifter_10ch" (path "/00000000-0000-0000-0000-000000000001" (reference "{ref}") (unit 1))))
\t)""")

    pwr_idx = 1
    def add_pwr(net_sym, x, y, rot=0):
        nonlocal pwr_idx
        ref = f"#PWR{pwr_idx:03d}"
        pwr_idx += 1
        add_sym(f"power:{net_sym}", ref, net_sym, "", x, y, rot=rot)

    flg_idx = 1
    def add_pwr_flag(x, y):
        nonlocal flg_idx
        ref = f"#FLG{flg_idx:03d}"
        flg_idx += 1
        add_sym("power:PWR_FLAG", ref, "PWR_FLAG", "", x, y, rot=0)

    # 1. Left Header J1 (1x16) at (38.10, 76.20)
    j1x, j1y = 38.10, 76.20
    add_sym(
        "Connector_Generic:Conn_01x16",
        "J1",
        "Conn_01x16_3V3",
        "Connector_PinHeader_2.54mm:PinHeader_1x16_P2.54mm_Vertical",
        j1x,
        j1y,
        mpn="61301611121",
        lcsc="C2337",
        digikey="732-5329-ND",
    )
    j1_nets = ["+3V3", "GND", "A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "GND", "DIR1", "DIR2", "OE_N"]
    j1_pin_ys = [17.78 - i * 2.54 for i in range(16)]
    for i, net in enumerate(j1_nets):
        px = j1x - 5.08
        py = j1y - j1_pin_ys[i]
        if net in ("+3V3", "GND"):
            add_wire(px, py, px - 5.08, py)
            add_pwr(net, px - 5.08, py, rot=0 if net == "+3V3" else 0)
        else:
            add_wire(px, py, px - 7.62, py)
            add_label(net, px - 7.62, py)

    # Add PWR_FLAG on +3V3, +5V, GND so ERC sees all power nets driven
    add_pwr("+3V3", 25.4, 30.48)
    add_pwr_flag(25.4, 30.48)
    add_pwr("+5V", 35.56, 30.48)
    add_pwr_flag(35.56, 30.48)
    add_pwr("GND", 45.72, 30.48)
    add_pwr_flag(45.72, 30.48)

    # 2. Right Header J2 (1x13) at (241.30, 73.66)
    j2x, j2y = 241.30, 73.66
    add_sym(
        "Connector_Generic:Conn_01x13",
        "J2",
        "Conn_01x13_5V",
        "Connector_PinHeader_2.54mm:PinHeader_1x13_P2.54mm_Vertical",
        j2x,
        j2y,
        mpn="61301311121",
        lcsc="C124375",
        digikey="732-5326-ND",
    )
    j2_nets = ["+5V", "GND", "B1_EXT", "B2_EXT", "B3_EXT", "B4_EXT", "B5_EXT", "B6_EXT", "B7_EXT", "B8_EXT", "B9_EXT", "B10_EXT", "GND"]
    j2_pin_ys = [15.24 - i * 2.54 for i in range(13)]
    for i, net in enumerate(j2_nets):
        px = j2x - 5.08
        py = j2y - j2_pin_ys[i]
        if net in ("+5V", "GND"):
            add_wire(px, py, px - 5.08, py)
            add_pwr(net, px - 5.08, py)
        else:
            add_wire(px, py, px - 7.62, py)
            add_label(net, px - 7.62, py)

    # 3. U1: SN74LVC8T245PWR at (101.60, 68.58)
    u1x, u1y = 101.60, 68.58
    add_sym(
        "LevelShifter:SN74LVC8T245PWR",
        "U1",
        "SN74LVC8T245PWR",
        "Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm",
        u1x,
        u1y,
        mpn="SN74LVC8T245PWR",
        lcsc="C27643",
        digikey="296-21970-1-ND",
    )
    # U1 Left pins
    u1_left = [
        ("VCCA", 15.24, "+3V3"),
        ("DIR", 12.70, "DIR1"),
        ("A1", 7.62, "A1"),
        ("A2", 5.08, "A2"),
        ("A3", 2.54, "A3"),
        ("A4", 0.00, "A4"),
        ("A5", -2.54, "A5"),
        ("A6", -5.08, "A6"),
        ("A7", -7.62, "A7"),
        ("A8", -10.16, "A8"),
        ("OE_N", -15.24, "OE_N"),
    ]
    for _, sy, net in u1_left:
        px, py = u1x - 12.7, u1y - sy
        if net == "+3V3":
            add_wire(px, py, px - 5.08, py)
            add_pwr("+3V3", px - 5.08, py)
        else:
            add_wire(px, py, px - 7.62, py)
            add_label(net, px - 7.62, py)

    # U1 Right pins
    u1_right = [
        ("VCCB1", 15.24, "+5V"),
        ("VCCB2", 12.70, "+5V"),
        ("B1", 7.62, "B1_IC"),
        ("B2", 5.08, "B2_IC"),
        ("B3", 2.54, "B3_IC"),
        ("B4", 0.00, "B4_IC"),
        ("B5", -2.54, "B5_IC"),
        ("B6", -5.08, "B6_IC"),
        ("B7", -7.62, "B7_IC"),
        ("B8", -10.16, "B8_IC"),
    ]
    for _, sy, net in u1_right:
        px, py = u1x + 12.7, u1y - sy
        if net == "+5V":
            add_wire(px, py, px + 5.08, py)
            add_pwr("+5V", px + 5.08, py)
        else:
            add_wire(px, py, px + 7.62, py)
            add_label(net, px + 7.62, py)

    # U1 Bottom GND pins (-2.54, 0, +2.54 at sy=-20.32)
    for sx in (-2.54, 0.0, 2.54):
        px, py = u1x + sx, u1y + 20.32
        add_wire(px, py, px, py + 2.54)
    add_wire(u1x - 2.54, u1y + 22.86, u1x + 2.54, u1y + 22.86)
    add_junction(u1x, u1y + 22.86)
    add_wire(u1x, u1y + 22.86, u1x, u1y + 25.40)
    add_pwr("GND", u1x, u1y + 25.40)

    # 4. U2: SN74LVC2T45DCTR at (101.60, 121.92)
    u2x, u2y = 101.60, 121.92
    add_sym(
        "LevelShifter:SN74LVC2T45DCTR",
        "U2",
        "SN74LVC2T45DCTR",
        "Package_SO:VSSOP-8_3x3mm_P0.65mm",
        u2x,
        u2y,
        mpn="SN74LVC2T45DCTR",
        lcsc="C22672",
        digikey="296-21966-1-ND",
    )
    for sy, net in [(5.08, "+3V3"), (0.0, "A9"), (-2.54, "A10"), (-7.62, "DIR2")]:
        px, py = u2x - 10.16, u2y - sy
        if net == "+3V3":
            add_wire(px, py, px - 5.08, py)
            add_pwr("+3V3", px - 5.08, py)
        else:
            add_wire(px, py, px - 7.62, py)
            add_label(net, px - 7.62, py)

    for sy, net in [(5.08, "+5V"), (0.0, "B9_IC"), (-2.54, "B10_IC")]:
        px, py = u2x + 10.16, u2y - sy
        if net == "+5V":
            add_wire(px, py, px + 5.08, py)
            add_pwr("+5V", px + 5.08, py)
        else:
            add_wire(px, py, px + 7.62, py)
            add_label(net, px + 7.62, py)

    add_wire(u2x, u2y + 12.7, u2x, u2y + 15.24)
    add_pwr("GND", u2x, u2y + 15.24)

    # 5. Control Pull-up / Pull-down 10k Resistors (R1, R2, R3)
    # R1: OE_N pull-down to GND; R2: DIR1 pull-up to +3V3; R3: DIR2 pull-up to +3V3
    ctrl_res = [
        ("R1", "OE_N", "GND", 63.50, 114.30),
        ("R2", "DIR1", "+3V3", 76.20, 114.30),
        ("R3", "DIR2", "+3V3", 88.90, 114.30),
    ]
    # Note: R1 top=+3V3/net, bottom=GND. Let's put net on top for R1, +3V3 on top for R2/R3
    for ref, net_sig, pwr_net, rx, ry in ctrl_res:
        add_sym("Device:R", ref, "10k", "Resistor_SMD:R_0603_1608Metric", rx, ry, mpn="0603WAF1002T5E", lcsc="C25804", digikey="311-10.0KHRCT-ND")
        top_y, bot_y = ry - 3.81, ry + 3.81
        if pwr_net == "GND":
            add_wire(rx, top_y, rx, top_y - 2.54)
            add_label(net_sig, rx, top_y - 2.54)
            add_wire(rx, bot_y, rx, bot_y + 2.54)
            add_pwr("GND", rx, bot_y + 2.54)
        else:
            add_wire(rx, top_y, rx, top_y - 2.54)
            add_pwr(pwr_net, rx, top_y - 2.54)
            add_wire(rx, bot_y, rx, bot_y + 2.54)
            add_label(net_sig, rx, bot_y + 2.54)

    # 6. 22 Ohm Series Damping Resistors (R4..R13) on B1..B10
    for ch in range(1, 11):
        ref = f"R{ch + 3}"
        rx = 152.40
        ry = 45.72 + (ch - 1) * 7.62
        add_sym("Device:R", ref, "22R", "Resistor_SMD:R_0603_1608Metric", rx, ry, rot=90, mpn="0603WAF220JT5E", lcsc="C23345", digikey="311-22GRCT-ND")
        # rot=90 -> pin1 at (rx - 3.81, ry), pin2 at (rx + 3.81, ry)
        add_wire(rx - 3.81, ry, rx - 8.89, ry)
        add_label(f"B{ch}_IC", rx - 8.89, ry)
        add_wire(rx + 3.81, ry, rx + 8.89, ry)
        add_label(f"B{ch}_EXT", rx + 8.89, ry)

    # 7. ESD Protection: 3x TPD4E05U06DQA (D1, D2, D3) protecting B1_EXT..B10_EXT
    esd_groups = [
        ("D1", ["B1_EXT", "B2_EXT", "B3_EXT", "B4_EXT"], 195.58, 53.34),
        ("D2", ["B5_EXT", "B6_EXT", "B7_EXT", "B8_EXT"], 195.58, 86.36),
        ("D3", ["B9_EXT", "B10_EXT", None, None], 195.58, 119.38),
    ]
    esd_pins = [(-12.7, 2.54), (-12.7, -2.54), (12.7, 2.54), (12.7, -2.54)]
    nc_pins = [(-12.7, 7.62), (-12.7, -7.62), (12.7, 7.62), (12.7, -7.62)]
    for ref, ch_nets, dx, dy in esd_groups:
        add_sym(
            "LevelShifter:TPD4E05U06DQA",
            ref,
            "TPD4E05U06DQA",
            "Package_SON:USON-10_2.5x1.0mm_P0.5mm",
            dx,
            dy,
            mpn="TPD4E05U06DQAR",
            lcsc="C2827646",
            digikey="296-37863-1-ND",
        )
        for (sx, sy), net in zip(esd_pins, ch_nets):
            px, py = dx + sx, dy - sy
            if net:
                if sx < 0:
                    add_wire(px, py, px - 5.08, py)
                    add_label(net, px - 5.08, py)
                else:
                    add_wire(px, py, px + 5.08, py)
                    add_label(net, px + 5.08, py)
            else:
                add_nc(px, py)
        for sx, sy in nc_pins:
            add_nc(dx + sx, dy - sy)
        # GND at (0, -12.7) -> (dx, dy + 12.7)
        add_wire(dx, dy + 12.7, dx, dy + 15.24)
        add_pwr("GND", dx, dy + 15.24)

    # 8. Decoupling Capacitors (C1..C5 = 100nF 0603) + Bulk Capacitors (C6..C7 = 4.7uF 0805)
    caps = [
        ("C1", "100nF", "Capacitor_SMD:C_0603_1608Metric", "+3V3", 50.80, 152.40, "CC0603KRX7R9BB104", "C14663", "311-1344-1-ND"),
        ("C2", "100nF", "Capacitor_SMD:C_0603_1608Metric", "+5V", 63.50, 152.40, "CC0603KRX7R9BB104", "C14663", "311-1344-1-ND"),
        ("C3", "100nF", "Capacitor_SMD:C_0603_1608Metric", "+5V", 76.20, 152.40, "CC0603KRX7R9BB104", "C14663", "311-1344-1-ND"),
        ("C4", "100nF", "Capacitor_SMD:C_0603_1608Metric", "+3V3", 88.90, 152.40, "CC0603KRX7R9BB104", "C14663", "311-1344-1-ND"),
        ("C5", "100nF", "Capacitor_SMD:C_0603_1608Metric", "+5V", 101.60, 152.40, "CC0603KRX7R9BB104", "C14663", "311-1344-1-ND"),
        ("C6", "4.7uF", "Capacitor_SMD:C_0805_2012Metric", "+3V3", 114.30, 152.40, "CL21A475KAQNNNE", "C1779", "1276-1046-1-ND"),
        ("C7", "4.7uF", "Capacitor_SMD:C_0805_2012Metric", "+5V", 127.00, 152.40, "CL21A475KAQNNNE", "C1779", "1276-1046-1-ND"),
    ]
    for ref, val, fp, rail, cx, cy, mpn, lcsc, dk in caps:
        add_sym("Device:C", ref, val, fp, cx, cy, mpn=mpn, lcsc=lcsc, digikey=dk)
        add_wire(cx, cy - 3.81, cx, cy - 6.35)
        add_pwr(rail, cx, cy - 6.35)
        add_wire(cx, cy + 3.81, cx, cy + 6.35)
        add_pwr("GND", cx, cy + 6.35)

    # 9. Power Indicator LEDs: D4 (Green 3.3V) + R14 (1k), D5 (Blue 5V) + R15 (1k)
    leds = [
        ("R14", "D4", "Green_3V3", "+3V3", 152.40, 152.40, "19-217/GHC-YR1S2/3T", "C72043", "160-1443-1-ND"),
        ("R15", "D5", "Blue_5V", "+5V", 177.80, 152.40, "19-217/BHC-ZL1M2RY/3T", "C72041", "160-1445-1-ND"),
    ]
    for rref, dref, dval, rail, lx, ly, mpn, lcsc, dk in leds:
        # Resistor vertical at (lx, ly - 10.16), LED vertical rot=270 at (lx, ly + 2.54)
        # Wait: LED pin 2 (A) at (+3.81, 0), pin 1 (K) at (-3.81, 0). rot=270 -> A is at (0, -3.81) [top], K is at (0, +3.81) [bottom]!
        ry = ly - 10.16
        add_sym("Device:R", rref, "1k", "Resistor_SMD:R_0603_1608Metric", lx, ry, mpn="0603WAF1001T5E", lcsc="C21190", digikey="311-1.00KHRCT-ND")
        add_wire(lx, ry - 3.81, lx, ry - 6.35)
        add_pwr(rail, lx, ry - 6.35)
        dy = ly + 2.54
        add_sym("Device:LED", dref, dval, "LED_SMD:LED_0603_1608Metric", lx, dy, rot=90, mpn=mpn, lcsc=lcsc, digikey=dk)
        add_wire(lx, ry + 3.81, lx, dy - 3.81)
        add_wire(lx, dy + 3.81, lx, dy + 6.35)
        add_pwr("GND", lx, dy + 6.35)

    sch = f"""(kicad_sch
\t(version 20250114)
\t(generator "eeschema")
\t(generator_version "10.0")
\t(uuid "00000000-0000-0000-0000-000000000001")
\t(paper "A3")
\t(title_block
\t\t(title "10-Channel 3.3V to 5V Bidirectional Logic Level Shifter")
\t\t(date "2026-12-12")
\t\t(rev "v1.0")
\t\t(comment 1 "Dual-Supply SN74LVC8T245PWR (8-ch) + SN74LVC2T45DCTR (2-ch)")
\t\t(comment 2 "22R Series Damping + TPD4E05U06 ESD Protection + 100nF/4.7uF Decoupling")
\t)
\t(lib_symbols
{chr(10).join(lib_syms)}
\t)
{chr(10).join(junctions)}
{chr(10).join(no_connects)}
{chr(10).join(wires)}
{chr(10).join(labels)}
{chr(10).join(instances)}
\t(sheet_instances
\t\t(path "/"
\t\t\t(page "1")
\t\t)
\t)
\t(embedded_fonts no)
)
"""
    (PROJECT_DIR / "level_shifter_10ch.kicad_sch").write_text(sch, encoding="utf-8")


if __name__ == "__main__":
    PROJECT_DIR.mkdir(parents=True, exist_ok=True)
    build_custom_sym_lib()
    build_project_file()
    build_schematic()
    print("Generated project and schematic successfully.")
