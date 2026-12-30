# gpTARS MK1 · C03 engineering blueprint

[**Open the 20-sheet A3 blueprint**](drawings/gpTARS-MK1-C03-Blueprint.pdf) · [Download the offline parts viewer](https://raw.githubusercontent.com/hizrianraz/gpTARS/main/blueprint/drawings/gpTARS-Placement.html) · [Browse the hardware schedule](electrical/hardware.csv)

**Design review · 30 December 2026.** The assembly has three fixed soles, four drive positions and a separate local voice computer. All 66 component groups are documented, including the camera below Console 03 and the three battery-related reservations in the right pod. No physical build, powered operation or purchase has been cleared.

For the viewer, save [gpTARS-Placement.html](drawings/gpTARS-Placement.html) as a file and open it in a browser. It works offline. Switch between front, side and plan projections. Each selection links a part to its hardware lines and interface checks. Start with P36 for the camera or P52 for the pack. Use the peer ID to follow a contact into the adjacent assembly.

## What to review

| Sheets | Subject | Source and design records |
| --- | --- | --- |
| 01–03 | Overall dimensions, datums, equipment locations | [Coordinate conventions](mechanical/README.md) · [Positions and sizes](data/placement.csv) |
| 04–05 | Display and camera, battery, audio and service access | [Six proposed replacement volumes](data/alternatives.csv) · [83 interface pairs](mechanical/interfaces.csv) |
| 06–07 | Crank geometry and the external J01-D passive gauge | [Gauge source](analysis/joint.scad) · [56 reference bodies](mechanical/fixture.csv) · [58 proposed measurement criteria](mechanical/metrology.csv) |
| 08–09 | Power interruption, sensing and signal direction | [Electrical design](electrical/README.md) · [Controller I/O](electrical/controller-io.csv) · [Power domains](electrical/power-domains.csv) |
| 10–11 | Timing, offline voice, support estimate and gait | [Controls and AI](controls/README.md) · [34 Glide runs](controls/glide.csv) · [Bus timing](electrical/bus-timing.csv) |
| 12–14 | All 66 neutral placement groups | [Placement data](data/placement.csv) · [Viewer generator](drawings/inspect_parts.py) |
| 15–19 | Candidate hardware and workshop equipment | [Main assemblies](electrical/hardware.csv) · [Subassemblies](electrical/additional-hardware.csv) · [Fixture](electrical/passive-fixture.csv) · [Tools](electrical/workshop.csv) |
| 20 | Verification and release decisions | [Open electrical checks](electrical/verification.csv) · [Mechanical evidence plan](mechanical/README.md) · [Bench log](../hardware/bench-log.csv) |

## Configuration boundaries

| Configuration | Included | Interpretation |
| --- | --- | --- |
| C03 Full | P01–P66. X width 250.220 mm, Y height 254.171 mm, Z depth 69.550 mm | Reference envelope only. Preserve Console 03, the white shell, blue identity and fixed soles. Opaque white is the exterior presentation convention. Translucent white remains the material study for finish coupons. |
| P36 optical reservation | OV5647 centred at X 0 and Y 109 mm, facing +Z | Modelled front opening. Verify the cover, field of view, lens position, optional shutter and CSI route. Live vision remains outside the current software. |
| P52 / P53 / P60 | Proposed three-cell pack, battery management board and loom | Full-layout reservations only. The right switch overlaps the battery and the board overlaps its envelope. The loom needs separation and retention. |
| J01-D | Isolated external gauge for one passive joint | No drive. The comparison coupon, guard, hold, retention and anchoring still require review. |
| First integrated bench concept | Tethered supply, isolated motion supervision, local computing | Keep battery equipment excluded and camera inactive. Replace the legacy regulator, buffer and protection placeholders before detailed design. |

Each placement row gives the centre and spans of a **neutral axis-aligned bounding box**. Dimensions are in millimetres. Compute each limit as centre plus or minus half the span. The decimal places support reproducible comparison and carry no manufacturing tolerance. Coordinates do not specify holes, axis centres, cable paths or mass centroids. The alternate drive, panel and cooler volumes are separate hypotheses. They do not overwrite the base rows.

The movement column uses F for the central frame, L/R for the outer pods and S, C or P followed by the side for translating shafts, cranks or pusher links. The bench disposition identifies retained geometry (PRESERVE), fit work (REWORK), a candidate (CANDIDATE), a placeholder (REPLACE), the camera (RESERVED) or pack equipment (EXCLUDED). Each hardware table defines its own IDs. Do not count repeated references as extra purchases.

## Read the evidence in order

- The [original demonstration](../docs/simulation.md) and its 720-case sweep use earlier profiles and criteria. The 38.06 mm short-step result belongs to that experiment. Its source and baseline tables remain unchanged.
- R2 compared packaging and fixture alternatives and modeled a desktop motion interlock. The proposed STEP deadline is 2.50 s. A complete three-cycle Glide replay takes 4.65 s. A safe mapping between the two remains undefined.
- R3 identified two moving crank-to-loom crossings. The resulting slide screen changes the interpretation of older profiles. The screen depends on a nominal cable route.
- R4 nominal forward Glide produced 27.880 mm travel and 0.250 mm cumulative slip in three cycles. All six 20-cycle scenarios exceeded 1 mm slip. A torque cut during swing return produced the largest sampled planar excursion, 4.483 mm. These cases use an assumed 1.60646 kg mass and 54/23/23 percent allocation to centre and outer pods. The fully equipped configuration needs its own mass, inertia and harness measurements.
- The support diagnostic classified 7,478 of 7,624 held-out synthetic frames correctly, including 156 of 201 transition frames. No AI output can authorize movement. Device latency, audio quality and live vision are unverified.

## Check and reproduce

Run these commands from the repository root. Python 3.10+ and the standard library cover the schedule, geometry, timing and status tests. The existing repository checks also use Make and C++17.

```sh
python3 -B blueprint/check.py
make test
make demo
```

The optional [scenario runner](analysis/scenarios.cjs) and [support experiment](analysis/support.cjs) use [the R4 analytical solver](analysis/physics.js) and Node built-ins. Tested on Node 22.22.3. The first command prints the 34 results. Use `--csv` to print the extended numerical table. The second trains and evaluates the support diagnostic in memory using simulated inputs. Neither talks to hardware or a network. Numerical last digits may depend on the runtime.

```sh
node blueprint/analysis/scenarios.cjs
node blueprint/analysis/support.cjs
```

To regenerate the printable set, install ReportLab in a development environment (tested with 5.0.1). The viewer generator uses only Python's standard library. Both commands replace their own generated files in this checkout.

```sh
python3 -B blueprint/drawings/build.py
python3 -B blueprint/drawings/inspect_parts.py
```

Open [joint.scad](analysis/joint.scad) in OpenSCAD for the separate gauge study. Its local Y origin is the neutral shaft. Keep `datum=false` for moving views. The datum belongs at supported neutral only. This source represents space reservations, with incomplete locks, fasteners, stops and guards. The automated checks cover the numerical envelopes. No CAD-kernel or physical qualification is claimed.

## References and rights

The [repository license](../LICENSE) covers the original documentation, scripts and analytical schematics in this package. The earlier C03 visual study adapted [TARS-AI Community V3 geometry](https://github.com/TARS-AI-Community/TARS-AI/blob/8474aa1c0e68db53443d146940586743e324c9be/3d%20Printer%20Files/tars_v3.step) by Charles-Olivier Dion and contributors under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). Changes included the shell finish, packaging, identity, display and motion. The repository excludes the third-party geometry, derived meshes, renders, original artwork, typeface assets, private records, model weights and recordings.

Primary references for checking individual interfaces include the [Pi 5 product specification](https://www.raspberrypi.com/products/raspberry-pi-5/), [Pico 2 data sheet](https://datasheets.raspberrypi.com/pico/pico-2-datasheet.pdf), [Waveshare display drawing](https://files.waveshare.com/wiki/5inch%20DSI%20LCD%20%28C%29/5inch-DSI-LCD-C.pdf), [ROBOTIS XM430-W210](https://emanual.robotis.com/docs/en/dxl/x/xm430-w210/), [Protocol 2.0](https://emanual.robotis.com/docs/en/dxl/protocol2/), [TI ISO7710](https://www.ti.com/product/ISO7710) and [HSE machinery guidance](https://www.hse.gov.uk/work-equipment-machinery/puwer-overview.htm). These references do not certify this assembly. Confirm revision, fit and applicability separately.

