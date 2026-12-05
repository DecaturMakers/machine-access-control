"""Generate the mock-up SVG drawings for docs/hardware_v2_design.md.

Usage: python3 docs/images/hardware_v2/mockups.py docs/images/hardware_v2

Author: Jason Antman, 2026. Mock-ups only: dimensions are placeholders.
"""

from __future__ import annotations

import sys
from pathlib import Path

FONT = "font-family='DejaVu Sans,Arial,Helvetica,sans-serif'"


class Svg:
    """Minimal SVG builder working in millimetres at a fixed scale."""

    def __init__(self, w_mm: float, h_mm: float, scale: float, title: str) -> None:
        self.s = scale
        self.w = w_mm * scale
        self.h = h_mm * scale
        self.ox = 0.0
        self.oy = 0.0
        self.mirror_w: float | None = None
        self.parts: list[str] = [
            f"<svg xmlns='http://www.w3.org/2000/svg' width='{self.w:.0f}' "
            f"height='{self.h:.0f}' viewBox='0 0 {self.w:.0f} {self.h:.0f}'>",
            f"<title>{title}</title>",
            "<defs><pattern id='hatch' width='8' height='8' "
            "patternUnits='userSpaceOnUse' patternTransform='rotate(45)'>"
            "<line x1='0' y1='0' x2='0' y2='8' stroke='#d98200' stroke-width='1.5'/>"
            "</pattern>"
            "<pattern id='solid' width='6' height='6' patternUnits='userSpaceOnUse' "
            "patternTransform='rotate(45)'><line x1='0' y1='0' x2='0' y2='6' "
            "stroke='#777' stroke-width='1.2'/></pattern></defs>",
            f"<rect width='{self.w:.0f}' height='{self.h:.0f}' fill='#ffffff'/>",
        ]

    def origin(self, ox: float, oy: float, mirror_w: float | None = None) -> None:
        self.ox, self.oy, self.mirror_w = ox, oy, mirror_w

    def _x(self, x: float, w: float = 0.0) -> float:
        if self.mirror_w is not None:
            x = self.mirror_w - x - w
        return (self.ox + x) * self.s

    def _y(self, y: float) -> float:
        return (self.oy + y) * self.s

    def rect(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: str = "none",
        stroke: str = "#222",
        sw: float = 1.5,
        dash: str = "",
        r: float = 0.0,
        op: float = 1.0,
    ) -> None:
        d = f" stroke-dasharray='{dash}'" if dash else ""
        self.parts.append(
            f"<rect x='{self._x(x, w):.1f}' y='{self._y(y):.1f}' "
            f"width='{w * self.s:.1f}' height='{h * self.s:.1f}' rx='{r * self.s:.1f}' "
            f"fill='{fill}' fill-opacity='{op}' stroke='{stroke}' stroke-width='{sw}'{d}/>"
        )

    def circle(
        self,
        x: float,
        y: float,
        r: float,
        fill: str = "none",
        stroke: str = "#222",
        sw: float = 1.5,
        dash: str = "",
    ) -> None:
        d = f" stroke-dasharray='{dash}'" if dash else ""
        self.parts.append(
            f"<circle cx='{self._x(x):.1f}' cy='{self._y(y):.1f}' r='{r * self.s:.1f}' "
            f"fill='{fill}' stroke='{stroke}' stroke-width='{sw}'{d}/>"
        )

    def poly(
        self,
        pts: list[tuple[float, float]],
        fill: str = "none",
        stroke: str = "#222",
        sw: float = 1.5,
        dash: str = "",
    ) -> None:
        d = f" stroke-dasharray='{dash}'" if dash else ""
        p = " ".join(f"{self._x(x):.1f},{self._y(y):.1f}" for x, y in pts)
        self.parts.append(
            f"<polygon points='{p}' fill='{fill}' stroke='{stroke}' stroke-width='{sw}'{d}/>"
        )

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        stroke: str = "#222",
        sw: float = 1.0,
        dash: str = "",
    ) -> None:
        d = f" stroke-dasharray='{dash}'" if dash else ""
        self.parts.append(
            f"<line x1='{self._x(x1):.1f}' y1='{self._y(y1):.1f}' x2='{self._x(x2):.1f}' "
            f"y2='{self._y(y2):.1f}' stroke='{stroke}' stroke-width='{sw}'{d}/>"
        )

    def text(
        self,
        x: float,
        y: float,
        s: str,
        size: int = 12,
        anchor: str = "middle",
        fill: str = "#111",
        bold: bool = False,
        rot: float = 0.0,
    ) -> None:
        w = " font-weight='bold'" if bold else ""
        px, py = self._x(x), self._y(y)
        t = f" transform='rotate({rot} {px:.1f} {py:.1f})'" if rot else ""
        self.parts.append(
            f"<text x='{px:.1f}' y='{py:.1f}' {FONT} font-size='{size}' "
            f"text-anchor='{anchor}' fill='{fill}'{w}{t}>{s}</text>"
        )

    def label(
        self,
        x: float,
        y: float,
        lines: list[str],
        size: int = 11,
        anchor: str = "middle",
        fill: str = "#111",
    ) -> None:
        lh = (size + 3) / self.s
        y0 = y - lh * (len(lines) - 1) / 2
        for i, ln in enumerate(lines):
            self.text(x, y0 + i * lh + size / self.s / 3, ln, size, anchor, fill)

    def leader(self, x1: float, y1: float, x2: float, y2: float) -> None:
        self.line(x1, y1, x2, y2, stroke="#555", sw=0.8)
        self.circle(x2, y2, 0.5, fill="#555", stroke="#555", sw=0.5)

    def save(self, path: Path) -> None:
        path.write_text("\n".join(self.parts + ["</svg>"]) + "\n")


BW, BH = 150.0, 90.0  # board, mm
NOTCH_X, NOTCH_Y = 122.0, 32.0  # button notch: x >= NOTCH_X, y <= NOTCH_Y
HOLES = [(4, 4), (92, 4), (146, 37), (4, 86), (76, 86), (146, 86)]
BOARD = [(0, 0), (NOTCH_X, 0), (NOTCH_X, NOTCH_Y), (BW, NOTCH_Y), (BW, BH), (0, BH)]
NOTE = "Mock-up for discussion. Not to scale for manufacture; all dimensions are placeholders."


def faceplate(out: Path) -> None:
    fw, fh = 170.0, 114.0
    g = Svg(fw + 20, fh + 34, 5, "V2 control box: faceplate, front view (mock-up)")
    g.text(
        g.w / g.s / 2, 6, "Faceplate, front view (what the user sees)", 15, bold=True
    )
    g.origin(10, 12)
    g.rect(0, 0, fw, fh, fill="#eef0f2", r=5, sw=2)
    bx, by = 10.0, 8.0
    g.origin(10 + bx, 12 + by)
    g.poly(BOARD, stroke="#2e6b3e", sw=1.5, dash="8 5")
    g.text(
        BW - 2,
        BH - 2,
        "board outline behind faceplate (150 x 90)",
        10,
        "end",
        "#2e6b3e",
    )
    # LCD window
    g.rect(15.75, 16, 64.5, 16, fill="#bfe3a8", sw=1.5)
    g.label(48, 24, ["16x2 LCD window", "64.5 x 16"], 11)
    # status LED
    g.circle(104, 16, 4, fill="#ffd54a")
    g.label(104, 6.5, ["status LED", "5 or 8 mm"], 10)
    # reset hole
    g.circle(104, 34, 1.0, fill="#222")
    g.circle(104, 34, 2.5, dash="3 2", sw=1)
    g.text(104, 41, "RESET", 10, bold=True)
    g.label(104, 46.5, ["2 mm hole, plugged"], 9)
    # oops button
    g.circle(136, 16, 12, fill="#ffffff", sw=1.2, dash="4 3")
    g.circle(136, 16, 8, fill="#d9534f")
    g.text(136, 17.3, "OOPS", 10, fill="#fff", bold=True)
    g.label(136, 38.5, ["16 mm button", "with flip cover"], 10)
    # card pocket
    g.rect(-3, 38, 92, 58, fill="#cfe4f7", op=0.45, stroke="#1f5f99", sw=1.8, r=2)
    g.rect(0, 40, 85.6, 54, stroke="#1f5f99", sw=1, dash="6 4", r=3)
    g.rect(14, 51, 58, 32, fill="url(#hatch)", stroke="#d98200", sw=1, op=0.6)
    g.label(
        43,
        62,
        ["card / fob pocket on the outside", "(CR80 card 85.6 x 54 shown dashed)"],
        11,
    )
    g.label(43, 75, ["reader antenna behind this area"], 10, fill="#8a5300")
    # faceplate screws
    g.origin(10, 12)
    for x, y in [(5, 5), (fw - 5, 5), (5, fh - 5), (fw - 5, fh - 5)]:
        g.circle(x, y, 1.8, fill="#999")
    g.text(
        fw / 2,
        fh + 5,
        "faceplate about 170 x 114 mm; gasket to the housing; "
        "M12 socket is in the housing's bottom wall, not on the faceplate",
        11,
    )
    g.text(fw / 2, fh + 11, NOTE, 10, fill="#666")
    g.save(out)


def board(out: Path) -> None:
    gap = 14.0
    g = Svg(
        BW * 2 + gap + 20, BH + 46, 5, "V2 board: front and back placement (mock-up)"
    )

    def outline(ox: float, mirror: bool, title: str) -> None:
        g.origin(ox, 14, BW if mirror else None)
        g.poly(BOARD, fill="#dcefdc", stroke="#2e6b3e", sw=2)
        for x, y in HOLES:
            g.circle(x, y, 1.6, fill="#fff", stroke="#2e6b3e")
        g.text(BW / 2, -4, title, 14, bold=True)
        g.label(
            136, 16, ["notch: Oops", "button body", "passes through"], 10, fill="#555"
        )

    # ---- front face
    outline(10, False, "Front face (towards the faceplate): through-hole parts only")
    g.rect(8, 6, 80, 36, fill="#9fc79a")
    g.rect(15.75, 16, 64.5, 16, fill="#bfe3a8", sw=1)
    g.label(48, 24, ["bare 16x2 LCD module", "80 x 36, on standoffs"], 11)
    g.rect(10, 7.2, 40.6, 2.6, fill="#333")
    g.text(70, 10.5, "16-pin header", 9)
    g.circle(104, 16, 4, fill="#ffd54a")
    g.label(104, 8, ["addressable", "LED"], 10)
    g.rect(101, 31, 6, 6, fill="#888")
    g.label(104, 42, ["reset switch", "6 x 6, 7 mm tall"], 10)
    g.rect(8, 48, 70, 38, fill="url(#hatch)", stroke="#d98200", sw=1.2, op=0.5)
    g.rect(14, 51, 58, 32, stroke="#8a5300", sw=1.5, dash="7 4", r=3)
    g.rect(29.75, 54.5, 26.5, 25, fill="#f5f5f5", sw=1.5)
    g.label(43, 67, ["ID-12LA", "socket (B)"], 10)
    g.text(
        43,
        85,
        "reader zone: no copper pour; PCB antenna coil for option C (dashed)",
        9,
        fill="#8a5300",
    )
    g.rect(120, 46, 27.5, 18, stroke="#777", dash="4 3", sw=1)
    g.label(133.5, 55, ["ESP32 module", "(on back)"], 9, fill="#666")
    g.rect(84, 80, 32, 8, stroke="#777", dash="4 3", sw=1)
    g.text(100, 77.5, "terminal (on back)", 9, fill="#666")

    # ---- back face (mirrored)
    outline(
        10 + BW + gap,
        True,
        "Back face (mirrored view): all SMT parts, connectors, relay",
    )
    g.rect(8, 48, 70, 38, fill="url(#hatch)", stroke="#d98200", sw=1.2, op=0.35)
    g.label(
        43,
        60,
        ["reader zone keep-out", "(no parts, no copper pour)"],
        10,
        fill="#8a5300",
    )
    g.rect(120, 46, 27.5, 18, fill="#c9c9c9")
    g.rect(141.5, 46, 6, 18, fill="#f0c36d", sw=1)
    g.label(130.5, 55, ["ESP32-WROOM", "-32E / -32UE"], 10)
    g.text(144.5, 67.5, "antenna at edge", 9)
    g.rect(141, 70, 9, 9, fill="#bbb")
    g.text(136.5, 75.5, "USB-C", 10, "start")
    g.rect(128, 80, 5, 5, fill="#888")
    g.text(124, 83.6, "BOOT", 9, "start")
    g.rect(92, 52, 24, 14, fill="#e6e6e6", sw=1)
    g.label(104, 59, ["regulators, USB-UART,", "protection (SMT)"], 9)
    g.rect(96, 69, 12.5, 7.5, fill="#f7e2a0")
    g.text(102.25, 73.8, "K1 relay", 9)
    g.rect(84, 80, 32, 8, fill="#7fb37f")
    g.text(100, 85.2, "J5: 8-pos terminal (M12 leads)", 9)
    g.rect(108, 38, 12, 6, fill="#fff")
    g.text(114, 36.5, "J2 button", 9)
    g.rect(92, 44, 10, 6, fill="#fff")
    g.text(97, 42.6, "J3 ext. LED", 9)
    g.rect(80, 50, 10, 6, fill="#fff")
    g.text(85, 59.5, "J4 Wiegand (A)", 9)
    g.rect(80, 64, 10, 12, fill="#e6e6e6", sw=1, dash="4 3")
    g.label(85, 70, ["EM4095", "(C)"], 9)
    g.rect(30, 20, 12, 8, fill="#e6e6e6", sw=1)
    g.text(36, 33, "PCF8574 (LCD I2C)", 9)
    g.rect(52, 6, 16, 4, fill="#333")
    g.text(60, 14.5, "debug header", 9)

    g.origin(0, 14)
    w = BW * 2 + gap + 20
    g.text(
        w / 2,
        BH + 9,
        "Board about 150 x 90 mm, 6 x M3 holes. A, B, C = RFID reader options; "
        "only one is fitted, all three share the reader zone.",
        11,
    )
    g.text(
        w / 2,
        BH + 15,
        "Dev-board variant (MCU option 2): the ESP32 module, USB-C, USB-UART and "
        "BOOT are replaced by two 19-pin sockets (about 55 x 28 mm) on the back.",
        11,
    )
    g.text(w / 2, BH + 22, NOTE, 10, fill="#666")
    g.save(out)


def section(out: Path) -> None:
    # x = depth (front of unit on the left), y = height
    g = Svg(150, 148, 6, "V2 control box: side section (mock-up)")
    g.text(
        75,
        6,
        "Side section through the control box (front of the box on the left)",
        15,
        bold=True,
    )
    x0, y0 = 46.0, 14.0
    g.origin(x0, y0)
    fp, gapf, pcb, back, cover = 3.0, 10.0, 1.6, 22.0, 3.0
    hh = 104.0  # housing inner height
    xb = fp + gapf  # board front face
    xr = xb + pcb + back  # inner back wall
    # housing shell
    g.rect(0, -3, xr + cover, 3, fill="url(#solid)", sw=1.2)
    g.rect(0, hh, xr + cover, 3, fill="url(#solid)", sw=1.2)
    g.rect(xr, 0, cover, hh, fill="url(#solid)", sw=1.2)
    # faceplate with openings
    for a, b in [(0, 12), (28, 39.2), (40.8, hh)]:
        g.rect(0, a, fp, b - a, fill="#bcd3ea", sw=1.2)
    g.rect(0, 12, fp, 16, fill="#e9f6e2", sw=0.8)  # LCD window
    # board
    by0 = 7.0
    g.rect(xb, by0, pcb, 90, fill="#2e8b57", sw=1)
    # LCD: bezel on front
    g.rect(xb - 8.4, by0 + 6, 8.4, 36, fill="#9fc79a", sw=1)
    g.rect(fp, by0 + 6, gapf - 8.4 - 0.0, 36, fill="#cfe8c6", sw=0.8)
    # reset switch + guide tube + plug
    ry = 40.0
    g.rect(xb - 7, ry - 3, 4, 6, fill="#888", sw=1)
    g.rect(xb - 3.5 - 3.5, ry - 1, 3.5, 2, fill="#555", sw=0.6)  # actuator
    g.rect(xb - 3.6, ry - 3, 3.6, 6, fill="#aaa", sw=1)
    g.rect(fp, ry - 2.2, 2.6, 1.4, fill="#bcd3ea", sw=0.8)
    g.rect(fp, ry + 0.8, 2.6, 1.4, fill="#bcd3ea", sw=0.8)
    g.rect(-1.2, ry - 1.5, 2.2, 3, fill="#222", sw=0.6, r=0.5)  # plug
    # reader module on front, lower
    g.rect(xb - 7, by0 + 54, 7, 26, fill="#f5f5f5", sw=1)
    # card pocket on the outside
    g.rect(-6, by0 + 40, 6, 56, fill="#cfe4f7", op=0.6, stroke="#1f5f99", sw=1.2)
    g.rect(-3.4, by0 + 42, 0.8, 52, fill="#1f5f99", stroke="#1f5f99", sw=0.5)
    # back parts
    g.rect(xb + pcb, by0 + 50, 3.2, 18, fill="#c9c9c9", sw=1)  # esp32
    g.rect(xb + pcb, by0 + 70, 10, 7.5, fill="#f7e2a0", sw=1)  # relay
    g.rect(xb + pcb, by0 + 80, 16, 8, fill="#7fb37f", sw=1)  # terminal
    # oops button (beyond the section plane): body through the notch
    g.rect(-9, 2.5, 9, 13, stroke="#b33", sw=1, dash="4 3", r=1)
    g.rect(0, 5, 28, 8, stroke="#b33", sw=1, dash="4 3")
    # M12 in bottom wall with leads
    mx = xb + pcb + 12
    g.rect(mx - 6, hh - 12, 12, 12, fill="#b9b9b9", sw=1)
    g.rect(mx - 8, hh + 3, 16, 12, fill="#8f8f8f", sw=1)
    g.line(mx, hh - 12, xb + pcb + 14, by0 + 88, stroke="#b36b00", sw=2)

    # labels left
    def left(y: float, lines: list[str], tx: float, ty: float) -> None:
        g.label(-12, y, lines, 11, "end")
        g.leader(-11, y, tx, ty)

    left(
        1,
        [
            "Oops button (dashed, beyond",
            "this section): 16 mm, body",
            "about 30 mm deep",
        ],
        -9,
        6,
    )
    left(20, ["LCD window in faceplate"], 1.5, 20)
    left(
        40,
        [
            "RESET: 2 mm hole with plug,",
            "printed guide tube,",
            "switch top about 5 mm in",
        ],
        -1.2,
        40,
    )
    left(66, ["card / fob pocket", "on the outside"], -6, by0 + 60)
    left(86, ["card held flat against", "the faceplate"], -3, by0 + 80)

    # labels right
    def right(y: float, lines: list[str], tx: float, ty: float) -> None:
        g.label(xr + cover + 6, y, lines, 11, "start")
        g.leader(xr + cover + 5, y, tx, ty)

    right(8, ["faceplate, about 3 mm", "(non-metallic)"], fp - 1, 6)
    right(
        26,
        ["LCD module sets the", "faceplate-to-board gap:", "about 10 mm"],
        xb - 4,
        by0 + 20,
    )
    right(50, ["PCB 1.6 mm, on standoffs", "from the faceplate"], xb + 0.8, by0 + 46)
    right(
        68,
        ["RFID reader (module or PCB", "antenna), under the pocket"],
        xb - 3.5,
        by0 + 66,
    )
    right(
        82,
        ["back side: ESP32, relay,", "terminal; 22 mm clear"],
        xb + pcb + 8,
        by0 + 74,
    )
    right(
        100, ["M12 socket in the bottom", "wall, leads to the terminal"], mx + 6, hh - 6
    )

    # depth dimension
    g.line(0, hh + 20, xr + cover, hh + 20, stroke="#555", sw=0.8)
    for x in (0, xr + cover):
        g.line(x, hh + 18, x, hh + 22, stroke="#555", sw=0.8)
    g.text((xr + cover) / 2, hh + 19, "about 40 mm deep", 10, fill="#555")
    g.origin(0, 0)
    g.text(75, 145, NOTE, 10, fill="#666")
    g.save(out)


def main() -> None:
    d = Path(sys.argv[1])
    d.mkdir(parents=True, exist_ok=True)
    faceplate(d / "faceplate-front.svg")
    board(d / "board-layout.svg")
    section(d / "side-section.svg")


if __name__ == "__main__":
    main()
