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


BW, BH = 170.0, 100.0  # board, mm
# notch for the Oops button body: x <= NOTCH_X, y >= NOTCH_Y
NOTCH_X, NOTCH_Y = 40.0, 52.0
BOARD = [(0, 0), (BW, 0), (BW, BH), (NOTCH_X, BH), (NOTCH_X, NOTCH_Y), (0, NOTCH_Y)]
# card pocket (V1 laser-cut acrylic pocket: 82.3 x 98.8 mm), board coordinates
PKT_X, PKT_Y, PKT_W, PKT_H = 86.0, 0.6, 82.3, 98.8
CARD_X, CARD_Y, CARD_W, CARD_H = 100.0, 1.0, 54.0, 85.6
RDR_X, RDR_Y, RDR_W, RDR_H = 96.0, 14.0, 62.0, 60.0  # reader zone
# pocket fixings (M4), from rfid_holder/modules.scad, in board coordinates
PKT_FIX_X = (PKT_X + 6.6, PKT_X + PKT_W - 6.6)
PKT_FIX_Y = (PKT_Y + 16.0, PKT_Y + PKT_H / 2, PKT_Y + PKT_H - 6.6)
# board holes: two on the left, four shared with the pocket's corner fixings
HOLES = [(3.0, 3.0), (3.0, 49.0)] + [
    (x, y) for x in PKT_FIX_X for y in (PKT_FIX_Y[0], PKT_FIX_Y[2])
]
NOTE = "Mock-up for discussion. Not to scale for manufacture; all dimensions are placeholders."


def faceplate(out: Path) -> None:
    fw, fh = 190.0, 120.0
    g = Svg(fw + 20, fh + 34, 5, "V2 control box: faceplate, front view (mock-up)")
    g.text(
        g.w / g.s / 2, 6, "Faceplate, front view (what the user sees)", 15, bold=True
    )
    g.origin(10, 12)
    g.rect(0, 0, fw, fh, fill="#eef0f2", r=5, sw=2)
    bx, by = 10.0, 10.0
    g.origin(10 + bx, 12 + by)
    g.poly(BOARD, stroke="#2e6b3e", sw=1.5, dash="8 5")
    g.text(44, 93.5, "board outline behind", 10, "start", "#2e6b3e")
    g.text(44, 97.5, "the faceplate (170 x 100)", 10, "start", "#2e6b3e")
    # LCD window
    g.rect(13.75, 16, 64.5, 16, fill="#bfe3a8", sw=1.5)
    g.label(46, 24, ["16x2 LCD window", "64.5 x 16"], 11)
    # oops button
    g.circle(22, 80, 12, fill="#ffffff", sw=1.2, dash="4 3")
    g.circle(22, 80, 8, fill="#d9534f")
    g.text(22, 81.3, "OOPS", 10, fill="#fff", bold=True)
    g.label(22, 98, ["16 mm button", "with flip cover"], 10)
    # status LED
    g.circle(72, 56, 4, fill="#ffd54a")
    g.label(72, 47.5, ["status LED", "5 or 8 mm"], 10)
    # reset hole
    g.circle(72, 70, 1.0, fill="#222")
    g.circle(72, 70, 2.5, dash="3 2", sw=1)
    g.text(72, 65.5, "RESET", 10, bold=True)
    g.label(72, 76, ["2 mm hole,", "plugged"], 9)
    # card pocket, vertical, loaded from the top
    g.rect(
        PKT_X,
        PKT_Y,
        PKT_W,
        PKT_H,
        fill="#cfe4f7",
        op=0.45,
        stroke="#1f5f99",
        sw=1.8,
        r=2,
    )
    g.rect(
        CARD_X, CARD_Y - 6, CARD_W, CARD_H + 6, stroke="#1f5f99", sw=1, dash="6 4", r=3
    )
    g.rect(
        RDR_X + 6,
        RDR_Y + 6,
        RDR_W - 12,
        RDR_H - 12,
        fill="url(#hatch)",
        stroke="#d98200",
        sw=1,
        op=0.6,
    )
    g.label(127, 44, ["reader antenna", "behind this area"], 10, fill="#8a5300")
    g.label(
        127, 81, ["card / fob pocket", "on the outside,", "loaded from the top"], 11
    )
    g.label(
        127, 7, ["card goes in from the top", "(CR80 card, dashed)"], 10, fill="#1f5f99"
    )
    for y in PKT_FIX_Y:
        for x in PKT_FIX_X:
            g.circle(x, y, 1.6, fill="#bbb", sw=1)
    # faceplate screws
    g.origin(10, 12)
    for x, y in [(5, 5), (fw - 5, 5), (5, fh - 5), (fw - 5, fh - 5)]:
        g.circle(x, y, 1.8, fill="#999")
    g.text(
        fw / 2,
        fh + 5,
        "faceplate about 190 x 120 mm, same arrangement as V1; gasket to the "
        "housing; M12 socket is in a housing wall, not on the faceplate",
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
            20, 76, ["notch: Oops", "button body", "passes through"], 10, fill="#555"
        )

    # ---- front face
    outline(10, False, "Front face (towards the faceplate): ESP32 and all SMT parts")
    g.rect(6, 6, 80, 36, fill="#9fc79a")
    g.rect(13.75, 16, 64.5, 16, fill="#bfe3a8", sw=1)
    g.label(46, 24, ["bare 16x2 LCD module", "80 x 36, on standoffs"], 11)
    g.rect(8, 7.2, 40.6, 2.6, fill="#333")
    g.text(68, 10.5, "16-pin header", 9)
    g.rect(42, 46, 22, 24, fill="#e6e6e6", sw=1)
    g.label(
        53, 58, ["regulators,", "USB-UART,", "LCD I2C chip,", "protection", "(SMT)"], 9
    )
    g.circle(72, 56, 4, fill="#ffd54a")
    g.label(72, 47.5, ["addressable", "LED"], 9)
    g.rect(69, 67, 6, 6, fill="#888")
    g.label(82, 70, ["reset", "switch"], 9)
    g.rect(74, 80, 10, 10, fill="#e6e6e6", sw=1, dash="4 3")
    g.label(79, 85, ["EM4095", "(C)"], 9)
    g.rect(48, 74.5, 18, 25.5, fill="#c9c9c9")
    g.rect(48, 94, 18, 6, fill="#f0c36d", sw=1)
    g.label(57, 84, ["ESP32-", "WROOM", "-32E/UE"], 9)
    g.text(46.5, 97.5, "antenna", 9, "end")
    g.rect(87, 0, 9, 8, fill="#bbb")
    g.text(84, 3.8, "USB-C", 9, "end")
    for fx in PKT_FIX_X:
        g.circle(fx, PKT_FIX_Y[1], 4, stroke="#1f5f99", sw=1, dash="3 2")
    g.label(
        PKT_FIX_X[0] - 6,
        PKT_FIX_Y[1] + 7.5,
        ["pocket fixing:", "keep clear"],
        8,
        fill="#1f5f99",
    )
    g.rect(
        RDR_X, RDR_Y, RDR_W, RDR_H, fill="url(#hatch)", stroke="#d98200", sw=1.2, op=0.5
    )
    g.rect(
        RDR_X + 5,
        RDR_Y + 5,
        RDR_W - 10,
        RDR_H - 10,
        stroke="#8a5300",
        sw=1.5,
        dash="7 4",
        r=3,
    )
    g.rect(113.75, 31.5, 26.5, 25, fill="#f5f5f5", sw=1.5)
    g.label(127, 44, ["ID-12LA", "socket (B)"], 10)
    g.label(
        127,
        81,
        ["reader zone: no copper pour;", "PCB antenna coil for option C", "(dashed)"],
        9,
        fill="#8a5300",
    )

    # ---- back face (mirrored)
    outline(
        10 + BW + gap,
        True,
        "Back face (mirrored view, towards the machine): connectors and relay only",
    )
    g.rect(
        RDR_X,
        RDR_Y,
        RDR_W,
        RDR_H,
        fill="url(#hatch)",
        stroke="#d98200",
        sw=1.2,
        op=0.35,
    )
    g.label(
        127,
        44,
        ["reader zone keep-out", "(no parts, no copper pour)"],
        10,
        fill="#8a5300",
    )
    g.rect(1, 12, 8, 32, fill="#7fb37f")
    g.text(11, 47, "J5: 8-pos terminal", 9, "end")
    g.text(11, 50.3, "(M12 leads)", 9, "end")
    g.rect(13, 28, 12.5, 7.5, fill="#f7e2a0")
    g.text(19.25, 32.8, "K1 relay", 9)
    g.rect(30, 14, 12, 6, fill="#fff")
    g.text(36, 12.5, "J2 button", 9)
    g.rect(48, 14, 10, 6, fill="#fff")
    g.text(53, 12.5, "J3 ext. LED", 9)
    g.rect(64, 14, 10, 6, fill="#fff")
    g.text(69, 12.5, "J4 Wiegand (A)", 9)
    g.rect(32, 30, 16, 4, fill="#333")
    g.text(40, 38, "debug header", 9)
    g.rect(44, 74.5, 18, 25.5, stroke="#777", dash="4 3", sw=1)
    g.label(53, 86, ["ESP32", "(on front)"], 9, fill="#666")
    g.label(
        66,
        60,
        ["through-hole parts here are", "soldered before the LCD is fitted"],
        9,
        fill="#666",
    )

    g.origin(0, 14)
    w = BW * 2 + gap + 20
    g.text(
        w / 2,
        BH + 9,
        "Board about 170 x 100 mm; four of its six holes line up with the pocket fixings. "
        "A, B, C = reader options; only one is fitted, all three share the reader zone.",
        11,
    )
    g.text(
        w / 2,
        BH + 15,
        "Shown with the soldered ESP32 module on the front (WiFi option 2 in the design document). "
        "A plug-in dev board would not fit in front of the board; it would sit on the back.",
        11,
    )
    g.text(w / 2, BH + 22, NOTE, 10, fill="#666")
    g.save(out)


def section(out: Path) -> None:
    # x = depth (front of unit on the left), y = height
    g = Svg(150, 168, 6, "V2 control box: side section (mock-up)")
    g.text(
        75,
        6,
        "Side section through the control box (front of the box on the left)",
        15,
        bold=True,
    )
    x0, y0 = 46.0, 20.0
    g.origin(x0, y0)
    fp, gapf, pcb, back, cover = 3.0, 14.0, 1.6, 22.0, 3.0
    hh = 114.0  # housing inner height
    xb = fp + gapf  # board front face
    xr = xb + pcb + back  # inner back wall
    by0 = 7.0
    # housing shell
    g.rect(0, -3, xr + cover, 3, fill="url(#solid)", sw=1.2)
    g.rect(0, hh, xr + cover, 3, fill="url(#solid)", sw=1.2)
    g.rect(xr, 0, cover, hh, fill="url(#solid)", sw=1.2)
    # faceplate with LCD window and reset hole
    ry = by0 + 70.0
    for a, b in [(0, by0 + 16), (by0 + 32, ry - 0.8), (ry + 0.8, hh)]:
        g.rect(0, a, fp, b - a, fill="#bcd3ea", sw=1.2)
    g.rect(0, by0 + 16, fp, 16, fill="#e9f6e2", sw=0.8)  # LCD window
    # board
    g.rect(xb, by0, pcb, BH, fill="#2e8b57", sw=1)
    # LCD on front
    g.rect(fp, by0 + 6, 8.6, 36, fill="#9fc79a", sw=1)
    g.rect(fp + 8.6, by0 + 8, gapf - 8.6, 3, fill="#333", sw=0.6)  # header
    # reader module on front
    g.rect(xb - 11.5, by0 + 31.5, 7, 25, fill="#f5f5f5", sw=1)
    g.rect(xb - 4.5, by0 + 33, 4.5, 22, fill="#333", sw=0.6)  # socket
    # card pocket on the outside, card loaded from the top
    g.rect(-6, by0 + PKT_Y, 6, PKT_H, fill="#cfe4f7", op=0.6, stroke="#1f5f99", sw=1.2)
    g.rect(
        -3.4,
        by0 + CARD_Y - 6,
        0.8,
        CARD_H + 6,
        fill="#1f5f99",
        stroke="#1f5f99",
        sw=0.5,
    )
    # reset switch + guide tube + plug (beside the pocket, not under it)
    g.rect(xb - 7, ry - 3, 4, 6, fill="#888", sw=1)
    g.rect(xb - 7, ry - 1, 3.5, 2, fill="#555", sw=0.6)
    g.rect(xb - 3.6, ry - 3, 3.6, 6, fill="#aaa", sw=1)
    g.rect(fp, ry - 2.2, gapf - 7.5, 1.4, fill="#bcd3ea", sw=0.8)
    g.rect(fp, ry + 0.8, gapf - 7.5, 1.4, fill="#bcd3ea", sw=0.8)
    g.rect(-1.2, ry - 1.5, 2.2, 3, fill="#222", sw=0.6, r=0.5)
    # ESP32 on the front, antenna facing out
    g.rect(xb - 3.2, by0 + 74.5, 3.2, 25.5, fill="#c9c9c9", sw=1)
    g.rect(xb - 3.2, by0 + 94, 3.2, 6, fill="#f0c36d", sw=1)
    # back parts
    g.rect(xb + pcb, by0 + 30, 10, 7.5, fill="#f7e2a0", sw=1)  # relay
    g.rect(xb + pcb, by0 + 12, 16, 16, fill="#7fb37f", sw=1)  # terminal
    # oops button (beyond the section plane): body through the notch
    by_btn = by0 + 80
    g.rect(-9, by_btn - 6.5, 9, 13, stroke="#b33", sw=1, dash="4 3", r=1)
    g.rect(0, by_btn - 4, 28, 8, stroke="#b33", sw=1, dash="4 3")
    # M12 socket: in a side wall beyond this view, near the terminal, away from the ESP32
    mx = xb + pcb + 13
    g.rect(mx - 6, 2, 12, 12, stroke="#555", sw=1, dash="4 3")
    g.line(mx, 14, xb + pcb + 12, by0 + 12, stroke="#b36b00", sw=2)

    def left(y: float, lines: list[str], tx: float, ty: float) -> None:
        g.label(-14, y, lines, 11, "end")
        g.leader(-13, y, tx, ty)

    left(-6, ["card or fob drops in", "from the top"], -3, by0 - 5)
    left(24, ["LCD window in faceplate"], 1.5, by0 + 24)
    left(
        46,
        [
            "card / fob pocket on the",
            "outside; card held flat",
            "against the faceplate",
        ],
        -6,
        by0 + 44,
    )
    left(
        94,
        [
            "Oops button (dashed):",
            "16 mm, body about",
            "30 mm deep, through",
            "the board notch",
        ],
        -9,
        by_btn,
    )
    left(
        70,
        [
            "RESET: 2 mm hole with plug,",
            "printed guide tube,",
            "switch top about 10 mm in",
        ],
        -1.2,
        ry,
    )

    def right(y: float, lines: list[str], tx: float, ty: float) -> None:
        g.label(xr + cover + 6, y, lines, 11, "start")
        g.leader(xr + cover + 5, y, tx, ty)

    right(2, ["faceplate, about 3 mm", "(non-metallic)"], fp - 1, 3)
    right(
        18,
        ["LCD and its header set the", "faceplate-to-board gap:", "about 14 mm"],
        xb - 4,
        by0 + 12,
    )
    right(36, ["terminal and relay", "on the back"], xb + pcb + 8, by0 + 24)
    right(
        52,
        ["RFID reader (module or PCB", "antenna), behind the card"],
        xb - 3.5,
        by0 + 46,
    )
    right(68, ["PCB 1.6 mm, on standoffs", "from the faceplate"], xb + 0.8, by0 + 64)
    right(
        86,
        [
            "ESP32 on the front,",
            "antenna facing out;",
            "22 mm clear behind",
            "the board",
        ],
        xb - 1.6,
        by0 + 96,
    )
    right(
        -10,
        ["M12 socket (dashed): in a side", "wall, away from the ESP32 antenna"],
        mx + 6,
        6,
    )

    g.line(0, hh + 18, xr + cover, hh + 18, stroke="#555", sw=0.8)
    for x in (0, xr + cover):
        g.line(x, hh + 16, x, hh + 20, stroke="#555", sw=0.8)
    g.text((xr + cover) / 2, hh + 17, "about 44 mm deep overall", 10, fill="#555")
    g.origin(0, 0)
    g.text(
        75,
        160,
        "Parts at different positions across the box are shown together in one view.",
        10,
        fill="#666",
    )
    g.text(75, 164.5, NOTE, 10, fill="#666")
    g.save(out)


def main() -> None:
    d = Path(sys.argv[1])
    d.mkdir(parents=True, exist_ok=True)
    faceplate(d / "faceplate-front.svg")
    board(d / "board-layout.svg")
    section(d / "side-section.svg")


if __name__ == "__main__":
    main()
