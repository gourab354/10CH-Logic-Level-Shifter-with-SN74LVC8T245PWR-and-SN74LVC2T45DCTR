import pathlib
import re
import pcbnew

PROJECT_DIR = pathlib.Path(r"C:\Users\goura\.gemini\antigravity\scratch\logic-level-shifter-10ch")
FP_DIR = pathlib.Path(r"C:\Program Files\KiCad\10.0\share\kicad\footprints")


def mm(val):
    return pcbnew.FromMM(val)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


def load_fp(lib_name, fp_name):
    fp = pcbnew.FootprintLoad(str(FP_DIR / f"{lib_name}.pretty"), fp_name)
    fp.SetFPID(pcbnew.LIB_ID(lib_name, fp_name))
    return fp


def parse_schematic_symbols():
    """Extract UUID and custom fields (MPN, LCSC, DigiKey) per Reference from .kicad_sch."""
    txt = (PROJECT_DIR / "level_shifter_10ch.kicad_sch").read_text(encoding="utf-8")
    info = {}
    for m in re.finditer(r'\n\t\(symbol\n\t\t\(lib_id "[^"]+"\)(.*?)\n\t\)', txt, re.S):
        blk = m.group(1)
        ref_m = re.search(r'\(property "Reference" "([^"]+)"', blk)
        uuid_m = re.search(r'\n\t\t\(uuid "([^"]+)"\)', blk)
        if not ref_m or not uuid_m:
            continue
        ref = ref_m.group(1)
        if ref.startswith("#"):
            continue
        fields = {}
        for f in ("MPN", "LCSC", "DigiKey"):
            fm = re.search(rf'\(property "{f}" "([^"]*)"', blk)
            if fm:
                fields[f] = fm.group(1)
        info[ref] = {"uuid": uuid_m.group(1), "fields": fields}
    return info


def add_track(board, layer, width_mm, x1, y1, x2, y2, net):
    if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
        return None
    tr = pcbnew.PCB_TRACK(board)
    tr.SetLayer(layer)
    tr.SetWidth(mm(width_mm))
    tr.SetStart(pt(x1, y1))
    tr.SetEnd(pt(x2, y2))
    tr.SetNet(net)
    board.Add(tr)
    return tr


def add_via(board, x, y, net, drill_mm=0.3, size_mm=0.6):
    via = pcbnew.PCB_VIA(board)
    via.SetPosition(pt(x, y))
    via.SetDrill(mm(drill_mm))
    via.SetWidth(mm(size_mm))
    via.SetViaType(pcbnew.VIATYPE_THROUGH)
    via.SetNet(net)
    board.Add(via)
    return via


def add_silk_text(board, text, x, y, layer=pcbnew.F_SilkS, size_mm=1.0, thick_mm=0.15, justify=pcbnew.GR_TEXT_H_ALIGN_CENTER):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(pt(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size_mm), mm(size_mm)))
    t.SetTextThickness(mm(thick_mm))
    t.SetHorizJustify(justify)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)
    return t


def pad_pos(fp, pad_num):
    for p in fp.Pads():
        if p.GetNumber() == str(pad_num):
            pos = p.GetPosition()
            return pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
    raise KeyError(f"Pad {pad_num} not found on {fp.GetReference()}")


def main():
    sch_info = parse_schematic_symbols()

    board = pcbnew.BOARD()
    board.SetFileName(str(PROJECT_DIR / "level_shifter_10ch.kicad_pcb"))

    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(2)
    ds.m_TrackMinWidth = mm(0.127)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_ViasMinDrill = mm(0.3)
    ds.m_MinClearance = mm(0.127)
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_SolderMaskMinWidth = mm(0.0)
    ds.m_SilkTextSizeMin = pcbnew.VECTOR2I(mm(1.0), mm(1.0))
    ds.m_SilkTextThicknessMin = mm(0.15)
    try:
        ds.m_NetSettings.GetDefaultNetclass().SetClearance(mm(0.127))
    except Exception:
        pass

    net_names = [
        "", "+3V3", "+5V", "GND", "/DIR1", "/DIR2", "/OE_N",
        "Net-(D4-A)", "Net-(D5-A)",
        *[f"/A{i}" for i in range(1, 11)],
        *[f"/B{i}_IC" for i in range(1, 11)],
        *[f"/B{i}_EXT" for i in range(1, 11)],
        "unconnected-(D1-NC-Pad6)", "unconnected-(D1-NC-Pad7)", "unconnected-(D1-NC-Pad9)", "unconnected-(D1-NC-Pad10)",
        "unconnected-(D2-NC-Pad6)", "unconnected-(D2-NC-Pad7)", "unconnected-(D2-NC-Pad9)", "unconnected-(D2-NC-Pad10)",
        "unconnected-(D3-D2+-Pad4)", "unconnected-(D3-D2--Pad5)", "unconnected-(D3-NC-Pad6)", "unconnected-(D3-NC-Pad7)",
        "unconnected-(D3-NC-Pad9)", "unconnected-(D3-NC-Pad10)",
    ]
    nets = {}
    for name in net_names:
        if name == "":
            nets[""] = board.FindNet("")
        else:
            ni = pcbnew.NETINFO_ITEM(board, name)
            board.Add(ni)
            nets[name] = ni

    # Board outline: 34.50 mm x 44.50 mm (< 45 mm x 35 mm, breadboard-compatible 27.94 mm spacing)
    W, H = 34.50, 44.50
    corners = [(0, 0), (W, 0), (W, H), (0, H)]
    for i in range(4):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        seg.SetStart(pt(*corners[i]))
        seg.SetEnd(pt(*corners[(i + 1) % 4]))
        board.Add(seg)

    def place_fp(lib, fp_name, ref, val, x, y, rot_deg, pad_net_map, show_ref=False):
        fp = load_fp(lib, fp_name)
        fp.SetReference(ref)
        fp.SetValue(val)
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(rot_deg)
        fp.Reference().SetVisible(show_ref)
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
        fp.Reference().SetTextThickness(mm(0.15))
        fp.Value().SetVisible(False)
        if ref in sch_info:
            fp.SetPath(pcbnew.KIID_PATH(f"/00000000-0000-0000-0000-000000000001/{sch_info[ref]['uuid']}"))
            for fk, fv in sch_info[ref]["fields"].items():
                fp.SetField(fk, fv)
            for fld in fp.GetFields():
                if fld.GetName() in sch_info[ref]["fields"]:
                    fld.SetVisible(False)
                    fld.SetLayer(pcbnew.F_Fab)
        for p in fp.Pads():
            pnum = p.GetNumber()
            if pnum in pad_net_map:
                p.SetNet(nets[pad_net_map[pnum]])
        board.Add(fp)
        return fp

    # 1. Headers J1 (Left, 3.3V) and J2 (Right, 5V) - exact 27.94 mm (11 x 2.54 mm) spacing
    j1_map = {str(i + 1): n for i, n in enumerate(
        ["+3V3", "GND", "/A1", "/A2", "/A3", "/A4", "/A5", "/A6", "/A7", "/A8", "/A9", "/A10", "GND", "/DIR1", "/DIR2", "/OE_N"]
    )}
    j1 = place_fp("Connector_PinHeader_2.54mm", "PinHeader_1x16_P2.54mm_Vertical", "J1", "Conn_01x16_3V3", 3.28, 3.20, 0, j1_map)

    j2_map = {str(i + 1): n for i, n in enumerate(
        ["+5V", "GND", "/B1_EXT", "/B2_EXT", "/B3_EXT", "/B4_EXT", "/B5_EXT", "/B6_EXT", "/B7_EXT", "/B8_EXT", "/B9_EXT", "/B10_EXT", "GND"]
    )}
    j2 = place_fp("Connector_PinHeader_2.54mm", "PinHeader_1x13_P2.54mm_Vertical", "J2", "Conn_01x13_5V", 31.22, 3.20, 0, j2_map)

    # 2. U1 (SN74LVC8T245PWR) & U2 (SN74LVC2T45DCTR)
    u1_map = {
        "1": "+3V3", "2": "/DIR1",
        "3": "/A1", "4": "/A2", "5": "/A3", "6": "/A4", "7": "/A5", "8": "/A6", "9": "/A7", "10": "/A8",
        "11": "GND", "12": "GND", "13": "GND",
        "14": "/B8_IC", "15": "/B7_IC", "16": "/B6_IC", "17": "/B5_IC",
        "18": "/B4_IC", "19": "/B3_IC", "20": "/B2_IC", "21": "/B1_IC",
        "22": "/OE_N", "23": "+5V", "24": "+5V",
    }
    u1 = place_fp("Package_SO", "TSSOP-24_4.4x7.8mm_P0.65mm", "U1", "SN74LVC8T245PWR", 12.60, 17.50, 0, u1_map)

    u2_map = {
        "1": "+3V3", "2": "/A9", "3": "/A10", "4": "GND",
        "5": "/B9_IC", "6": "/B10_IC", "7": "/DIR2", "8": "+5V",
    }
    u2 = place_fp("Package_SO", "VSSOP-8_3x3mm_P0.65mm", "U2", "SN74LVC2T45DCTR", 12.60, 30.00, 0, u2_map)

    # 3. Decoupling Capacitors C1..C5 (100nF 0603) within 2mm of IC power pins
    # rot=90 -> pad 1 (+3V3/+5V) at BOTTOM (y+0.775), pad 2 (GND) at TOP (y-0.775)
    c1 = place_fp("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF", 9.70, 11.80, 90, {"1": "+3V3", "2": "GND"})
    c2 = place_fp("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF", 13.45, 11.80, 90, {"1": "+5V", "2": "GND"})
    c3 = place_fp("Capacitor_SMD", "C_0603_1608Metric", "C3", "100nF", 15.05, 11.80, 90, {"1": "+5V", "2": "GND"})
    c4 = place_fp("Capacitor_SMD", "C_0603_1608Metric", "C4", "100nF", 10.45, 26.50, 90, {"1": "+3V3", "2": "GND"})
    c5 = place_fp("Capacitor_SMD", "C_0603_1608Metric", "C5", "100nF", 14.75, 26.50, 90, {"1": "+5V", "2": "GND"})

    # 4. Bulk Capacitors C6, C7 (4.7uF 0805) + LEDs + 1k Resistors at Y=5.20 (clear of Y=3.20 power rails!)
    c6 = place_fp("Capacitor_SMD", "C_0805_2012Metric", "C6", "4.7uF", 10.20, 5.20, 270, {"1": "+3V3", "2": "GND"})
    r14 = place_fp("Resistor_SMD", "R_0603_1608Metric", "R14", "1k", 12.60, 5.20, 270, {"1": "+3V3", "2": "Net-(D4-A)"})
    d4 = place_fp("LED_SMD", "LED_0603_1608Metric", "D4", "Green_3V3", 14.60, 5.20, 90, {"2": "Net-(D4-A)", "1": "GND"})
    d5 = place_fp("LED_SMD", "LED_0603_1608Metric", "D5", "Blue_5V", 19.90, 5.20, 90, {"2": "Net-(D5-A)", "1": "GND"})
    r15 = place_fp("Resistor_SMD", "R_0603_1608Metric", "R15", "1k", 21.90, 5.20, 270, {"1": "+5V", "2": "Net-(D5-A)"})
    c7 = place_fp("Capacitor_SMD", "C_0805_2012Metric", "C7", "4.7uF", 24.30, 5.20, 270, {"1": "+5V", "2": "GND"})

    # 5. 22R Series Damping Resistors R4..R13 (0603) aligned with B1..B10
    r_series = []
    for ch in range(1, 11):
        ry = 8.28 + (ch - 1) * 2.54
        r = place_fp("Resistor_SMD", "R_0603_1608Metric", f"R{ch + 3}", "22R", 21.20, ry, 0, {"1": f"/B{ch}_IC", "2": f"/B{ch}_EXT"})
        r_series.append(r)

    # 6. ESD Protection D1, D2, D3 (USON-10_2.5x1.0mm_P0.5mm, rot=0)
    d1 = place_fp("Package_SON", "USON-10_2.5x1.0mm_P0.5mm", "D1", "TPD4E05U06DQA", 24.80, 12.09, 0,
                  {"1": "/B1_EXT", "2": "/B2_EXT", "3": "GND", "4": "/B3_EXT", "5": "/B4_EXT",
                   "6": "unconnected-(D1-NC-Pad6)", "7": "unconnected-(D1-NC-Pad7)", "8": "GND",
                   "9": "unconnected-(D1-NC-Pad9)", "10": "unconnected-(D1-NC-Pad10)"})
    d2 = place_fp("Package_SON", "USON-10_2.5x1.0mm_P0.5mm", "D2", "TPD4E05U06DQA", 24.80, 22.25, 0,
                  {"1": "/B5_EXT", "2": "/B6_EXT", "3": "GND", "4": "/B7_EXT", "5": "/B8_EXT",
                   "6": "unconnected-(D2-NC-Pad6)", "7": "unconnected-(D2-NC-Pad7)", "8": "GND",
                   "9": "unconnected-(D2-NC-Pad9)", "10": "unconnected-(D2-NC-Pad10)"})
    d3 = place_fp("Package_SON", "USON-10_2.5x1.0mm_P0.5mm", "D3", "TPD4E05U06DQA", 24.80, 29.87, 0,
                  {"1": "/B9_EXT", "2": "/B10_EXT", "3": "GND",
                   "4": "unconnected-(D3-D2+-Pad4)", "5": "unconnected-(D3-D2--Pad5)",
                   "6": "unconnected-(D3-NC-Pad6)", "7": "unconnected-(D3-NC-Pad7)", "8": "GND",
                   "9": "unconnected-(D3-NC-Pad9)", "10": "unconnected-(D3-NC-Pad10)"})

    # 7. Control Pull-up/Pull-down 10k Resistors R1 (OE_N), R2 (DIR1), R3 (DIR2)
    r2 = place_fp("Resistor_SMD", "R_0603_1608Metric", "R2", "10k", 12.20, 36.22, 180, {"2": "/DIR1", "1": "+3V3"})
    r3 = place_fp("Resistor_SMD", "R_0603_1608Metric", "R3", "10k", 12.20, 38.76, 180, {"2": "/DIR2", "1": "+3V3"})
    r1 = place_fp("Resistor_SMD", "R_0603_1608Metric", "R1", "10k", 12.20, 41.30, 0, {"1": "/OE_N", "2": "GND"})

    # ==================== ROUTING ====================
    F_CU, B_CU = pcbnew.F_Cu, pcbnew.B_Cu

    # A1..A8: J1 (pins 3..10) -> U1 (pins 3..10) on F.Cu (non-crossing fan-in!)
    a_bend = {1: 7.70, 2: 7.10, 3: 6.50, 4: 5.90, 5: 5.90, 6: 6.50, 7: 7.10, 8: 7.70}
    for ch in range(1, 9):
        jx, jy = pad_pos(j1, ch + 2)
        ux, uy = pad_pos(u1, ch + 2)
        net = nets[f"/A{ch}"]
        bx = a_bend[ch]
        add_track(board, F_CU, 0.25, jx, jy, bx, jy, net)
        add_track(board, F_CU, 0.25, bx, jy, bx, uy, net)
        add_track(board, F_CU, 0.25, bx, uy, ux, uy, net)

    # A9..A10: J1 (pins 11..12) -> U2 (pins 2..3) on F.Cu
    for idx, ch in enumerate((9, 10)):
        jx, jy = pad_pos(j1, ch + 2)
        ux, uy = pad_pos(u2, 2 + idx)
        net = nets[f"/A{ch}"]
        bx = 8.00 - idx * 0.60
        add_track(board, F_CU, 0.25, jx, jy, bx, jy, net)
        add_track(board, F_CU, 0.25, bx, jy, bx, uy, net)
        add_track(board, F_CU, 0.25, bx, uy, ux, uy, net)

    # B1..B8: U1 (pins 21..14) -> R4..R11 (pad 1) on F.Cu (non-crossing fan-out!)
    b_bend = {1: 17.60, 2: 18.20, 3: 18.80, 4: 19.40, 5: 19.40, 6: 18.80, 7: 18.20, 8: 17.60}
    for ch in range(1, 9):
        ux, uy = pad_pos(u1, 22 - ch)
        rx, ry = pad_pos(r_series[ch - 1], 1)
        net = nets[f"/B{ch}_IC"]
        bx = b_bend[ch]
        add_track(board, F_CU, 0.25, ux, uy, bx, uy, net)
        add_track(board, F_CU, 0.25, bx, uy, bx, ry, net)
        add_track(board, F_CU, 0.25, bx, ry, rx, ry, net)

    # B9..B10: U2 (pins 5..6) -> R12..R13 (pad 1); B10 hops briefly on B.Cu to avoid crossing B9
    u2_5 = pad_pos(u2, 5)
    r12_1 = pad_pos(r_series[8], 1)
    add_track(board, F_CU, 0.25, u2_5[0], u2_5[1], 18.20, u2_5[1], nets["/B9_IC"])
    add_track(board, F_CU, 0.25, 18.20, u2_5[1], 18.20, r12_1[1], nets["/B9_IC"])
    add_track(board, F_CU, 0.25, 18.20, r12_1[1], r12_1[0], r12_1[1], nets["/B9_IC"])

    u2_6 = pad_pos(u2, 6)
    r13_1 = pad_pos(r_series[9], 1)
    add_track(board, F_CU, 0.25, u2_6[0], u2_6[1], 17.50, u2_6[1], nets["/B10_IC"])
    add_via(board, 17.50, u2_6[1], nets["/B10_IC"])
    add_track(board, B_CU, 0.25, 17.50, u2_6[1], 18.90, r13_1[1], nets["/B10_IC"])
    add_via(board, 18.90, r13_1[1], nets["/B10_IC"])
    add_track(board, F_CU, 0.25, 18.90, r13_1[1], r13_1[0], r13_1[1], nets["/B10_IC"])

    # B1_EXT..B10_EXT: straight parallel channels!
    # B1, B4, B5, B8 stay 100% on F.Cu; B2, B3, B6, B7, B9, B10 hop briefly on B.Cu under D1..D3
    def route_straight_tap(ch, dfp, dpad, tap_x):
        rx, ry = pad_pos(r_series[ch - 1], 2)
        jx, jy = pad_pos(j2, ch + 2)
        dx, dy = pad_pos(dfp, dpad)
        net = nets[f"/B{ch}_EXT"]
        add_track(board, F_CU, 0.25, rx, ry, jx, jy, net)
        add_track(board, F_CU, 0.20, tap_x, ry, tap_x, dy, net)
        add_track(board, F_CU, 0.20, tap_x, dy, dx, dy, net)

    def route_hop_esd(ch, dfp, dpad):
        rx, ry = pad_pos(r_series[ch - 1], 2)
        jx, jy = pad_pos(j2, ch + 2)
        dx, dy = pad_pos(dfp, dpad)
        net = nets[f"/B{ch}_EXT"]
        v1x, v2x = 22.30, 26.50
        add_track(board, F_CU, 0.25, rx, ry, v1x, ry, net)
        add_track(board, F_CU, 0.20, v1x, ry, v1x, dy, net)
        add_track(board, F_CU, 0.20, v1x, dy, dx, dy, net)
        add_via(board, v1x, ry, net)
        add_track(board, B_CU, 0.25, v1x, ry, v2x, jy, net)
        add_via(board, v2x, jy, net)
        add_track(board, F_CU, 0.25, v2x, jy, jx, jy, net)

    route_straight_tap(1, d1, 1, 23.10)
    route_hop_esd(2, d1, 2)
    route_hop_esd(3, d1, 4)
    route_straight_tap(4, d1, 5, 23.10)

    route_straight_tap(5, d2, 1, 23.10)
    route_hop_esd(6, d2, 2)
    route_hop_esd(7, d2, 4)
    route_straight_tap(8, d2, 5, 23.10)

    route_hop_esd(9, d3, 1)
    route_hop_esd(10, d3, 2)

    # Control lines: DIR1, DIR2, OE_N (dedicated orthogonal non-crossing B.Cu lanes!)
    # DIR1: J1.14 -> R2.2 -> via -> B.Cu (X=8.35) -> via at (8.35, uy) -> U1.2
    jx, jy = pad_pos(j1, 14)
    rx, ry = pad_pos(r2, 2)
    ux, uy = pad_pos(u1, 2)
    add_track(board, F_CU, 0.25, jx, jy, rx, ry, nets["/DIR1"])
    add_via(board, rx, ry - 0.9, nets["/DIR1"])
    add_track(board, F_CU, 0.25, rx, ry, rx, ry - 0.9, nets["/DIR1"])
    add_track(board, B_CU, 0.25, rx, ry - 0.9, 8.35, ry - 0.9, nets["/DIR1"])
    add_track(board, B_CU, 0.25, 8.35, ry - 0.9, 8.35, uy, nets["/DIR1"])
    add_via(board, 8.35, uy, nets["/DIR1"])
    add_track(board, F_CU, 0.25, 8.35, uy, ux, uy, nets["/DIR1"])

    # DIR2: J1.15 -> R3.2 -> via -> B.Cu (X=15.60) -> U2.7
    jx, jy = pad_pos(j1, 15)
    rx, ry = pad_pos(r3, 2)
    ux, uy = pad_pos(u2, 7)
    add_track(board, F_CU, 0.25, jx, jy, rx, ry, nets["/DIR2"])
    add_via(board, rx, ry - 0.9, nets["/DIR2"])
    add_track(board, F_CU, 0.25, rx, ry, rx, ry - 0.9, nets["/DIR2"])
    add_track(board, B_CU, 0.25, rx, ry - 0.9, 15.60, ry - 0.9, nets["/DIR2"])
    add_track(board, B_CU, 0.25, 15.60, ry - 0.9, 15.60, uy, nets["/DIR2"])
    add_via(board, 15.60, uy, nets["/DIR2"])
    add_track(board, F_CU, 0.25, 15.60, uy, ux, uy, nets["/DIR2"])

    # OE_N: J1.16 -> R1.1 -> via -> B.Cu (X=16.80) -> U1.22 (15.50, 15.225)
    jx, jy = pad_pos(j1, 16)
    rx, ry = pad_pos(r1, 1)
    ux, uy = pad_pos(u1, 22)
    add_track(board, F_CU, 0.25, jx, jy, rx, ry, nets["/OE_N"])
    add_via(board, rx, ry + 0.9, nets["/OE_N"])
    add_track(board, F_CU, 0.25, rx, ry, rx, ry + 0.9, nets["/OE_N"])
    add_track(board, B_CU, 0.25, rx, ry + 0.9, 16.80, ry + 0.9, nets["/OE_N"])
    add_track(board, B_CU, 0.25, 16.80, ry + 0.9, 16.80, uy, nets["/OE_N"])
    add_via(board, 16.80, uy, nets["/OE_N"])
    add_track(board, F_CU, 0.25, 16.80, uy, ux, uy, nets["/OE_N"])

    # Power routing (+3V3, 0.50 mm): top rail at Y=3.20, straight B.Cu bus at X=9.05 down to Y=34.30 (above R2!)
    j1_3v3 = pad_pos(j1, 1)
    c6_1 = pad_pos(c6, 1)
    r14_1 = pad_pos(r14, 1)
    c1_1 = pad_pos(c1, 1)
    u1_1 = pad_pos(u1, 1)
    c4_1 = pad_pos(c4, 1)
    u2_1 = pad_pos(u2, 1)
    r2_1 = pad_pos(r2, 1)
    r3_1 = pad_pos(r3, 1)
    add_track(board, F_CU, 0.50, *j1_3v3, r14_1[0], j1_3v3[1], nets["+3V3"])
    add_track(board, F_CU, 0.50, c6_1[0], j1_3v3[1], *c6_1, nets["+3V3"])
    add_track(board, F_CU, 0.50, r14_1[0], j1_3v3[1], *r14_1, nets["+3V3"])
    add_via(board, 9.05, j1_3v3[1], nets["+3V3"])
    add_track(board, B_CU, 0.50, 9.05, j1_3v3[1], 9.05, 34.30, nets["+3V3"])
    add_via(board, 9.05, c1_1[1], nets["+3V3"])
    add_track(board, F_CU, 0.50, 9.05, c1_1[1], *c1_1, nets["+3V3"])
    add_track(board, F_CU, 0.50, *c1_1, *u1_1, nets["+3V3"])
    add_via(board, 9.05, c4_1[1], nets["+3V3"])
    add_track(board, F_CU, 0.50, 9.05, c4_1[1], *c4_1, nets["+3V3"])
    add_track(board, F_CU, 0.50, *c4_1, *u2_1, nets["+3V3"])
    add_track(board, B_CU, 0.50, 9.05, 34.30, r2_1[0], 34.30, nets["+3V3"])
    add_via(board, r2_1[0], 34.30, nets["+3V3"])
    add_track(board, F_CU, 0.50, r2_1[0], 34.30, *r2_1, nets["+3V3"])
    add_track(board, F_CU, 0.50, *r2_1, *r3_1, nets["+3V3"])

    # LED internal traces
    add_track(board, F_CU, 0.25, *pad_pos(r14, 2), *pad_pos(d4, 2), nets["Net-(D4-A)"])
    add_track(board, F_CU, 0.25, *pad_pos(r15, 2), *pad_pos(d5, 2), nets["Net-(D5-A)"])

    # Power routing (+5V, 0.50 mm): top rail at Y=3.20, straight B.Cu bus at X=15.90
    j2_5v = pad_pos(j2, 1)
    c7_1 = pad_pos(c7, 1)
    r15_1 = pad_pos(r15, 1)
    c2_1 = pad_pos(c2, 1)
    c3_1 = pad_pos(c3, 1)
    u1_24 = pad_pos(u1, 24)
    u1_23 = pad_pos(u1, 23)
    c5_1 = pad_pos(c5, 1)
    u2_8 = pad_pos(u2, 8)
    add_track(board, F_CU, 0.50, *j2_5v, 15.90, j2_5v[1], nets["+5V"])
    add_track(board, F_CU, 0.50, c7_1[0], j2_5v[1], *c7_1, nets["+5V"])
    add_track(board, F_CU, 0.50, r15_1[0], j2_5v[1], *r15_1, nets["+5V"])
    add_via(board, 15.90, j2_5v[1], nets["+5V"])
    add_track(board, B_CU, 0.50, 15.90, j2_5v[1], 15.90, c5_1[1], nets["+5V"])
    add_via(board, 15.90, c3_1[1], nets["+5V"])
    add_track(board, F_CU, 0.50, 15.90, c3_1[1], *c3_1, nets["+5V"])
    add_track(board, F_CU, 0.50, *c3_1, *c2_1, nets["+5V"])
    add_track(board, F_CU, 0.50, *c2_1, *u1_24, nets["+5V"])
    add_track(board, F_CU, 0.50, *u1_24, *u1_23, nets["+5V"])
    add_via(board, 15.90, c5_1[1], nets["+5V"])
    add_track(board, F_CU, 0.50, 15.90, c5_1[1], *c5_1, nets["+5V"])
    add_track(board, F_CU, 0.50, *c5_1, *u2_8, nets["+5V"])

    # GND vias for every SMD GND pad (connecting F.Cu pad -> B.Cu GND plane)
    gnd_via_targets = [
        (pad_pos(c1, 2), (0.25, -0.9)),
        (pad_pos(c2, 2), (0, -0.9)),
        (pad_pos(c3, 2), (-0.25, -0.9)),
        (pad_pos(c4, 2), (0, -0.9)),
        (pad_pos(c5, 2), (0, -0.9)),
        (pad_pos(c6, 2), (0, 0.9)),
        (pad_pos(c7, 2), (0, 0.9)),
        (pad_pos(d4, 1), (0, 0.9)),
        (pad_pos(d5, 1), (0, 0.9)),
        (pad_pos(r1, 2), (0, -0.9)),
        (pad_pos(u1, 11), (0, 1.2)),
        (pad_pos(u1, 12), (0, 1.2)),
        (pad_pos(u1, 13), (-1.2, 1.2)),
        (pad_pos(u2, 4), (0, 1.2)),
    ]
    for (gx, gy), (ox, oy) in gnd_via_targets:
        vx, vy = gx + ox, gy + oy
        add_track(board, F_CU, 0.30, gx, gy, vx, vy, nets["GND"])
        add_via(board, vx, vy, nets["GND"])

    # ESD D1, D2, D3 GND pins (3 & 8): route out to X=25.95 and drop GND via
    for dfp in (d1, d2, d3):
        p3x, p3y = pad_pos(dfp, 3)
        p8x, p8y = pad_pos(dfp, 8)
        add_track(board, F_CU, 0.25, p3x, p3y, p8x, p8y, nets["GND"])
        add_track(board, F_CU, 0.25, p8x, p8y, p8x + 0.75, p8y, nets["GND"])
        add_via(board, p8x + 0.75, p8y, nets["GND"])

    # Continuous unbroken Bottom Layer GND Copper Pour
    zone = pcbnew.ZONE(board)
    zone.SetLayer(B_CU)
    zone.SetNet(nets["GND"])
    zone.SetLocalClearance(mm(0.20))
    zone.SetMinThickness(mm(0.20))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    zone.SetThermalReliefGap(mm(0.25))
    zone.SetThermalReliefSpokeWidth(mm(0.30))
    outline = zone.Outline()
    outline.NewOutline()
    for x, y in [(0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)]:
        outline.Append(mm(x), mm(y))
    board.Add(zone)

    # ==================== SILKSCREEN ====================
    add_silk_text(board, "10CH LEVEL SHIFTER", 17.25, 1.50, pcbnew.F_SilkS, 1.0, 0.15)
    add_silk_text(board, "<-- 3.3V | 5V -->", 20.80, 42.80, pcbnew.F_SilkS, 1.0, 0.15)
    add_silk_text(board, "v1.0", 31.20, 42.80, pcbnew.F_SilkS, 1.0, 0.15)

    j1_labels = ["3V3", "GND", "A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8", "A9", "A10", "GND", "DIR1", "DIR2", "OE"]
    for i, lbl in enumerate(j1_labels):
        py = 3.20 + i * 2.54
        add_silk_text(board, lbl, 5.05, py, pcbnew.F_SilkS, 1.0, 0.15, pcbnew.GR_TEXT_H_ALIGN_LEFT)
        # On B.SilkS (mirrored), RIGHT align makes text grow inward (rightward in PCB coords) away from J1 pads
        add_silk_text(board, lbl, 5.05, py, pcbnew.B_SilkS, 1.0, 0.15, pcbnew.GR_TEXT_H_ALIGN_RIGHT)

    j2_labels = ["5V", "GND", "B1", "B2", "B3", "B4", "B5", "B6", "B7", "B8", "B9", "B10", "GND"]
    for i, lbl in enumerate(j2_labels):
        py = 3.20 + i * 2.54
        add_silk_text(board, lbl, 29.45, py, pcbnew.F_SilkS, 1.0, 0.15, pcbnew.GR_TEXT_H_ALIGN_RIGHT)
        # On B.SilkS (mirrored), LEFT align makes text grow inward (leftward in PCB coords) away from J2 pads
        add_silk_text(board, lbl, 29.45, py, pcbnew.B_SilkS, 1.0, 0.15, pcbnew.GR_TEXT_H_ALIGN_LEFT)

    # Clean, non-overlapping component silkscreen labels
    add_silk_text(board, "U1", 12.60, 23.60, pcbnew.F_SilkS, 1.0, 0.15)
    add_silk_text(board, "U2", 12.60, 33.10, pcbnew.F_SilkS, 1.0, 0.15)
    add_silk_text(board, "3V3", 14.60, 7.60, pcbnew.F_SilkS, 0.9, 0.15)
    add_silk_text(board, "5V", 19.90, 7.60, pcbnew.F_SilkS, 0.9, 0.15)

    pcbnew.SaveBoard(str(PROJECT_DIR / "level_shifter_10ch.kicad_pcb"), board)
    print("Saved board successfully.", flush=True)


if __name__ == "__main__":
    main()
