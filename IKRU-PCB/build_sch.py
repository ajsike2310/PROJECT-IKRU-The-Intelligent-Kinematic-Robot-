"""Generate IKRU-PCB.kicad_sch (stage 1: schematic only). Pins from firmware/controller/controller.ino.
Run: "C:/Program Files/KiCad/10.0/bin/python.exe" build_sch.py
Layout: every wired pair sits on the same sheet row, so wires are straight lines.
Symbol pin sides/rows are schematic-only; the PCB script has its own pin table."""
import os, uuid
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "IKRU-PCB.kicad_sch")
ROOT = "e0201bf7-360b-425a-9232-ac7b36edfadd"
u = lambda: str(uuid.uuid4())
FONT = "(effects (font (size 1.27 1.27)))"
HDR = "Connector_PinHeader_2.54mm:PinHeader_1x%02d_P2.54mm_Vertical"
TB = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
GRID = 2.54
Y0 = 63.5  # sheet y of row 0 for the DevKit / DRV8833 / sonar rows
row = lambda k: round(Y0 + k * GRID, 2)

# pin = (name, net label or None, row). Left pins at -17.78, right pins at +17.78.
SYM = {
    "DevKit": ([("5V", None, 0), ("GND", None, 1), ("GPIO26", None, 2), ("GPIO27", None, 3), ("GPIO14", None, 4), ("GPIO12", None, 5), ("GPIO13", None, 6)],
               [("3V3", "+3V3", 0), ("GND", "GND", 1), ("GPIO23", None, 3), ("GPIO34", None, 4), ("GPIO32", None, 12), ("GPIO33", None, 13),
                ("GPIO18", None, 21), ("GPIO19", None, 22), ("GPIO22", None, 31), ("GPIO21", None, 32), ("GPIO25", None, 40), ("GPIO15", None, 48)],
               "", "ESP32-DevKitC (WROOM-32E), used pins only"),
    "DRV8833": ([("VM", None, 0), ("GND", None, 1), ("OUT1", None, 8), ("OUT2", None, 9), ("OUT3", None, 15), ("OUT4", None, 16)],
                [("GND", None, 1), ("IN1", None, 2), ("IN2", None, 3), ("IN3", None, 4), ("IN4", None, 5), ("EEP", None, 6)], HDR % 7, "DRV8833 module; EEP=nSLEEP, ULT unused"),
    "OLED": ([("GND", None, 0), ("VCC", None, 1), ("SCL", None, 2), ("SDA", None, 3)], [], HDR % 4, "SSD1306 0.96in I2C 0x3C"),
    "Sonar": ([("VCC", None, 0), ("TRIG", None, 1), ("ECHO", None, 2), ("GND", None, 3)], [], HDR % 4, "HC-SR04P, 3.3 V"),
    "Servo": ([("GND", None, 0), ("5V", None, 1), ("SIG", None, 2)], [], HDR % 3, "Forklift servo, 50 Hz PWM"),
    "Speaker": ([("GND", None, 0), ("VCC", None, 1), ("SIG", None, 2)], [], HDR % 3, "SmartElex digital speaker"),
    "Motor": ([], [("A", None, 0), ("B", None, 1)], "", "N20 / TT gear motor"),
    "BATT_9V": ([("+9V", "+9V", 0), ("GND", "GND", 1)], [], TB, "9 V battery pack"),
    "LM2596S_ESP": ([("IN+", "+9V", 0), ("IN-", "GND", 1)], [("OUT+", "+5V", 0), ("OUT-", "GND", 1)], HDR % 4, "LM2596S 9V to 5V: ESP32 + ESP32-CAM"),
    "LM2596S_MOTOR": ([("IN+", "+9V", 0), ("IN-", "GND", 1)], [("OUT+", "VM", 0), ("OUT-", "GND", 1)], HDR % 4, "LM2596S 9V to 5V: motor driver only"),
    "ESP32_CAM": ([("IO4", None, 0), ("IO2", None, 1), ("IO14", None, 2), ("IO15", None, 3), ("IO13", None, 4), ("IO12", None, 5), ("5V", None, 7), ("GND", None, 8)],
                  [("3V3", None, 0), ("IO16", None, 1), ("IO0", None, 2), ("GND", None, 3), ("VCC_5V", None, 4), ("U0R", None, 5), ("U0T", None, 6), ("GND", None, 7)],
                  "", "AI-Thinker ESP32-CAM (head), power only; its 3V3 pin is an output"),
}
# (symbol, ref, x, y, title); x multiples of 2.54
PLACE = [
    ("BATT_9V", "J1", 40.64, row(-8), "Battery"),
    ("LM2596S_ESP", "PS1", 121.92, row(-8), "Power (logic)"),
    ("ESP32_CAM", "U9", 261.62, row(-15), "Head controller"),
    ("LM2596S_MOTOR", "PS2", 40.64, row(0), "Power (motors)"),
    ("DRV8833", "U2", 121.92, row(0), "Motor driver"),
    ("Motor", "M1", 40.64, row(8), "Left motor"), ("Motor", "M2", 40.64, row(15), "Right motor"),
    ("DevKit", "U1", 200.66, row(0), "Body controller"),
    ("Sonar", "U4", 330.2, row(2), "Ultrasonic (main)"), ("Sonar", "U5", 330.2, row(11), "Cliff sonar (front)"), ("Sonar", "U6", 330.2, row(20), "Cliff sonar (back)"),
    ("OLED", "U3", 330.2, row(29), "Display"), ("Speaker", "U8", 330.2, row(38), "Audio"), ("Servo", "U7", 330.2, row(46), "Forklift"),
]

def lib(name):
    L, R, fp, _ = SYM[name]
    mx = max([p[2] for p in L + R] + [0])
    s = []
    for side, pins, x, ang in (("L", L, -17.78, 0), ("R", R, 17.78, 180)):
        for i, (pn, _, rw) in enumerate(pins):
            s.append(f'(pin passive line (at {x} {-rw*GRID:.2f} {ang}) (length 5.08) (name "{pn}" {FONT}) (number "{side}{i+1}" {FONT}))')
    return (f'(symbol "IKRU:{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)'
            f'(property "Reference" "U" (at 0 4.5 0) {FONT}) (property "Value" "{name}" (at 0 -{mx*GRID+4.5:.2f} 0) {FONT})'
            f'(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))'
            f'(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))'
            f'(symbol "{name}_0_1" (rectangle (start -12.7 2.54) (end 12.7 {-(mx*GRID+2.54):.2f}) (stroke (width 0.254) (type default)) (fill (type background))))'
            f'(symbol "{name}_1_1" {" ".join(s)}) (embedded_fonts no))')

POS = {}
out = []
for sym, ref, x, y, title in PLACE:
    L, R, fp, note = SYM[sym]
    mx = max([p[2] for p in L + R] + [0])
    pins = " ".join(f'(pin "{sd}{i+1}" (uuid "{u()}"))' for sd, ps in (("L", L), ("R", R)) for i in range(len(ps)))
    out.append(f'(symbol (lib_id "IKRU:{sym}") (at {x} {y} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{u()}")'
               f' (property "Reference" "{ref}" (at {x} {y-4.5} 0) {FONT}) (property "Value" "{sym}" (at {x} {y+mx*GRID+5:.2f} 0) {FONT})'
               f' (property "Footprint" "{fp}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes))) (property "Datasheet" "" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))'
               f' {pins} (instances (project "IKRU-PCB" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
    out.append(f'(text "{title}: {note}" (at {x-12.7} {y-7.5} 0) (effects (font (size 1.5 1.5) bold) (justify left bottom)) (uuid "{u()}"))')
    for side, pins, dx, ang, j in (("L", L, -17.78, 180, "right"), ("R", R, 17.78, 0, "left")):
        for pn, netn, rw in pins:
            POS[(ref, side, pn)] = (round(x + dx, 2), round(y + rw * GRID, 2))
            if netn:
                out.append(f'(label "{netn}" (at {round(x+dx,2)} {round(y+rw*GRID,2)} {ang}) (effects (font (size 1.27 1.27)) (justify {j} bottom)) (uuid "{u()}"))')

def W(p, q):
    if p != q: out.append(f'(wire (pts (xy {p[0]} {p[1]}) (xy {q[0]} {q[1]})) (stroke (width 0) (type default)) (uuid "{u()}"))')
def J(p): out.append(f'(junction (at {p[0]} {p[1]}) (diameter 0) (color 0 0 0 0) (uuid "{u()}"))')
def poly(pts):
    for a, b in zip(pts, pts[1:]): W(a, b)
def vbus(x, ys):  # vertical wire at x through all ys, junction at each interior point
    ys = sorted(set(round(v, 2) for v in ys))
    for a, b in zip(ys, ys[1:]): W((x, a), (x, b))
    for v in ys[1:-1]: J((x, v))
P = lambda ref, side, n: POS[(ref, side, n)]

# DevKit <-> DRV8833 (same rows, straight)
for a, b in (("GPIO26", "IN1"), ("GPIO27", "IN2"), ("GPIO14", "IN3"), ("GPIO12", "IN4"), ("GPIO13", "EEP"), ("GND", "GND")):
    W(P("U2", "R", b), P("U1", "L", a))
# motor converter -> DRV8833; motors -> DRV8833 outputs
W(P("PS2", "R", "OUT+"), P("U2", "L", "VM")); W(P("PS2", "R", "OUT-"), P("U2", "L", "GND"))
for m, (a, b) in (("M1", ("OUT1", "OUT2")), ("M2", ("OUT3", "OUT4"))):
    W(P(m, "R", "A"), P("U2", "L", a)); W(P(m, "R", "B"), P("U2", "L", b))
# logic converter -> ESP32-CAM (straight) with branches down to the DevKit
x5, xg = 160.02, 157.48
p5, pg, c5, cg = P("PS1", "R", "OUT+"), P("PS1", "R", "OUT-"), P("U9", "L", "5V"), P("U9", "L", "GND")
W(p5, (x5, p5[1])); W((x5, p5[1]), c5); J((x5, p5[1]))
W(pg, (xg, pg[1])); W((xg, pg[1]), cg); J((xg, pg[1]))
d5, dg = P("U1", "L", "5V"), P("U1", "L", "GND")
poly([(x5, p5[1]), (x5, d5[1]), d5]); poly([(xg, pg[1]), (xg, dg[1]), dg])
# DRV GND wire passes (xg, dg[1]) on its way to the DevKit GND pin; split it there for a clean junction
W((xg, dg[1]), (xg, dg[1])); J((xg, dg[1]))
# ultrasonics: TRIG/ECHO straight, 3V3 and GND on short buses
W(P("U1", "R", "GPIO22"), P("U3", "L", "SCL")); W(P("U1", "R", "GPIO21"), P("U3", "L", "SDA")); W(P("U1", "R", "GPIO25"), P("U8", "L", "SIG"))
W(P("U1", "R", "GPIO15"), P("U7", "L", "SIG"))  # servo GND / 5V left as bare holes on purpose
son = {"U4": ("GPIO23", "GPIO34"), "U5": ("GPIO32", "GPIO33"), "U6": ("GPIO18", "GPIO19")}
pw = ["U4", "U5", "U6", "U3", "U8"]  # modules on the shared 3V3 / GND buses
for r, (t, e) in son.items():
    W(P("U1", "R", t), P(r, "L", "TRIG")); W(P("U1", "R", e), P(r, "L", "ECHO"))
v3, vg = 287.02, 284.48
a3, ag = P("U1", "R", "3V3"), P("U1", "R", "GND")
W(a3, (v3, a3[1])); vbus(v3, [a3[1]] + [P(r, "L", "VCC")[1] for r in pw])
W(ag, (vg, ag[1])); vbus(vg, [ag[1]] + [P(r, "L", "GND")[1] for r in pw])
for r in pw:
    W((v3, P(r, "L", "VCC")[1]), P(r, "L", "VCC")); W((vg, P(r, "L", "GND")[1]), P(r, "L", "GND"))

doc = (f'(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") (uuid {ROOT}) (paper "A3")'
       f'(title_block (title "IKRU body carrier board") (comment 1 "Pins from firmware/controller/controller.ino"))'
       f'(lib_symbols {" ".join(lib(n) for n in SYM)}) {" ".join(out)}'
       f'(sheet_instances (path "/" (page "1"))) (embedded_fonts no))')
open(OUT, "w").write(doc)
print("wrote", OUT, len(doc))
