# Hardware V2 Design: Custom PCB for the Machine Control Unit

**Status: design planning document for discussion. Nothing here is final.** No schematic or board
layout exists, nothing has been ordered, and no firmware or ESPHome config has been changed. This is
the deliverable of GitHub issue #208; finalizing and implementing the design is separate, later
work.

Last updated 2026-12-05.

## 1. Summary

Version 1 of the machine control unit ("the control box", described in
[hardware.rst](source/hardware.rst)) is built from off-the-shelf parts: an ESP32 dev board on a
screw-terminal breakout, a level converter, a relay module, an RFID reader, an LCD, an LED and a
button, all wired point to point inside a 3D-printed box. It works, and no V1 unit has failed in the
field. It is slow to build, though, and its RFID reader comes from a single AliExpress listing.

This document proposes Version 2: **one circuit board mounted to the lid of the box**, carrying the
display, RFID reader, status LED and a reset button, with only two cables inside the box (three if the V1 reader module is used). It keeps
the same connector and pinout as V1, so V1 and V2 boxes are interchangeable at the machine.

Four choices are still open and are the main things to discuss:

| Choice | Options | Section |
|---|---|---|
| RFID reader | A: the V1 reader module; B: ID-12LA module; C: reader chip and antenna on the board | 7.1 |
| ESP32 | soldered module, or a plug-in dev board | 7.2 |
| Output relay | small mechanical signal relay, or a solid-state relay | 7.3 |
| WiFi antenna | where the ESP32 sits on the board, or an external antenna | 7.5 |

Estimated cost per control box at 25 units is **about $62 to $89** (before a new quote for the
larger board, which will add a little), depending mostly on the reader,
against $67.08 for V1 (section 10).

### How to read this document

Facts are marked where it matters:

* **[confirmed]**: read from this repository, a datasheet, a source file or a live distributor
  page, or stated by Jason.
* **[assumed]**: inferred and not checked. Each needs checking before it is relied on.
* **[snapshot]**: a figure from a search-result summary because the live page could not be read.

Prices were read on 2026-11-25 or 2026-12-05 and are not estimates unless marked. The drawings are
mock-ups to support discussion, not production drawings.

## 2. Decisions made so far

These came from Jason between 2026-11-25 and 2026-12-05.

| Topic | Decision |
|---|---|
| Unit count | 5 V1 units in production and 6 more built. About 10 more are planned; a larger lot may be bought for stock depending on cost. This document prices 10, 25 and 50. |
| Connector | Keep the M12 A-coded 8-pin connector and the V1 pinout. The 2 A per contact limit is accepted. |
| Layout | One board mounted to the lid, carrying the LCD, reader, LED and as much else as possible, with as few internal connections as possible. |
| Housing | A custom 3D-printed housing, or a 3D-printed faceplate on a metal housing with an external WiFi antenna. |
| Loads | From a VFD's logic-level input up to a 5 HP 240 VAC motor. **Anything over 1 A is switched by a separate relay or contactor**, in a second ("mains") enclosure. |
| Mains | No mains voltage in the control box or on the M12 cable. The mains enclosure holds the 5 VDC supply and a 5 VDC relay module; the control box switches only that module's control circuit. |
| Fobs | Generic 125 kHz EM4100-compatible cards and key fobs, already issued. |
| Read distance | Not a major factor: the card or fob sits in a pocket against the front of the box. |
| Card pocket | Vertical and loaded from the top, as on V1, so a card or fob cannot fall out. |
| Fob format | Assume the V1 reader sends 34-bit Wiegand frames (the full card ID). |
| Reader | All three reader options stay in this document; the choice is made later. |
| Environment | Planer and jointer first, possibly a contractor table saw later; welders are a stretch goal. IP54 is enough; units are never used in rain. |
| Button | 16 mm panel buttons only. |
| Status LED | A 5 mm or 8 mm through-hole addressable LED on the board is fine. |
| Reset button | Add a recessed reset button, pressed with a paperclip through a hole in the front that is closed with a rubber plug or tape. |
| GPIO pins | May be reassigned if needed. |
| Scope | Design only for now. No KiCad project yet. |

## 3. Version 1 today

V1's parts, wiring and connector pinout are in [hardware.rst](source/hardware.rst), with more
photos. The points that matter for V2:

| V1 on the laser cutter, card inserted | Inside a V1 control box |
|---|---|
| ![V1 control box with a card in the pocket](../hardware/v1_mcu/photos/laser-card-inserted.jpg) | ![Inside a V1 control box](../hardware/v1_mcu/photos/inside.jpg) |

* **Front panel:** LCD at top left, Oops button and status LED below it, and on the right a
  laser-cut acrylic pocket (about 82 x 99 mm, in `hardware/v1_mcu/rfid_holder/`) that holds a card
  or key fob upright over the reader. The user drops the card in from the top and leaves it there
  while using the machine. V2 keeps this arrangement.

* **Control box:** ESP32-DevKitC (WROOM-32D) on a breakout board, Wiegand RFID reader with a
  card-present (`CST`) output, 16x2 LCD with an I2C backpack, level converter, addressable LED,
  3.3 V relay module (10 A), 16 mm lit "Oops" button, M12 connector. Control box sub-total $67.08
  (November 2025 prices).
* **M12 pinout:** 1 +5 VDC in, 2 ground, 3 relay common, 4 relay normally-open, 5 tamper switch
  (GPIO12, not implemented), 6 second relay (GPIO14), 7 and 8 reserved for a current clamp.
* **Mains enclosure**, for any machine that needs more than a control signal. The parts listed in
  `hardware.rst`, as read from their listings on 2026-12-05:

| Part | What it is | What the control box has to drive |
|---|---|---|
| 5 VDC supply | DIN-rail supply, 5 V 2.4 A (HDR-15-5 type), 100 to 240 VAC input [confirmed, listing] | nothing; it powers the control box over M12 pins 1 and 2 |
| "30 A relay" | A one-channel **relay module** (YYG-2 type), not a bare relay: 5 VDC supply, opto-isolated trigger input with a high/low trigger setting, 30 A 250 VAC contacts [confirmed, listing] | the module's trigger input: about 2 to 5 mA [assumed: typical for this module type; not on the listing]. The module drives its own coil (about 70 to 90 mA [assumed]) and normally has a flyback diode across it [assumed] |
| 25 A solid-state relay | SSR-25DA, 3 to 32 VDC control input, 24 to 380 VAC load [confirmed, listing] | about 7.5 mA at 5 V [assumed: typical] |
| 40 A 2-pole contactor | HVAC-style contactor with a **240 VAC coil** [confirmed, listing] | not driven by the control box directly: the relay module switches its coil |

**Wiring in the mains enclosure** [confirmed by Jason]: M12 pin 3 connects to the 5 V supply's
output and pin 4 to the relay module's trigger input. The control box's relay contact therefore
passes 5 V to the trigger input and carries only the trigger current, a few milliamps. The module's
coil current does not flow through the M12 cable's relay pins, and no coil voltage spike reaches
the control box.

## 4. What V2 should fix

| # | Problem | Where the problem is | What the V2 board does |
|---|---|---|---|
| 1 | RFID reader comes from one AliExpress listing | hardware sourcing | Three reader options on one board (7.1) |
| 2 | Hand-wired stack of modules is slow to build and hard to repeat | hardware | One board, two internal cables. No V1 wiring failures have occurred [confirmed by Jason], so the gain is build time, repeatability and robustness on movable tools |
| 3 | A machine starts on the next login after an Oops clear because its own switch was left ON ([analysis](2026-11-21-oops-clear-power-on-analysis.md)) | at the machine, not the control box | The board cannot see the machine's switch while its relay is open. The real fix is a no-volt-release (NVR) or magnetic switch on the machine. The board adds a current-sensor input so future firmware can react (8.4) |
| 4 | Control boxes locked up for hours while still on WiFi ([May 5](2026-05-05-mcu-lockup-analysis.md), [May 11](2026-05-11-mcu-lockup-analysis.md) analyses) | firmware and server, already fixed | A front reset button, a reset supervisor chip, and an unpopulated footprint for an external watchdog (8.3) |
| 5 | Relay state while the ESP32 boots or browns out | hardware | Relay driver that is off unless actively driven; tamper input moved off a boot-strapping pin; second-relay output gated in hardware (7.3, 9) |
| 6 | Tamper, current sensing and second relay are defined on the connector but not built in | hardware and future firmware | All three are on the board; firmware for tamper and current is proposed only (9) |

## 5. Constraints

These are the starting points for the separate enclosure work.

### 5.1 Connector and cables

* **M12 A-coded 8-pin, V1 pinout**, as a panel-mount socket in the housing wall, with its leads on
  a pluggable 8-position 3.81 mm terminal block on the board. Rated 30 V and 2 A per contact, IP67
  when mated [confirmed, Phoenix Contact 1436343 datasheet].
* **Oops button** on a 4-pin latching cable (JST-XH) to the board.
* **External WiFi antenna**, in a metal housing only: a u.FL pigtail from the ESP32 to a bulkhead
  antenna connector.

### 5.2 Board and faceplate

| Item | Target | Notes |
|---|---|---|
| Board outline | about 170 x 100 mm, 1.6 mm, 2 layers | [assumed] until a real layout; set by the LCD (80 x 36 mm) beside the card pocket (about 82 x 99 mm), with the reader behind the pocket |
| Faceplate | about 190 x 120 mm, about 3 mm thick, non-metallic | [assumed]; same arrangement as V1 |
| Card pocket | V1's acrylic pocket, vertical, loaded from the top, on the outside of the faceplate | it fixes with six M4 screws. In the mock-up the four corner fixings line up with board mounting holes; the two middle ones need clear space on the board behind them |
| Mounting | six holes; the board hangs on standoffs from the faceplate | the faceplate is the reference surface for everything the user sees |
| Faceplate-to-board gap | about 14 mm | [assumed] set by the LCD: V1's LCD measures 8.6 mm from bezel face to the back of its board [confirmed, `hardware/v1_mcu/lcd.scad`], plus its header and room for the solder joints of parts on the other side. Published 16x2 modules are 12.5 to 14.5 mm thick overall. Measure the LCD chosen |
| Behind the board | 22 mm clear | relay, terminal block plug and wiring |
| Housing depth | about 38 mm inside, about 44 mm overall | [assumed]: 14 mm gap, 1.6 mm board, 22 mm behind it, 3 mm faceplate and back |
| Button | 16 mm panel button in the faceplate; its body (about 30 mm deep [assumed]) passes through a notch in the board | the board cannot carry a panel button directly |
| Reader zone | no copper pour and no parts in or behind it; about 10 mm from the LCD's metal bezel as drawn; more is better [assumed; check read reliability on a prototype] | 125 kHz antennas detune near metal |
| ESP32 antenna | at a board edge, 15 mm clear of metal: the button body, the USB-C socket and the M12 socket all have to stay that far away, so the M12 socket goes in a side wall away from the ESP32 | not needed with the external-antenna module |

### 5.3 Environment

* **IP54** for all units [confirmed by Jason]: gasketed faceplate seam, sealed LCD window, a cap on
  a lanyard for the M12 socket on movable units, and the reset hole plugged.
* **Temperature:** 0 to +40 °C, up to +50 °C for occasional dry outdoor use in sun [assumed]. The
  LCD is the limiting part; one candidate is listed as -20 to +70 °C [confirmed from the LCSC
  listing for HS1602A-B, not from a datasheet]. Most other parts are rated -40 to +85 °C; the relay and status LED are narrower, about -25 to
  +70 °C [assumed; not re-checked], which still covers this range.
* **Vibration** (planer, jointer, table saw): latching connectors, the terminal block plug screwed
  down, the LCD on standoffs as well as its header, and any plug-in module held by a clip or the
  faceplate, not only by its socket.
* **Metal housing:** the faceplate over the LCD and reader must stay non-metallic, the reader
  should be at least 25 mm from the metal edge [assumed], and WiFi needs the external antenna.
* **Mounted against a metal machine** (the normal case): where the ESP32's WiFi antenna sits
  matters. See 7.5.

## 6. Proposed architecture

### 6.1 System

```mermaid
flowchart LR
    subgraph box["Control box (5 VDC only)"]
        board["V2 board on the lid:<br/>ESP32, LCD, RFID reader,<br/>status LED, reset button,<br/>pilot relay"]
        button["Oops button<br/>(16 mm, in faceplate)"]
        m12s["M12 8-pin socket"]
        button -- "4-wire cable" --- board
        board -- "8-way terminal" --- m12s
    end
    subgraph mains["Mains enclosure (per machine)"]
        psu["5 VDC supply"]
        relaymod["5 VDC relay module<br/>or solid-state relay"]
        contactor["contactor<br/>(large motors)"]
        relaymod --> contactor
    end
    m12s == "M12 cable: 5 V, ground,<br/>relay contact, tamper,<br/>second relay, current sensor" ==> mains
    psu -. "5 V on pins 1, 2" .-> m12s
    contactor --> machine["Machine"]
    relaymod --> machine
    board -. WiFi .-> server["MAC server"]
```

### 6.2 Board

```mermaid
flowchart TB
    m12["M12 pins 1, 2: 5 V in"] --> prot["fuse, reverse-polarity<br/>and surge protection"]
    prot --> reg["3.3 V regulators"]
    reg --> esp["ESP32<br/>(module or dev board)"]
    sup["reset supervisor,<br/>front reset button"] --> esp
    usb["USB-C: first flash<br/>and bench power"] --> esp
    esp -- "I2C" --> lcd["16x2 LCD"]
    esp --> led["status LED"]
    reader["RFID reader<br/>(option A, B or C)"] --> esp
    btn["Oops button and its LED"] <--> esp
    esp --> drv["relay driver,<br/>off unless driven"]
    drv --> relay["pilot relay<br/>to M12 pins 3, 4"]
    esp --> gate["second relay output,<br/>M12 pin 6, only while<br/>the main relay is on"]
    tamper["tamper switch,<br/>M12 pin 5"] --> esp
    ct["current sensor,<br/>M12 pins 7, 8"] --> esp
```

### 6.3 Mock-up drawings

All three are mock-ups with placeholder dimensions. The script that draws them is
[`images/hardware_v2/mockups.py`](images/hardware_v2/mockups.py), so they can be revised as the
design changes.

**Faceplate, as the user sees it.** Same arrangement as V1: the card pocket is vertical, loaded
from the top, and sits on the outside over the reader.

![Faceplate front view mock-up](images/hardware_v2/faceplate-front.svg)

**Board placement.** Drawn for the recommended WiFi antenna placement (7.5, option 2): the ESP32
and every other surface-mount part are on the front, beside the parts the user sees, so machine
assembly is single-sided and the antenna faces out. The back carries only the relay and the
connectors.

![Board front and back placement mock-up](images/hardware_v2/board-layout.svg)

**Side section.** Shows the stack from faceplate to back cover, and the recessed reset button.

![Side section mock-up](images/hardware_v2/side-section.svg)

### 6.4 Reset button

* **Switch:** a 6 x 6 mm through-hole tactile switch, 7.0 mm tall, on the front of the board (C&K
  PTS645SM702LFS; the height is confirmed from the C&K datasheet).
* **Recess:** with a 14 mm faceplate-to-board gap and a 3 mm faceplate, the switch top is about
  10 mm in from the outside [assumed until the faceplate is designed]. Taller versions of the same
  switch exist if that is too deep [assumed].
* **Hole:** 2 mm, so a paperclip fits and a fingertip, glove or pen does not. A printed guide tube
  runs from the hole to just above the switch so the paperclip cannot touch the board.
* **Plug:** a counterbore for a push-in silicone plug, or tape. The plug is part of the IP54 build.
  No plug part has been chosen or priced.
* **Label:** "RESET" moulded into the faceplate.
* **What a press does:** the ESP32 restarts and the relay opens, as on any reset. A running machine
  stops. This is the reason for the recess.
* It is the board's only reset button; there is no second one on the back.

## 7. Options and trade-offs

### 7.1 RFID reader

**What any reader must do:**

* **Deliver the full 32-bit card ID.** Fob numbers are stored as 10-digit decimals (the
  `Fob10Digit` field in [neon.rst](source/neon.rst), and the server pads to 10 digits). ESPHome's
  `wiegand` component returns the full ID only from a 34-bit Wiegand frame; from a 26-bit frame it
  returns the low 24 bits, at most 8 digits [confirmed, `wiegand.cpp`]. The V1
  reader is taken to send 34-bit frames [assumed, per Jason], so **a 26-bit-only reader would stop
  existing fobs matching**.
* **Report whether a card is present**, because removing the card logs the user out.

**Read distance is not a major factor** [confirmed by Jason]: the card sits in a pocket against the
faceplate, about 10 to 20 mm from the antenna [assumed from the mock-up dimensions]. That removes most of the antenna-tuning risk from option C
and most of the concern about metal housings.

All three options are set out here; **the choice has not been made**. They can share one reader
zone on the board (see the board drawing), so a single board design can serve whichever is chosen:

| | A. V1 Wiegand reader on a cable | B. ID-12LA module in a socket | C. EM4095 chip with an antenna etched into the board |
|---|---|---|---|
| What it is | The current AliExpress module, mounted behind the faceplate, on a 5-pin header | A sealed reader module from ID Innovations, plugged into the board | A reader chip plus a copper coil that is part of the board; the ESP32 decodes the card |
| Sourcing | One AliExpress listing. This is the problem being solved | SparkFun SEN-11827 in stock [confirmed]; Mouser lists it [snapshot]. One small maker; the datasheet dates from 2015 and the maker's site did not load | EM Microelectronic EM4095: 34,114 in stock at DigiKey [confirmed]; out of stock at LCSC, so JLCPCB cannot place it from its own stock |
| Reader cost per unit | $6.26 (V1 price, not re-checked) | $32.50 at 1, $30.88 at 25+, $29.25 at 100+ [confirmed] | $4.11 at 10, $3.86 at 25, $3.53 at 100 [confirmed, DigiKey], plus about $0.10 of capacitors [assumed] |
| Full 32-bit ID | yes, as 34-bit Wiegand (see above) | yes, from its serial output. Its Wiegand output is 26-bit only and must not be used [confirmed, datasheet] | yes, decoded in firmware |
| Card present | `CST` pin | "Tag in Range" pin [confirmed in datasheet text, but one table marks it "(Future)": bench-test it] | firmware: the card is present while frames keep arriving |
| Firmware | none: current config works | small: ESPHome's built-in `rdm6300` component reads this module's serial format (9) | large: no ESPHome component exists. An MIT-licensed ESP32 library (`Nickjgniklu/em4095`) is the nearest starting point |
| Board design risk | none | low: a socket and a clean 3.3 V supply | medium: coil design and layout, but short range makes it forgiving. EM's reference antenna reads at about 11 cm [confirmed, EM AN404] |
| Assembly | hand: mount the module, plug the cable | hand: plug in the module | none if the chip is machine-placed; otherwise hand-solder one 16-pin chip |
| What it does not fix | sourcing | single-source, and about $25 per unit more than V1 | needs firmware work and a proven antenna before it can be relied on |

Other modules were checked and rejected: Seeed Grove 125 kHz and RF125e (26-bit only, or no
card-present signal), and the RDM6300 (cheap, but no card-present pin, and only sold as unbranded
clones).

**If more than one option is laid out on the same board:**

* A and B use the same ESP32 pins, so a board is built for one or the other with no layout change.
* C's coil surrounds B's socket. With C's tuning capacitors unfitted the coil is an open circuit
  and does not affect B [assumed; check on the prototype].
* A needs its own module mounted behind the faceplate in place of the on-board reader, behind the
  pocket. That is the one option that adds an internal cable.
* B on a socket is about 11 to 12 mm tall (module about 7 mm, socket 4 to 5 mm) [assumed], which
  fits the 14 mm gap but would not fit a 10 mm one.

**Recommendation, for discussion:** build the first boards with **B fitted**, because it needs
only a small firmware change and no antenna work, and lay out **C on the same board, unfitted**, so
it can be proven on a few boards without a separate test board. Keep **A's header** as the fallback
while V1 readers are on hand. If C proves out, later boards drop the ID-12LA and save about $27 per
unit (about $675 at 25 units, about $1,350 at 50).

### 7.2 ESP32: soldered module or plug-in dev board

Both use the same ESP32 chip as V1, so ESPHome's `esp32dev` board setting and the whole current
config carry over. V1's WROOM-32D module is marked "not recommended for new designs"; the WROOM-32E
replaces it, and the WROOM-32UE is the same part with an external antenna connector [confirmed,
Espressif].

| | Option 1: module soldered to the board | Option 2: dev board plugged into sockets |
|---|---|---|
| Part | ESP32-WROOM-32E-N4, or -32UE-N4 for an external antenna | Espressif ESP32-DevKitC-32E or -32UE |
| ESP32 cost | $3.31 (32E) or $3.62 (32UE) at 10 [confirmed, LCSC] | $10.00 each [confirmed, DigiKey; no quantity break shown] |
| Extra parts the board needs | USB-C socket, USB-serial chip, 3.3 V regulator, BOOT button: $1.55 | two 19-pin sockets: $0.38 |
| Board parts total (10, 11) | $11.04 | $16.56 |
| Assembled board cost at 25 | about $15.30 | about $20.80 |
| Design work | more: USB, auto-reset and regulator circuits to draw and prove | less: the dev board brings them |
| Board space | 18 x 25.5 mm, 3 mm tall | about 55 x 28 mm, about 15 to 20 mm tall on sockets [assumed] |
| Assembly | fully machine-placed | sockets machine- or hand-soldered; dev board plugged in by hand |
| Field repair | swap the whole board | swap the dev board if the ESP32 fails; swap the board for anything else |
| Vibration | nothing to work loose | sockets can work loose on a planer or jointer; needs a retaining clip or strap |
| Reset and power quality | our own supervisor and regulator | the dev board's own; genuine boards are fine, clones vary |
| Antenna choice | either module on one footprint [assumed; verify the land pattern] | buy the matching dev board |
| Antenna position (7.5) | can go on either face of the board | probably too tall for the front (about 14 mm gap) [assumed]; sits on the back, or needs the external-antenna version |
| Supply risk | module is in deep stock (7,000+ of the 32UE at LCSC) | genuine dev boards are stocked (1,660 at DigiKey); clone pinouts and widths differ, so the board must be designed for one |
| What it gives up | you cannot swap only the ESP32 | costs about $5.50 more per unit and adds a part that can come loose |

A board with both a module footprint and dev-board sockets is possible but uses about 15 cm² of
extra board for something only one of which is ever fitted. Not recommended.

**Recommendation: option 1, the soldered module.** It is cheaper, flatter, and has nothing to shake
loose on movable tools, and the whole board is cheap enough to be the spare part. Option 2 is the
better choice only if being able to swap the ESP32 alone, or avoiding the USB circuit design, is
worth about $5.50 per unit.

### 7.3 Output ("pilot") relay

The relay on M12 pins 3 and 4 only switches control circuits: 5 V to a relay module's
opto-isolated trigger input (a few mA; see section 3), a solid-state relay's input (about 7.5 mA), or a VFD's logic input (section 2). It
never switches a motor, and it cannot switch the 240 VAC contactor coil directly; the M12 connector
is rated 30 V.

V1 uses a 10 A relay module here. Relays of that size have silver contacts meant for larger
currents and can become unreliable at a few milliamps [assumed: typical minimum load is 10 to
100 mA]. No V1 failures have been seen [confirmed by Jason], but it is a known weak point for
VFD inputs.

| | Mechanical signal relay: Omron G5V-1 (5 V coil) | Solid-state relay: Toshiba TLP241A |
|---|---|---|
| Rating | 1 A at 24 VDC, 0.5 A at 125 VAC [confirmed, Omron datasheet] | 2 A, 40 V, AC or DC [confirmed, Toshiba datasheet] |
| Small-signal switching | Gold-alloy contacts, specified down to 1 mA at 5 VDC [confirmed] | No contacts; switches any current down to zero. 0.1 Ω on, leaks at most 1 µA off [confirmed] |
| Typical failure | Wears out or fails **open** (machine will not enable). At these currents contacts do not weld | Semiconductor switches usually fail **shorted** (output stuck on) after a voltage spike or overload [assumed: general behaviour of MOSFET relays] |
| Voltage spikes from the far end | Tolerant: a contact is just metal | Needs a surge-clamp diode across the output, as protection against static and cable pickup. The relay module's coil is not in this circuit, so there is no coil spike |
| Vibration | Contacts can bounce under shock or vibration, which could briefly drop the downstream relay [assumed; to be tested on a planer] | Immune |
| Life | Mechanical: millions of operations; far beyond this use | No wear |
| Drive | 30 mA coil [confirmed], through a transistor with a flyback diode | 3 mA LED, through a resistor |
| Isolation | Coil to contact | 5,000 V [confirmed] |
| Cost at 10 | $0.75 [confirmed, LCSC]; $2.46 at DigiKey | $1.31 for the surface-mount version [confirmed, LCSC]; through-hole versions are out of stock at LCSC |
| Sound | Clicks, which is useful feedback when testing | Silent |

Both are off whenever the ESP32 is not actively driving them: during reset, boot and brown-out,
and when unpowered. The driver has a pull-down resistor, and the ESP32 pin used (GPIO33) is
high-impedance at reset [confirmed, ESP32 datasheet].

**Recommendation: put both footprints on the board and fit the G5V-1 by default.** For an access
control device, a part that fails open is the better default than one that can fail stuck on. If
contact bounce shows up on a planer or jointer during prototype testing, fit the solid-state relay
on movable units. The second footprint costs nothing on boards where it is unfitted.

**Second relay output (M12 pin 6):** stays a 3.3 V logic signal as in V1, but passes through a
logic gate so it can only be on while the main relay is driven. On V1 this line floats weakly high
while the ESP32 boots [confirmed: GPIO14's pull-up is on at reset]; the gate removes that, and
enforces in hardware what the server already does.

### 7.4 Ordering: can the boards arrive assembled?

**Mostly, yes.** Figures are JLCPCB's, read 2026-12-05; the bare-board prices are from a live
quote, the assembly fees from JLCPCB's help pages.

* **What a board house will assemble:** every surface-mount part, including the ESP32 module, and
  through-hole parts on the same side. JLCPCB's cheaper "Economic" service allows parts on **one
  side only** and 2 to 50 boards per order [confirmed, capabilities page].
* **What is left for us, per board:** the through-hole parts on the other side, then the LCD,
  reader and cables. With the surface-mount parts on the front (7.5, option 2) that is the relay,
  terminal block and cable headers on the back, plus soldering the LCD to its header: about 45
  solder joints, roughly 10 to 15 minutes [assumed], against several hours of wiring for V1. Any
  front-face through-hole part that JLCPCB does not have in stock is ours to solder too; on
  2026-12-05 that was the reset switch and the status LED, and the reader socket and LCD header
  have not been matched to stocked parts, so the worst case is about 80 joints. With
  the surface-mount parts on the back (7.5, option 1) it is the front-face parts instead, and about
  the same amount of work.
* **To have both sides soldered:** JLCPCB's "Standard" service allows both sides, at
  a setup fee of $51.12 and stencil fee of $16.42 instead of $8.18 and $1.53, plus fixture fees
  that could not be read. That costs more than it saves at these quantities.
* **Parts JLCPCB does not stock** (the LCD from another seller, the ID-12LA, a dev board, the
  EM4095): they can be shipped to JLCPCB ("consigned") or bought through its sourcing service
  ($20 inspection fee per part type, 9 to 20 extra days). JLCPCB does not test consigned parts.
  Plug-in modules are simpler to fit ourselves.
* **Firmware:** JLCPCB offers programming only with the Standard service (about $8 plus $8 per
  hour). First flash over USB-C on the bench, then OTA as now, is simpler.
* **Fully built and boxed:** JLCPCB has no box-build service. PCBWay offers box build, flashing and
  functional test, quoted case by case; no prices are published.
* **Lead time:** bare boards 2 days, assembly 1 to 3 days, through-hole 1 more day, shipping 2 to
  4 days [confirmed from JLCPCB pages; no single end-to-end figure was found].

| | 10 boards | 25 boards | 50 boards |
|---|---|---|---|
| Bare boards, 150 x 85 mm, lead-free HASL (order total) | $18.00 | $37.20 | $59.10 |
| Shipping to the US, bare boards (UPS, duties paid) | $29.88 | $36.20 | not shown |

The quote was taken at 150 x 85 mm. The mock-up has since grown to about 170 x 100 mm (a third
more area) to put the reader behind a vertical card pocket, so the bare-board price will be
somewhat higher and needs a new quote; the cost tables in section 10 still use these figures. The 50-board row showed a different build time and finish charge, so treat it as less
certain.

Assembly fees for the soldered-module board, Economic service: setup $8.18, stencil $1.53, $3.07
for each of 11 "Extended" part types [assumed: charged per unique part], $0.45 placement check,
$3.58 through-hole labour, which is **$47.51 per order**; plus about $0.85 per board for solder
joints [assumed joint counts]. The dev-board version has 7 Extended part types: $35.23 per order
and about $1.35 per board.

### 7.5 WiFi antenna placement

The control box is normally mounted flat against a metal machine. In V1 the ESP32 dev board sits in
the base with its antenna facing out towards the lid, and nothing but plastic in front of it
[confirmed by Jason]. With the module on the back of a lid-mounted V2 board, the antenna would
instead face the machine and sit between the machine and the board.

What is and is not known:

* None of this has been tested. How much WiFi range any placement costs is unknown.
* A module's antenna has no copper under it, so it radiates from both faces; which way it "faces"
  matters less than how far it is from the machine's metal and what other metal is close to it
  [assumed: general antenna behaviour].
* Distance to the machine: about 24 mm with the module on the back, about 28 mm on the front
  [assumed, from the mock-up]. Both are near a quarter of the WiFi wavelength (31 mm), so the
  difference in distance is small. V1's distance has not been measured.
* What is nearby differs more. On the front there is only the plastic faceplate ahead of the
  antenna, as in V1. On the back the relay, terminal block and wiring are beside it.

| | 1. Module on the back | 2. Module on the front of the board (as drawn in 6.3) | 3. External antenna |
|---|---|---|---|
| Antenna position | About 24 mm from the machine, with the board's copper-free corner and the faceplate in front of it | About 28 mm from the machine, with only the plastic faceplate in front of it | Outside the housing, on its side or top |
| Expected WiFi | Unknown; possibly somewhat worse than option 2 [assumed; untested] | Unknown; the closest to V1's arrangement [assumed; untested] | Best, and does not depend on how the box is mounted |
| Fits | yes | yes: the module is 3 mm tall and the gap to the faceplate is about 14 mm | needs a hole and a sealed antenna connector in the housing |
| Board layout | no copper under the antenna, at a board edge, 15 mm from metal parts | the same; the metal parts to keep away are the LCD bezel, the button body and the USB-C socket | antenna position on the board does not matter |
| Assembly | all surface-mount parts on the back; front-face parts soldered by hand | either move **all** surface-mount parts to the front and hand-solder the connectors and relay on the back (about the same hand work), or pay for double-sided assembly ($51.12 setup and $16.42 stencil instead of $8.18 and $1.53) | as option 1 |
| Cost per box | none extra | none extra if all surface-mount parts move to the front | module about $0.30 more [confirmed], plus an antenna and cable, not priced |
| Drawbacks | the placement Jason has flagged as a concern | the BOOT button is behind the faceplate, the USB-C socket has to sit at the board edge to be reachable with the housing open, and the connectors on the back sit behind the LCD, so they are soldered before the LCD is fitted | an antenna stub can be knocked off on movable tools, and is one more sealed opening |

Options 1 and 3 use the same board, because the two modules share a footprint [assumed; verify the
land pattern]; option 3 is then the fix if option 1 proves weak. Option 2 is a different board
layout. On an option 2 board the external-antenna module also fits.

**The plug-in dev board (7.2, option 2) probably does not fit on the front**: on its sockets it is
about 15 to 20 mm tall [assumed], against a gap of about 14 mm. It would sit on the back, or use
the external-antenna dev board.

**Recommendation: option 2, with all surface-mount parts on the front face.** It costs nothing
extra, keeps assembly single-sided, and is the arrangement closest to V1, which is known to work.
The advantage over option 1 may turn out to be small. Whichever is chosen, the prototype should be
tested held against a steel plate, with the signal strength compared against a V1 unit in the same
place, and option 3 is the fallback if it is weak.

## 8. Design details common to all options

### 8.1 Power

* 5 VDC from the mains enclosure on M12 pins 1 and 2, as in V1. No mains on the board.
* Input protection: a self-resetting 1.1 A fuse, reverse-polarity protection, a surge-clamp diode
  and bulk capacitance.
* 3.3 V: a 1 A low-dropout regulator (AP7361C) for the ESP32, which draws up to about 500 mA in
  WiFi bursts, and a second small regulator (AMS1117) for the reader, because the ID-12LA needs a
  quiet supply [confirmed, datasheet].
* Expected total draw is under 0.5 A [assumed; measure on a prototype], within the M12's 2 A.

### 8.2 Protection

Static-discharge protection and series resistors on every line that leaves the board: M12 pins 5
to 8, the button and its LED. The reader, LCD and status LED no longer leave the board, which
removes most of V1's exposed wiring.

### 8.3 Reset and watchdog

* **Reset supervisor** (APX803S) holds the ESP32 in reset until the supply is stable, so it starts
  cleanly on a slow-rising supply and resets cleanly on a sag [assumed from common practice]. The
  front reset button (6.4) and USB auto-reset share the same line, through a 1 kΩ resistor so they
  cannot fight the supervisor's output.
* **External watchdog: footprint only, not fitted.** The lockups in the May analyses were the main
  loop stuck in a network call; firmware now bounds that call and restarts after 60 s. An external
  watchdog (TPL5010, about 120 s) would be an independent check, but fitting it needs a firmware
  change to "kick" it, so it stays unfitted until that is wanted.
* **On any reset the relay opens.** The relay cannot hold a load through an ESP32 restart, and the
  project constitution requires relays to default off. The firmware already avoids restarting
  itself while the relay is on.

### 8.4 Current sensing and "machine switch left ON"

* The board cannot detect the machine's switch position while its own relay is open: no current
  flows. **NVR or magnetic switches on the machines are the recommended fix** for problem 3.
* A current-sensor input lets future firmware notice current within a few hundred milliseconds of
  the relay closing, then open the relay and show a message. The motor would still twitch, so it is
  a mitigation, not a fix.
* **Recommendation: include the input now, firmware later.** A clip-on current transformer (for
  example YHDC SCT-013-030, $12.90 to $15.33 [snapshot]) on one machine wire in the mains
  enclosure, wired to M12 pins 7 and 8. ESPHome's `ct_clamp` sensor reads it [confirmed]. The
  transformer's output swings above and below zero, which the ESP32 cannot read directly, so the
  board biases the input to mid-supply (two resistors and a capacitor, counted among the resistors
  and capacitors in section 11) and the static protection on those pins has to allow for it.

### 8.5 Display, LED and button

* **LCD:** a bare 16x2 character LCD on a 16-pin header. The I2C chip that V1 has on a backpack
  (PCF8574) moves onto the board, at the same address, so the config is unchanged. It runs from
  3.3 V, which removes V1's level converter [assumed to work: ESPHome only writes to the LCD].
  One known risk: LCD controllers of this type have weak internal pull-ups to 5 V on their data
  lines, which would pull the 3.3 V chip's pins above its rated maximum. It commonly works but is
  outside the chip's ratings [assumed; the SPLC780 datasheet was not found]. If the bench check
  shows a problem, the fallback is V1's arrangement: the chip at 5 V with a level converter on the
  two I2C lines.
* **Status LED:** a 5 mm or 8 mm through-hole addressable LED on the board, with an unfitted header
  for an external LED. Colour order differs between LED types and must be checked for the part
  chosen; V1's config uses `RGB`.
* **Oops button:** 16 mm, in the faceplate, on a cable. Its LED is switched from 5 V through a
  transistor with a resistor footprint, so 3 V, 5 V and 12 V button LEDs all work (12 V ones
  dimly). V1 required a 3.3 V-drivable LED.

### 8.6 Programming

* USB-C with a USB-serial chip and automatic reset for the first flash, and a BOOT button. USB can
  power the board on the bench without M12 power. (With the dev-board option these are on the dev
  board.) With the surface-mount parts on the front, the USB-C socket sits at the board edge so a
  cable can reach it with the housing open; the BOOT button is behind the faceplate and is only a
  fallback, since automatic reset normally makes it unnecessary.
* A small header on the back with serial, reset and boot lines for debugging.
* **OTA stays the normal update path**, as in V1.

## 9. Firmware impact

Nothing here has been applied to any config; these are proposals.

| Function | V1 pin | V2 pin | Change |
|---|---|---|---|
| Reader data | Wiegand D0 16, D1 4 | option A: the same. Option B: serial on 16. Option C: to be decided | none for A; config change for B; new component for C |
| Card present | 18 | 18 (A and B) | none |
| LCD | 22, 23 | 22, 23 | none |
| Status LED | 27 | 27 | none, except the colour order of the LED fitted |
| Oops button | 32 | 32 | none |
| Oops LED | 5 | 5 | none. GPIO5 is a boot-strapping pin, so the button LED may flicker at power-up; harmless |
| Main relay | 33 | 33 | none |
| Second relay | 14 | 14 | none |
| Tamper switch | 12 | **35** | moved; no config uses it today |
| Current sensor | none | **36** | new; no config uses it today |
| Watchdog kick | none | **25** | new; only if the watchdog is fitted |

**Why the tamper pin moves:** GPIO12 sets the flash voltage when the ESP32 starts, and Espressif's
datasheet says it must be low at power-on [confirmed]. A tamper switch holding it high at power-on
could stop the board booting. GPIO35 is input-only and has no internal pull-up, so the board
provides one.

**With reader option A, the existing `no-current-input.yaml` works unchanged.**

**Config change for reader option B (ID-12LA):**

```diff
-wiegand:
-  - id: keypad
-    d0: GPIO16
-    d1: GPIO4
-    on_tag:
-      - lambda: ESP_LOGI("TAG", "received tag %s", x.c_str());
-      - lambda: |-
-            id(rfid_tag) = x.c_str();
-            ...
-      - script.execute: post_to_mac
+uart:
+  - id: rfid_uart
+    rx_pin: GPIO16
+    baud_rate: 9600
+
+rdm6300:
+  uart_id: rfid_uart
+  on_tag:
+    # rdm6300 fires repeatedly while the card is held; act only on a new tag
+    - if:
+        condition:
+          lambda: 'return to_string(x) != id(rfid_tag);'
+        then:
+          - lambda: ESP_LOGI("TAG", "received tag %u", x);
+          - lambda: |-
+              id(rfid_tag) = to_string(x);
+              ...
+          - script.execute: post_to_mac
```

The number produced is the same decimal ID that the `wiegand` component produces from a 34-bit
frame, so no fob data changes [confirmed from `rdm6300.cpp` and `wiegand.cpp`].

**Reader option C** needs a new ESPHome external component in this repository: drive the EM4095,
decode the card's Manchester-coded frame, check parity, and report card present and card removed
without disturbing the main loop. This is the largest single piece of work in any option and has
not been scoped in detail.

**Later additions** (tamper and current sensing):

```yaml
binary_sensor:
  - platform: gpio
    pin: GPIO35          # tamper switch, M12 pin 5; pull-up resistor is on the board
    name: "Tamper"
    device_class: tamper

sensor:
  - platform: adc
    pin: GPIO36          # current transformer, M12 pins 7 and 8
    id: ct_adc
    attenuation: 12db
    update_interval: never
  - platform: ct_clamp
    sensor: ct_adc
    name: "Machine Current"
    sample_duration: 200ms
    update_interval: 2s
```

## 10. Cost estimates

All figures are per control box, in USD, using the prices in section 11. Board part prices
use the 10-piece price (or the nearest break, as noted in section 11) at every quantity, so the 25
and 50 columns are slightly high for the board. Reader prices use the break shown. The bare-board
price is from a quote for a smaller board (7.4) and will rise a little.

### 10.1 Assembled board, without reader or LCD

| | 10 boards | 25 boards | 50 boards |
|---|---|---|---|
| **Soldered module** (7.2 option 1) | | | |
| Parts on the board | $11.04 | $11.04 | $11.04 |
| Bare board | $1.80 | $1.49 | $1.18 |
| Assembly fees per order, shared | $4.75 | $1.90 | $0.95 |
| Assembly per board | $0.85 | $0.85 | $0.85 |
| **Total** | **$18.44** | **$15.28** | **$14.02** |
| **Plug-in dev board** (7.2 option 2) | | | |
| Parts on the board, including the dev board | $16.56 | $16.56 | $16.56 |
| Bare board | $1.80 | $1.49 | $1.18 |
| Assembly fees per order, shared | $3.52 | $1.41 | $0.70 |
| Assembly per board | $1.35 | $1.35 | $1.35 |
| **Total** | **$23.23** | **$20.81** | **$19.79** |

Fitting the solid-state relay instead of the G5V-1 adds about $0.57 per board, plus one more
Extended part fee of $3.07 per order.

### 10.2 Whole control box, soldered module

The other parts are the same in every case: LCD $2.03, and V1's prices for the button and cover
($5.49), M12 socket and 2 m cable ($25.29) and housing ($9.90, a placeholder: the V2 housing is not
designed), $42.71 in all.

| Reader option | 10 boxes | 25 boxes | 50 boxes | V1 |
|---|---|---|---|---|
| A: V1 Wiegand reader ($6.26) | $67.41 | $64.25 | $62.99 | $67.08 |
| B: ID-12LA ($32.50; $30.88 at 25+) | $93.65 | $88.87 | $87.61 | |
| C: EM4095 on the board ($4.21; $3.96 at 25+) | $65.36 | $61.95 | $60.69 | |

For the plug-in dev board, add $4.79 at 10, $5.53 at 25 and $5.77 at 50.

**Not included:**

* shipping (about $30 to $36 per order for bare boards alone; more with assembly) and any import
  duty
* the unpriced small parts listed in section 11, standoffs, screws and the reset-hole plug
* for option C, getting the EM4095 onto the boards (hand soldering, or JLCPCB's $20 sourcing fee),
  and the firmware work
* build labour, which is where V2 saves most against V1

**Reading the table:** the board itself costs about the same as the V1 parts it replaces ($15.83
for V1's dev board, breakout, level converter and relay module). The reader decides the total:
option B costs about $25 per box more than V1, and options A and C come out at or a little below
V1.

## 11. Draft parts list

LCSC prices are at the 10-piece break unless noted. "Class" is JLCPCB's assembly class: Basic parts
carry no extra fee, each Extended part type carries one. LCSC pages are at
`https://www.lcsc.com/product-detail/<LCSC number>.html`.

### 11.1 On the board

| Function | Part | LCSC | Qty | Unit | Class |
|---|---|---|---|---|---|
| ESP32 module | Espressif ESP32-WROOM-32E-N4 (external antenna: -32UE-N4, C701344, $3.62) | C701341 | 1 | 3.3129 | Extended |
| USB-serial | WCH CH340C | C84681 | 1 | 0.4594 | Extended |
| USB-C socket | Korean Hroparts TYPE-C-31-M-12 | C165948 | 1 | 0.1888 (at 5) | Extended |
| 3.3 V 1 A regulator | Diodes AP7361C-33E-13 | C500795 | 1 | 0.8833 | Extended |
| Reader 3.3 V regulator | AMS1117-3.3 | C6186 | 1 | 0.2032 (at 5) | Basic |
| Reset supervisor | Diodes APX803S-29SA-7 | C143831 | 1 | 0.2862 | Extended |
| External watchdog (**not fitted**) | TI TPL5010DDCR | C473912 | 0 | 0.2727 | Extended |
| LCD I2C chip | NXP PCF8574T/3,518 | C7605 | 1 | 1.7476 | Extended |
| Pilot relay (default) | Omron G5V-1 DC5 | C28695 | 1 | 0.746 | through-hole |
| Pilot relay (alternative, not fitted) | Toshiba TLP241A(TP1,F, surface-mount | C2152214 | 0 | 1.3145 | Extended |
| Relay driver, button LED driver | AOS AO3400A | C20917 | 2 | 0.0786 (at 5) | Basic |
| Reverse-polarity protection | AOS AO3401A | C15127 | 1 | 0.0827 (at 5) | Basic |
| Diodes | JSCJ 1N4148WS | C2128 | 2 | 0.0098 (at 50) | Basic |
| Second-relay gate | SN74LVC1G08DBVR (UMW) | C434068 | 1 | 0.0421 | Extended |
| LED data level shifter | TI SN74AHCT1G125DBVR | C7484 | 1 | 0.1109 (at 5) | Extended |
| Input surge clamp | MDD SMBJ5.0A | C113974 | 1 | 0.0592 | Extended |
| Static protection | Protek SRV05-4-P-T7 | C85364 | 2 | 0.2214 (at 5) | Extended |
| Self-resetting fuse, 1.1 A | Littelfuse 1812L110PR | C163516 | 1 | 0.0529 | Extended |
| Button header; external LED header | JST B4B-XH-A | C144395 | 2 | 0.0522 | through-hole |
| Wiegand reader header (option A) | JST B5B-XH-A | C157991 | 1 | 0.091 (at 5) | through-hole |
| M12 lead terminal, plug half | Cixi Kefa KF2EDGK-3.81-8P | C440864 | 1 | 0.4448 | through-hole |
| BOOT button | XKB TS-1187A-B-A-B | C318884 | 1 | 0.0198 (at 20) | Basic |
| Reset switch, front | C&K PTS645SM702LFS | C285491 | 1 | 0.157 (at 5) | through-hole; **out of stock at LCSC on 2026-12-05** |
| Status LED, 5 mm addressable | Worldsemi WS2812D-F5 | C190565 | 1 | 0.1868 (at 5) | through-hole; **out of stock at LCSC on 2026-12-05** |
| Resistors and capacitors, about 40 | 0603 and 0805 | various | 40 | at most 0.0311 each | Basic |
| **Total** | | | | **11.04** | |

For the dev-board option, remove the ESP32 module, USB-serial chip, USB-C socket, 1 A regulator and
BOOT button (-$4.86) and add two 19-pin sockets (C22373905, $0.1887 each at 5) and an
ESP32-DevKitC-32E or -32UE ($10.00, DigiKey): $16.56.

Not priced: the terminal block's board half, the 16-pin LCD header, the ID-12LA socket, the USB
auto-reset transistors, a USB diode, the bulk capacitor and a ferrite. All are low-cost parts. The
resistor and capacitor line is an upper bound (40 times the dearest one priced).

### 11.2 Off the board

| Item | Unit | Source |
|---|---|---|
| LCD, bare 16x2, 5 V: HS1602A-B | $2.03 at 10, $1.80 at 30 | LCSC C18198249, 407 in stock. Its controller is an SPLC780, which is HD44780-compatible [confirmed from the listing; verify with ESPHome on a sample] |
| LCD, alternative: Adafruit 181 | $8.96 at 10 | adafruit.com |
| Reader option B: ID-12LA | $32.50; $30.88 at 25+ | SparkFun SEN-11827 |
| Reader option C: EM4095HMSO16B | $4.11 at 10; $3.86 at 25 | DigiKey |
| Reader option A: V1 Wiegand reader | $6.26 | V1 table, November 2025, not re-checked |
| Status LED alternatives, packs of 5 | $4.75 (SparkFun COM-12986, 5 mm); Adafruit 1938 and 1734 out of stock | sparkfun.com, adafruit.com |
| 16 mm Oops button and cover | $5.49 | V1 table, not re-checked |
| M12 socket and 2 m cable | $9.80 + about $15.49 | V1 table, not re-checked |
| Housing | $9.90 | V1's printed enclosure, as a placeholder |
| Current transformer, where used | $12.90 to $15.33 | [snapshot] |

DigiKey prices were read from DigiKey's Brazil site, which prices in USD, because digikey.com and
mouser.com blocked automated reading. Recheck all prices before ordering.

## 12. Safety notes for mains switching

These are notes on common practice, **not a certification or compliance claim**.

* **The separate relay or contactor stays mandatory** for any load over 1 A [confirmed by Jason].
  The control box never carries mains.
* Mains enclosure: a listed enclosure with strain relief on every cable, the equipment ground
  carried through and bonded, and relays, contactors and supplies that are listed parts rated for
  the load voltage and the motor's full-load current (motor-rated contacts).
* Switch every ungrounded conductor: both legs on 240 V machines, the hot (never the neutral) on
  120 V machines.
* Where the contactor has a 240 VAC coil, that coil circuit is mains wiring and stays entirely
  inside the mains enclosure, switched by the relay module.
* Label the mains enclosure "controlled by access control; unplug the machine or open the breaker
  before servicing". The access-control relay is **not** a lockout/tagout disconnect.
* The access-control relay is also not an emergency stop. The Oops button is a request to the
  server, not a safety-rated stop; machines that need an E-stop keep their own.

## 13. Open questions and decisions needed

**The four main choices:**

1. **Reader:** which option (A, B or C)? And should the board be laid out for more than one, as
   suggested in 7.1?
2. **ESP32:** soldered module or plug-in dev board (7.2)?
3. **Pilot relay:** G5V-1 by default with a solid-state footprint beside it (7.3), or the other way
   round?
4. **WiFi antenna:** ESP32 on the front of the board, on the back, or an external antenna (7.5)?

**Facts to establish:**

5. How strong is the WiFi signal on existing V1 units mounted on metal machines? ESPHome reports
   it, and it gives a baseline to compare a V2 prototype against (7.5).
6. Does the "Tag in Range" pin on a real ID-12LA work as the datasheet text says?
7. Does the SPLC780-based LCD work with ESPHome's `lcd_pcf8574` driver, and with the I2C chip at
   3.3 V, without its pins being pulled above 3.3 V (8.5)?

**Housing and layout:**

8. Printed housing, or a metal housing with a printed faceplate, or both?
9. Card pocket: reuse V1's laser-cut acrylic pocket unchanged, and how should it fix to the
   faceplate without its screws meeting the board?
10. Mounting: keep V1's 100 mm VESA and AMPS hole patterns on the new housing?
11. Is about 190 x 120 mm an acceptable faceplate size? (How big is the V1 lid?)

**Ordering:**

12. How many boards in the first order? JLCPCB's cheaper assembly service takes at most 50.
13. Is hand-soldering the remaining through-hole parts (10 to 15 minutes per board) acceptable, or is the
    dearer double-sided service preferred (7.4)?

**Smaller items:**

14. Reset button: is it right that it is the only reset button, and that a press opens the relay?
15. Keep the current-sensor input and the unfitted watchdog footprint?
16. Should the external-LED header stay, now that an on-board LED is accepted?

## 14. Next steps

None of these has started, and each needs a decision from section 13 first.

1. Discuss this document and settle the four main choices.
2. Bench checks that need no new board: an ID-12LA on a dev board, and the LCD on 3.3 V I2C.
3. Schematic and board layout, in a new `hardware/v2_mcu/` directory beside `hardware/v1_mcu/`
   (proposed; not created).
4. Hand the board outline and faceplate positions to the enclosure design work.
5. A small prototype order, approved by Jason before it is placed.
6. Prototype tests: relay state through power-up, reset and brown-out; current draw; reader
   behaviour in printed and metal housings; relay contact bounce on a planer; the reset button
   through a printed faceplate; WiFi with both antenna types, with the box held against a steel
   surface.
7. After a working prototype: a "Version 2" section in `hardware.rst`, and a V2 ESPHome config.
