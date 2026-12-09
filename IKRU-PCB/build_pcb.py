"""Generate IKRU-PCB.kicad_pcb (carrier board). Run with KiCad's python:
   "C:/Program Files/KiCad/10.0/bin/python.exe" build_pcb.py
Pins come from firmware/controller/controller.ino. Includes a tiny 2-layer grid router."""
import heapq, math, os
import pcbnew
from pcbnew import VECTOR2I, FromMM, ToMM

FP = "C:/Program Files/KiCad/10.0/share/kicad/footprints/"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "IKRU-PCB.kicad_pcb")
W = 25.4            # DevKit row spacing (mm): estimated from board width 28 mm and the photo (pins ~1.3 mm in from each edge); verify with calipers
CLR, G, VIA_D, VIA_DRILL = 0.2, 0.5, 0.9, 0.4
TIE_ROT = 270
WIDTH = {"VM": 1.0, "MGND": 1.0, "5V": 0.6, "3V3": 0.3, "M1_A": 0.8, "M1_B": 0.8, "M2_A": 0.8, "M2_B": 0.8}  # default 0.25
mm = lambda v: FromMM(v)
P = lambda x, y: VECTOR2I(mm(x), mm(y))

DRV_X, DRV_W, DRV_Y = 20, 15.24, 20.32  # DRV8833 right column x offset from ESP left row, column spacing (0.6", from photo proportions; sheet gives only 18 x 26 mm), first pin y
devL = ["EN", "VP", "VN", "IO34", "IO35", "IO32", "IO33", "IO25", "IO26", "IO27", "IO14", "IO12", "IO13", "GND", "5V"]  # 30-pin DevKit, USB at the bottom, pin 1 at top; last = VIN
devR = ["IO23", "IO22", "TX0", "RX0", "IO21", "IO19", "IO18", "IO5", "TX2", "RX2", "IO4", "IO2", "IO15", "GND", "3V3"]
# (ref, value, lib, fp, x, y, rot, [pad nets])
HDR = "Connector_PinHeader_2.54mm.pretty/PinHeader_1x%02d_P2.54mm_Vertical"
TB = "TerminalBlock_Phoenix.pretty/TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
parts = [
    ("U1L", "ESP32 DevKit left", "Connector_PinSocket_2.54mm.pretty/PinSocket_1x15_P2.54mm_Vertical", 0, 0, 0, devL),
    ("U1R", "ESP32 DevKit right", "Connector_PinSocket_2.54mm.pretty/PinSocket_1x15_P2.54mm_Vertical", W, 0, 0, devR),
    ("U2L", "DRV8833 left: EEP OUT1 OUT2 OUT3 OUT4 ULT", "Connector_PinSocket_2.54mm.pretty/PinSocket_1x06_P2.54mm_Vertical", -DRV_X - DRV_W, DRV_Y, 0, ["IO13", "M1_A", "M1_B", "M2_A", "M2_B", "ULT"]),
    ("U2R", "DRV8833 right: IN4 IN3 GND VCC(VM) IN2 IN1", "Connector_PinSocket_2.54mm.pretty/PinSocket_1x06_P2.54mm_Vertical", -DRV_X, DRV_Y, 0, ["IO12", "IO14", "MGND", "VM", "IO27", "IO26"]),
    ("J1", "DRV8833 VM GND IN1 IN2 IN3 IN4 EEP", HDR % 7, -12, 2.54, 0, ["VM", "GND", "IO26", "IO27", "IO14", "IO12", "IO13"]),
    ("J2", "Speaker GND VCC SIG", "Connector_PinSocket_2.54mm.pretty/PinSocket_1x03_P2.54mm_Vertical", -12, 17, 0, ["GND", "3V3", "IO25"]),
    ("J3", "Front cliff VCC TRIG ECHO GND", "Connector_PinSocket_2.54mm.pretty/PinSocket_1x04_P2.54mm_Vertical", -12, 2.54, 0, ["3V3", "IO32", "IO33", "GND"]),
    ("J4", "OLED GND VCC SCL SDA", "Connector_PinSocket_2.54mm.pretty/PinSocket_1x04_P2.54mm_Vertical", W + 10, 2.54, 0, ["GND", "3V3", "IO22", "IO21"]),
    ("J5", "Back cliff VCC TRIG ECHO GND", "Connector_PinSocket_2.54mm.pretty/PinSocket_1x04_P2.54mm_Vertical", W + 10, 37, 0, ["3V3", "IO18", "IO19", "GND"]),
    ("J6", "Fork servo GND 5V SIG", HDR % 3, W + 12, 30, 0, ["GND", "5V", "IO15"]),
    ("J7", "Main sonar VCC TRIG ECHO GND", "Connector_PinSocket_2.54mm.pretty/PinSocket_1x04_P2.54mm_Vertical", W + 10, 20, 0, ["3V3", "IO23", "IO34", "GND"]),
    ("J8", "Motor buck +", "TestPoint.pretty/TestPoint_THTPad_D2.5mm_Drill1.2mm", -32, 42, 0, ["VM"]),
    ("J12", "Motor out OUT1", "TestPoint.pretty/TestPoint_THTPad_D2.5mm_Drill1.2mm", -41, 2, 0, ["M1_A"]),
    ("J13", "Motor out OUT2", "TestPoint.pretty/TestPoint_THTPad_D2.5mm_Drill1.2mm", -36, 2, 0, ["M1_B"]),
    ("J14", "Motor out OUT3", "TestPoint.pretty/TestPoint_THTPad_D2.5mm_Drill1.2mm", -41, 43.5, 0, ["M2_A"]),
    ("J15", "Motor out OUT4", "TestPoint.pretty/TestPoint_THTPad_D2.5mm_Drill1.2mm", -36, 43.5, 0, ["M2_B"]),
    ("J10", "Motor buck -", "TestPoint.pretty/TestPoint_THTPad_D2.5mm_Drill1.2mm", -27, 42, 0, ["MGND"]),
    ("TIE1", "Net tie MGND-GND (single join point)", "NetTie.pretty/NetTie-2_SMD_Pad0.5mm", -27, 43.5, TIE_ROT, ["MGND", "GND"]),
    ("J9", "ESP buck +", "TestPoint.pretty/TestPoint_THTPad_D2.5mm_Drill1.2mm", -10, 42, 0, ["5V"]),
    ("J11", "ESP buck -", "TestPoint.pretty/TestPoint_THTPad_D2.5mm_Drill1.2mm", -5, 42, 0, ["GND"]),
]
# Staged build: add a module's refs here once the user approved the previous one.
STAGE = {"U1L", "U1R", "U2L", "U2R", "J4", "J8", "J9", "J10", "J11", "TIE1", "J3", "J5", "J7", "J2", "J12", "J13", "J14", "J15"}  # 1: ESP32 DevKit, 2: DRV8833
parts = [p for p in parts if p[0] in STAGE]
X0, X1, Y0, Y1 = (-DRV_X - DRV_W - 8 if "U2L" in STAGE else -6), (W + 23 if "J4" in STAGE else W + 6), -8, 48.5  # outline grows as modules are added
holes = []

b = pcbnew.BOARD()
nets = {}
def net(n):
    if n not in nets:
        ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni
    return nets[n]
def netname(n): return {"IO%s" % k: "GPIO%s" % k for k in range(40)}.get(n, n)

LABELS = {"U1L": ["EN", "VP", "VN", "D34", "D35", "D32", "D33", "D25", "D26", "D27", "D14", "D12", "D13", "GND", "VIN"],
          "U1R": ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5", "TX2", "RX2", "D4", "D2", "D15", "GND", "3V3"],
          "U2L": ["EEP", "OUT1", "OUT2", "OUT3", "OUT4", "ULT"], "U2R": ["IN4", "IN3", "GND", "VCC", "IN2", "IN1"],
          "J4": ["GND", "VCC", "SCL", "SDA"], "J3": ["VCC", "TRIG", "ECHO", "GND"], "J12": ["OUT1"], "J13": ["OUT2"], "J14": ["OUT3"], "J15": ["OUT4"], "J2": ["GND", "VCC", "SIG"], "J5": ["VCC", "TRIG", "ECHO", "GND"], "J7": ["VCC", "TRIG", "ECHO", "GND"], "J8": ["+"], "J9": ["+"], "J10": ["-"], "J11": ["-"]}
pads = []  # dict(net, x, y, r)
for ref, val, lib, x, y, rot, pn in parts:
    d, name = lib.split("/")
    f = pcbnew.FootprintLoad(FP + d, name)
    f.SetReference(ref); f.SetValue(val)
    if ref in ("J8", "J9", "J10", "J11", "J12", "J13", "J14", "J15"): f.Reference().SetVisible(False); f.Value().SetVisible(False)
    if ref in ("J2", "J3", "J5", "J7"):  # plain solder holes: no holder outline, round pads, no ref text
        for g in list(f.GraphicalItems()): f.Remove(g)
        for p in f.Pads(): p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        f.Models().clear()
        f.Reference().SetVisible(False); f.Value().SetVisible(False)
    if ref == "TIE1": f.Reference().SetVisible(False); f.Value().SetVisible(False)
    f.SetPosition(P(x, y))
    if rot: f.SetOrientationDegrees(rot)
    b.Add(f)
    fp_pads = sorted(f.Pads(), key=lambda p: int(p.GetNumber()))
    for p, n in zip(fp_pads, pn):
        n = netname(n)
        p.SetNet(net(n))
        # silkscreen pin name on the inside of the socket (away from the board edge)
        if ref == "TIE1": lab = None
        else: lab = LABELS.get(ref, pn)[int(p.GetNumber()) - 1]
        tx = pcbnew.PCB_TEXT(b); tx.SetText(lab or ""); tx.SetLayer(pcbnew.F_SilkS)
        tx.SetTextSize(VECTOR2I(mm(1.0), mm(1.0))); tx.SetTextThickness(mm(0.15))
        right = ref in ("U1L", "U2L", "J4", "J3", "J5", "J7", "J2", "J12", "J13")  # label sits to the right of these, left of U1R / U2R
        tx.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT if right else pcbnew.GR_TEXT_H_ALIGN_RIGHT)
        if ref in ("J8", "J9", "J10", "J11", "J12", "J13", "J14", "J15"):  # holes: label centred above the pad
            tx.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); tx.SetTextSize(VECTOR2I(mm(1.0 if ref in ("J12", "J13", "J14", "J15") else 1.6), mm(1.0 if ref in ("J12", "J13", "J14", "J15") else 1.6)))
            tx.SetPosition(VECTOR2I(p.GetPosition().x, p.GetPosition().y - mm(2.4)))
        else:
            tx.SetPosition(VECTOR2I(p.GetPosition().x + mm((3.5 if ref in ("J12", "J13") else 2.0) if right else (-3.5 if ref in ("J14", "J15") else -2.0)), p.GetPosition().y))
        if lab: b.Add(tx)
        sz = p.GetSize()
        pads.append(dict(net=n, x=ToMM(p.GetPosition().x), y=ToMM(p.GetPosition().y), r=(math.hypot(ToMM(sz.x), ToMM(sz.y)) / 2 if p.GetShape() == pcbnew.PAD_SHAPE_RECT else ToMM(max(sz.x, sz.y)) / 2) * 1.02,
                         rin=ToMM(min(sz.x, sz.y)) / 2))
# unconnected DevKit pins: unique nets would be noise; leave no-net but they still block
for x, y in holes:
    f = pcbnew.FootprintLoad(FP + "MountingHole.pretty", "MountingHole_3.2mm_M3")
    f.SetReference("H"); f.Reference().SetVisible(False); f.SetPosition(P(x, y)); b.Add(f)
    pads.append(dict(net="", x=x, y=y, r=3.0, rin=3.0))

if "U2L" in STAGE:  # DRV8833 module body 18 x 26 mm, centred on its pin block
    bx, by = -DRV_X - DRV_W / 2, DRV_Y + 5 * 2.54 / 2
    sb = pcbnew.PCB_SHAPE(b); sb.SetShape(pcbnew.SHAPE_T_RECT); sb.SetLayer(pcbnew.F_SilkS)
    sb.SetStart(P(bx - 9, by - 13)); sb.SetEnd(P(bx + 9, by + 13)); sb.SetWidth(mm(0.15)); b.Add(sb)
if "U1L" in STAGE:  # DevKit body 28 x 50 mm (datasheet); pin 1 row ends 4.5 mm from the antenna end, USB at the bottom
    sb = pcbnew.PCB_SHAPE(b); sb.SetShape(pcbnew.SHAPE_T_RECT); sb.SetLayer(pcbnew.F_SilkS)
    sb.SetStart(P(W / 2 - 14, -4.5)); sb.SetEnd(P(W / 2 + 14, 45.5)); sb.SetWidth(mm(0.15)); b.Add(sb)
    tx = pcbnew.PCB_TEXT(b); tx.SetText("USB"); tx.SetLayer(pcbnew.F_SilkS); tx.SetTextSize(VECTOR2I(mm(1.2), mm(1.2)))
    tx.SetPosition(P(W / 2, 43.5)); b.Add(tx)
for t, x, y in [("OLED", W + 10, -4), ("MAIN SONAR", W + 10, 14.5), ("BACK CLIFF", W + 10, 31.5), ("FRONT CLIFF", -12, -4), ("SPEAKER", -12, 13), ("MOTOR 1", -43, 5.3), ("MOTOR 2", -43, 38.3), ("MOTOR BUCK 5V IN", -29.5, 46.5), ("ESP BUCK 5V IN", -7.5, 46.5)]:
    tx = pcbnew.PCB_TEXT(b); tx.SetText(t); tx.SetLayer(pcbnew.F_SilkS); tx.SetTextSize(VECTOR2I(mm(1.0), mm(1.0)))
    tx.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER if t not in ("OLED", "MAIN SONAR", "BACK CLIFF", "FRONT CLIFF", "SPEAKER", "MOTOR 1", "MOTOR 2") else pcbnew.GR_TEXT_H_ALIGN_LEFT); tx.SetPosition(P(x, y)); b.Add(tx)
for t, x, y, h in [("IKRU(v1)", -32, 0, 2.4), ("by potatoes", -32, 3.8, 1.5)]:  # logo
    tx = pcbnew.PCB_TEXT(b); tx.SetText(t); tx.SetLayer(pcbnew.F_SilkS); tx.SetTextSize(VECTOR2I(mm(h), mm(h))); tx.SetTextThickness(mm(h / 7))
    tx.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT); tx.SetPosition(P(x, y)); b.Add(tx)
# board outline
r = pcbnew.PCB_SHAPE(b); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetLayer(pcbnew.Edge_Cuts)
r.SetStart(P(X0, Y0)); r.SetEnd(P(X1, Y1)); r.SetWidth(mm(0.1)); b.Add(r)

# ---------------- router ----------------
NX, NY = int((X1 - X0) / G) + 1, int((Y1 - Y0) / G) + 1
cx = lambda i: X0 + i * G
cy = lambda j: Y0 + j * G
obst = [[], []]  # per layer: (x, y, r, net)
for p in pads:
    for L in (0, 1): obst[L].append((p["x"], p["y"], p["r"], p["net"]))
tracks, vias = [], []

def blocked(net_, hw, L):
    s = set(); m = 0.7  # edge margin
    for i in range(NX):
        for j in range(NY):
            if cx(i) < X0 + m or cx(i) > X1 - m or cy(j) < Y0 + m or cy(j) > Y1 - m: s.add((i, j))
    for (x, y, rr, n) in obst[L]:
        if n == net_ and n != "": continue
        R = rr + hw + CLR
        for i in range(int((x - R - X0) / G), int((x + R - X0) / G) + 2):
            for j in range(int((y - R - Y0) / G), int((y + R - Y0) / G) + 2):
                if 0 <= i < NX and 0 <= j < NY and math.hypot(cx(i) - x, cy(j) - y) < R: s.add((i, j))
    return s

def near(p, hw):
    out = []
    R = p["r"]; Rin = p.get("rin", R)
    for i in range(int((p["x"] - R - X0) / G), int((p["x"] + R - X0) / G) + 2):
        for j in range(int((p["y"] - R - Y0) / G), int((p["y"] + R - Y0) / G) + 2):
            if math.hypot(cx(i) - p["x"], cy(j) - p["y"]) <= max(Rin - hw, 0.3): out.append((i, j))
    return out

def route(n, srcs, dst, hw, tree):
    blk = [blocked(n, hw, 0), blocked(n, hw, 1)]
    vblk = blocked(n, VIA_D / 2, 0) | blocked(n, VIA_D / 2, 1)
    start = {}
    for (i, j) in srcs:
        for L in (0, 1):
            if (i, j) not in blk[L]: start[(i, j, L)] = 0
    goal = {(i, j, L) for (i, j) in dst for L in (0, 1) if (i, j) not in blk[L]}
    dist = dict(start); prev = {}
    pq = [(0, k) for k in start]; heapq.heapify(pq)
    while pq:
        c, k = heapq.heappop(pq)
        if c > dist.get(k, 1e9): continue
        if k in goal:
            path = [k]
            while path[-1] in prev: path.append(prev[path[-1]])
            return path[::-1]
        i, j, L = k
        nb = [((i + 1, j, L), 1), ((i - 1, j, L), 1), ((i, j + 1, L), 1), ((i, j - 1, L), 1)]
        if (i, j) not in vblk: nb.append(((i, j, 1 - L), 10))
        for (ni, nj, nl), w in nb:
            if not (0 <= ni < NX and 0 <= nj < NY) or (ni, nj) in blk[nl]: continue
            nc = c + w + (0.3 if L == 1 else 0)
            if nc < dist.get((ni, nj, nl), 1e9):
                dist[(ni, nj, nl)] = nc; prev[(ni, nj, nl)] = k; heapq.heappush(pq, (nc, (ni, nj, nl)))
    return None

def seg(n, L, x1, y1, x2, y2, hw):
    if (x1, y1) == (x2, y2): return
    tracks.append((n, L, x1, y1, x2, y2, hw * 2))
    steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / 0.25))
    for s in range(steps + 1):
        obst[L].append((x1 + (x2 - x1) * s / steps, y1 + (y2 - y1) * s / steps, hw, n))

failed = []
order = sorted({p["net"] for p in pads if p["net"] not in ("", "GND") and sum(q["net"] == p["net"] for q in pads) > 1},
               key=lambda n: (-WIDTH.get(n, 0.25), n != "GPIO13", n))  # GPIO13 (EEP) is boxed in if routed late
for n in order:
    hw = WIDTH.get(n, 0.25) / 2
    mine = [p for p in pads if p["net"] == n]
    tree = set(); treepads = [mine[0]]
    cells0 = set(near(mine[0], hw)); tree |= cells0
    for p in mine[1:]:
        # nearest-first would be nicer; list order is fine for this board
        path = route(n, tree, near(p, hw), hw, tree)
        if not path: failed.append((n, p["x"], p["y"])); continue
        # stubs
        a, z = path[0], path[-1]
        for t in path: tree.add((t[0], t[1]))
        tree |= set(near(p, hw))
        # emit segments
        k = 0
        while k < len(path) - 1:
            i, j, L = path[k]; i2, j2, L2 = path[k + 1]
            if L != L2:
                vias.append((n, cx(i), cy(j)))
                for LL in (0, 1): obst[LL].append((cx(i), cy(j), VIA_D / 2, n))
                k += 1; continue
            m = k + 1
            while m + 1 < len(path) and path[m + 1][2] == L and (path[m + 1][0] - path[m][0], path[m + 1][1] - path[m][1]) == (i2 - i, j2 - j): m += 1
            seg(n, L, cx(i), cy(j), cx(path[m][0]), cy(path[m][1]), hw)
            k = m
        # pad stubs (start belongs to tree: connect to nearest pad of this net)
        for cell, L in ((path[0], path[0][2]), (path[-1], path[-1][2])):
            c = (cx(cell[0]), cy(cell[1]))
            q = min(mine, key=lambda pp: math.hypot(pp["x"] - c[0], pp["y"] - c[1]))
            if math.hypot(q["x"] - c[0], q["y"] - c[1]) <= q["r"] + 0.1:
                seg(n, L, q["x"], q["y"], c[0], c[1], hw)

for (n, L, x1, y1, x2, y2, w) in tracks:
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(x1, y1)); t.SetEnd(P(x2, y2)); t.SetWidth(mm(w))
    t.SetLayer(pcbnew.F_Cu if L == 0 else pcbnew.B_Cu); t.SetNet(net(n)); b.Add(t)
for (n, x, y) in vias:
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(net(n)); b.Add(v)

# GND pours both sides
for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b); z.SetLayer(lay); z.SetNet(net("GND"))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetMinThickness(mm(0.25)); z.SetLocalClearance(mm(CLR))
    ol = z.Outline(); ol.NewOutline()
    for (x, y) in ((X0 + .5, Y0 + .5), (X1 - .5, Y0 + .5), (X1 - .5, Y1 - .5), (X0 + .5, Y1 - .5)): ol.Append(mm(x), mm(y))
    b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(OUT)
print("tracks", len(tracks), "vias", len(vias), "FAILED", failed)
