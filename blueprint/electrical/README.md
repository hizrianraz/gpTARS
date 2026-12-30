# Electrical architecture and hardware schedule

**Design review only.** The complete C03 model includes the front camera and three pack-related groups. The validation path uses an unpowered fixture, an isolated local voice bench, a proposed guarded single-axis rig and a later tethered chassis. Powered testing remains on hold. No fabrication schematic, PCB, battery circuit, protection ratings or measured operating envelope has been released.

## Scope and quantities

| Schedule | What it covers |
|---|---|
| [Hardware](hardware.csv) | 47 design lines covering every C03 group from P01 to P66, plus external equipment |
| [Additional hardware](additional-hardware.csv) | 17 control, protection, measurement and wiring functions within the parent assemblies |
| [Passive fixture](passive-fixture.csv) | 25 lines for the J01-D gauge, reference samples, stand, restraint and inspection |
| [Workshop](workshop.csv) | 29 equipment and supply lines kept separate from installed hardware |

Quantities refer to one study setup. **HOLD** identifies a candidate awaiting evidence. **DESIGN** leaves part selection or a rating unresolved. **SHARED** identifies an allowance already covered elsewhere. **EXCLUDED** preserves an item for comparison or display with zero active use in this study. These are technical release states. No line is cleared for ordering. A set or lot needs a later piece count. A quantity of one envelope describes a rendered group only.

Use the schedule name with every ID. C03 in the hardware table means three conditional additional drives. C03 elsewhere names the visual design. Repeated P numbers indicate shared interfaces. Count the assembly once. Additional hardware rows expand their parent function. Keep external instruments, restraints and workshop stock out of the carried mass.

| Configuration | Quantity basis | Boundary |
|---|---|---|
| Passive gauge | One pin, two 608-2Z bearings, four retaining lips, one rail and one MGN12H block | J01-D governs over earlier fixture counts. The B geometry is a control sample. No drive is present. |
| Voice | V01–V09, one local computer with cooler, storage, microphone array, disconnect and speaker | No motion wiring or active camera in the reference benchmark. Independent acoustic timing remains open. |
| Guarded rig | R01–R15, one supported comparison axis | R12 and R13 require a separate load and containment design. The passive gauge cannot substitute for these. |
| Tethered chassis | C01–C19 plus validated compute, control, power and protection functions | Four drive positions total. The count of three additional drives assumes reuse of R01. If it fails qualification, all four remain to be selected. Reassess single-axis equipment for combined demand. |
| Complete appearance | A01–A04 together with the chassis groups | P36 is visible at the front. P52, P53 and P60 remain pack, management and loom envelopes. Their geometry establishes no active energy source. |

The camera lens in C03 is centered at X 0 and Y 109 mm facing positive Z. The lens mesh spans Z 34.000 to 35.197 mm. Verify the P07 cover opening, manual shutter, sightline and P37 ribbon. The display and camera need separate interface and cable checks. A rendered lens does not imply image capture. The original geometry flags overlap at P18/P52 and P52/P53, routing risk at P27/P60 and P56/P60 and a possible termination at P53/P60. Each needs physical review. The R4 reference mass of 1.60646 kg is an aggregate simulation input. The complete configuration has no verified mass or center of gravity.

## Electrical separation

| Path | Proposed responsibility | Evidence still required |
|---|---|---|
| SUPPLY → monitored interruption → motor branches | Separate protected external source with independent support for the load | Fault current, DC interruption, branch coordination, regeneration, discharge and capture after torque loss |
| Guard, stop and held enable → independent supervisor | Remove permission independently of application software and prevent automatic restart | Feedback from final elements, stuck inputs, loss of supervision, release and restart tests |
| Pico 2 → half-duplex interface → drives | Single motion controller. Operator arm and step require separate edges | Exact bus voltage, direction timing, power-off isolation, bus faults and firmware-specific startup state |
| Pico 2 → one-way isolated UART → Pi | Read-only status for local voice and display | Verify physical UART mapping, default logic levels, isolated supplies and absence of reverse paths through USB, debug or shields |
| Pi → camera, display and audio concepts | Local user interaction only | Independent microphone mute, shutter state, thermal margins, peripheral current and service access |

[Controller I/O](controller-io.csv) gives 23 proposed GPIO assignments or reservations and three supply or reference pins. GP4 carries 115200 8N1 status. GP5 is physically open. GP3 receives independent supervision. GP15 reports fresh loop execution. GP16 requests permission and GP17 observes feedback. A valid request alone cannot enable power. Local voice, inference, UI and telemetry never originate motion permission. A logic reset returns to OFF. Protective reset remains separate and cannot request movement.

[Power domains](power-domains.csv) keeps the auxiliary supervisor, controller, sensor logic, drive supply and Pi supply distinct. The Pi supply reference is a 5.1 V, 5 A profile. Shared peripheral and cooling demand, screen supply, camera interface and amplifier remain to be budgeted under simultaneous load. Verify unpowered interfaces and reverse-feed paths during startup, shutdown and brownout. A software stop or loss of actuator torque can leave a falling load. Independent capture and an appropriate stop strategy remain essential.

## Drive comparison and timing

[Drive comparison](drive-comparison.csv) lists five TTL candidates. The W210-T comparator at 12 V and 2.3 A gives a single catalogue stall product of 27.6 W. Four would give 9.2 A and 110.4 W by arithmetic alone. These values cannot size the supply, harness or protection. Measure simultaneous load, startup, reversal, braking return power and temperature. The T and M variants use different voltage assumptions. Verify actual suffix, connector, configuration retention, automatic torque behavior, firmware revision, present position, limits and watchdog semantics before any powered review.

The best original C03 axis-aligned W210 body comparison leaves a 7.985 mm deficit. R2 proposed an alternative 34 × 46.5 × 28.5 mm envelope. Swing-drive leads, lift crank paths, horn alignment and plug extraction remain open. The smaller alternatives still need load, duty and mounting validation.

[Bus timing](bus-timing.csv) reports 16 synthetic transactions against a 5 ms control interval. At 1 Mbit/s and ten bits per byte, the four-drive baseline uses 180 bytes or 1.80 ms. Three separate diagnostic reads add 198 bytes. Eight more scenario bytes and 1.50 ms of other work bring that case to 5.36 ms. Nine cases exceed the interval and seven remain unproven. Confirm actual response times, turnaround, stuffing, sensor stalls and scheduling. A fresh reply cannot extend an expired planner target.

## Verification and provenance

All ten [electrical verification checks](verification.csv) remain open. Evidence should identify the configuration, instrumentation, timing reference, uncertainties, observed traces and independent reviewer. The planned record includes both electrical interruption and the time and distance to actual rest. Digital fault injection cannot establish stopping distance, protective reliability or a physical safety rating.

| Project record | Basis used here |
|---|---|
| C03 design and MK1 hardware schedule | Group identities, camera geometry, candidate V/R/C quantities and workshop scope |
| R1 architecture | Controller signals, power boundaries, drive comparisons, overlap review and verification checks |
| R2 digital review | Revised J01-D quantities, alternative pocket study, supervisory separation and bus timing |
| R3 session study | Separate microphone readiness, freshness and local voice cancellation |
| R4 simulation | Four-axis interpretation, reference mass and illustrative power model only. The virtual temperature and consumption estimates cannot qualify hardware. |
