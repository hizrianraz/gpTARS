# Mechanical blueprint · MK1 C03

**The full assembly is a design reference. The first physical milestone is an isolated, unpowered joint trial.** The 66 model groups show the complete intended configuration, including camera, battery pack, battery management board and loom. The current motion results use an earlier mass model. Manufacturing dimensions, powered travel, payload capacity and battery installation remain open.

Four records answer different engineering questions.

| Record | Scope | Evidence |
|---|---|---|
| C03 Full | Three pods, white shell, cobalt branding, three fixed soles | Nominal geometry and component locations |
| J01-B and R2 J01-D | External left-joint gauge with interchangeable passage samples | Proposed geometry and decision limits |
| R3 | Relative motion between component meshes | Digital intersections and separation bounds |
| R4 | Fixed-sole dynamics and drive-loss scenarios | Simulated positions, forces and timing |

Run `python3 -B check_geometry.py` here with Python 3.10 or newer. The read-only check recomputes planar linkage closure at 741 slide positions, fixture dimensions, illustrative fit margins and register counts. It does not perform a new collision search or accept physical parts.

## 1 · Coordinates and control dimensions

Use millimetres in the C03 model frame. Viewed from the display, +X points right, +Y up and +Z forward. The origin is the intersection of the central symmetry plane, nominal floor plane and pivot-depth plane. The lowest modeled pad face is 0.005 above that floor. Use the [group register](../data/placement.csv) for coordinate references and independently establish physical datums on a specimen. Solver forward, left and up correspond to C03 Z, X and Y. Solver left maps to the viewer’s right.

| Reference feature | Coordinates or size in mm | Design consequence |
|---|---|---|
| Neutral full envelope, X × Y × Z | 250.220 × 254.171 × 69.550 | Includes the camera projection and outboard bearing details |
| Pod centre planes | X = −88.90, 0, +88.90 | Outer centres are 177.80 apart |
| Neutral swing axes | Parallel to X at Y = 212.97, Z = 0 | Translate vertically with their shafts |
| Outer wall against centre | Absolute X = 56.40 against 55.00 | 1.40 nominal opposing-face gap |
| Outer / centre fixed pads | 64.10 / 109.10 wide × 64.90 deep × 3.55 high | Corner plane is 212.965 below neutral pivot |
| Neighbouring foot trim | Inner edge at absolute X = 56.307 against 55.093 | 1.214 nominal X separation before play |
| Lift crank centres | X = ±43.00, Y = 155.77, Z = −17.55 | 23.00 radius, connecting-link planes at X = ±47.50 |
| Camera P36 | Front pupil centreline X = 0, Y = 109.00, face near Z = 35.105 | Five sampled sightlines meet the camera first. Field of view, shutter and fit await verification |
| Proposed right-pod equipment | P52 centre (88.90, 54.90, −3.00), P53 centre (88.90, 57.00, 8.50) | Bounding-box centres only. Mass centres and P60 loom restraint are unknown |

The source-model scale is 0.001 metres per internal unit. Keep the pivot and pad references in the neutral frame when importing. Exploded views separate parts for inspection and give no evidence of insertion clearance.

## 2 · Linkage and motion

For either side let q be shaft rise from neutral. In the YZ plane the crank starts pointing forward. Positive crank parameter b raises the pin. The model applies −b around +X. All trigonometric arguments below are radians.

$$
r=\sqrt{57.2^2+5.45^2},\quad d=\sqrt{(57.2+q)^2+17.55^2}
$$

$$
b=\operatorname{atan2}(57.2+q,17.55)-\arccos\left(\frac{d^2+23^2-r^2}{46d}\right)
$$

The crank pin is at (155.77 + 23 sin b, −17.55 + 23 cos b). The upper eye is at (212.97 + q, 0). Their distance is r. For pusher orientation use atan2 of the Z difference and the Y difference, from lower to upper eye. At q = 0 the crank parameter is zero and the pusher angle is −5.443°. At q = −1.98 and +4.35 the crank parameters are −4.959° and +10.807°. The 4.50 lateral offset between modeled crank and link planes still needs a clevis, pin and retention stack.

For solver swing angle β, outer lift h and centre lift c, the fixed-pad target is

$$
q_{target}=212.97(\cos\beta-1)+32.50|\sin\beta|+h-c.
$$

This compensates the lowest corner of the solver’s rigid contact rectangle. At 3.75° the ideal compensation is 1.670 mm. The corresponding lowest C03 tread vertex needs about 1.591 mm on a level body. Treat the difference as contact-model uncertainty. Keep the pad fixed. Check actual travel over the entire simulation, as linkage quantization, tracking lag and load can move the shaft beyond its target.

## 3 · Interference register and disposition

[interfaces.csv](interfaces.csv) combines 60 static review pairs with 39 motion pairs. Sixteen occur in both sets, giving 83 records. Blank fields indicate no result in that method. The two overlap columns are approximate grouped volume in mm³ at voxel pitches of 0.25 and 0.125 mm. Sensitivity to pitch is especially high at pads and trim. A coincident plug termination or gasket volume can be intentional.

**Ten static conflicts require explicit resolution.**

| Groups | Required evidence |
|---|---|
| P03–P23, P15–P31 | Co-moving wall passage, concentricity, runout, bearing support and tool access |
| P09–P23, P09–P31 | Fixed wall opening through full lift, ligament and guarding |
| P10–P35 | Rail, display, rear connector and fastener extraction space |
| P06–P55, P12–P39, P12–P40, P18–P52 | Separate switch bodies from their grouped leads. Determine overtravel, unloading and service routes |
| P52–P53 | Actual pack enclosure, board standoffs, insulation, spacing and removal path |

R3 examined 1,499 pairs with different rigid motions over −2.90 to +4.50 mm and ±3.75°. Swept boxes separated 1,460 pairs. Of the remaining 39, 21 had separating bounds over the interval and 18 had transverse mesh crossings in sampled poses. Sixteen already crossed at neutral. BOUNDED describes nominal surfaces. CROSSING means an edge pierced another triangle at a sampled position. These methods cannot establish material compliance, containment, cable flexibility or as-built clearance.

The two new crossings are P24–P58 and P32–P58. Both cranks intersect the illustrative torso loom near q = −2.379 mm. The R3 interval search obtained the following conservative stroke subsets for the same upper end of +4.50 mm.

| Requested nominal surface reserve, mm | Lowest bounded slide q, mm |
|---:|---:|
| 0.00 | −2.37 |
| 0.05 | −2.17 |
| 0.10 | −1.98 |
| 0.15 | −1.79 |

R4 trajectory review uses q ≥ −1.98, q ≤ +4.35 and swing magnitude ≤3.60°. The upper and angular bounds include additional stop allowances. The lower limit is based on one illustrative route. A 0.13 mm excess in slide travel margin does not imply the same additional wire clearance. Obtain connector bodies, bend limits, strain relief and the actual deformed loop before adopting a physical trajectory.

## 4 · Proposed assembly and service review

This sequence is a CAD and access review. Missing attachment features, fastener depths, torque specifications, material grades and load ratings prevent a production build sequence.

1. Establish the central rail datum P10 and register P09. Check parallelism and a removable rear service route before placing the lift channels, electronics or covers.
2. Locate P21/P29 and P22/P30 from the same datum. Place cranks, pushers and sliding shafts in paired order. Confirm access to the inner retainer and the withdrawal path of each pin at both ends of lift. Trace P58 through the full crank arc.
3. Verify the separate swing supports and actual bearing reactions on each outer frame. Represent P19/P27 motor connectors and P26/P34 cable bends explicitly. Check that removing a cover leaves the load path intact.
4. Check switch clearance before closing the soles. Preserve the fixed pad backing, bond thickness and corner references. Check P55 speaker removal on the left and P52, P53 and P60 separation on the right. Reserve independent switch travel so the sensor never becomes the structural stop.
5. Place the central computer, storage, cooler and display with their actual connectors. Confirm storage extraction, cooling path and ribbon service slack. Register P36 behind the front opening and verify the optical axis, shutter travel, light leakage and clearance to P07. Recheck the screen through a representative translucent finish coupon under controlled lighting.
6. Recheck mass, balance, seam clearances and pad return after each configuration change. Keep the prior evidence linked to its exact configuration.

## 5 · Load cases before hardware selection

The reference simulation assigns 867.4884 g to the centre and 369.4858 g to each outer body, totaling 1.60646 kg. Its static weight is about 15.75 N at 9.80665 m/s². Weigh the real assemblies independently, including fasteners, bond, wiring and any supported tether portion exactly once. For each rigid body compute its mass centre as Σ(mᵢrᵢ) / Σmᵢ in a common pose, then reconcile with whole-assembly scales and independent balance measurements. Replace any assumed allocations before adding measured camera or pack masses.

| Case | Model evidence or calculation | Missing engineering decision |
|---|---|---|
| Symmetric standing | Compare total reactions with measured weight | Actual pad pressure map, backing deflection and unloaded corner return |
| One pod carrying an eccentric load | Evaluate force times measured perpendicular offset about the bearing and guide | Peak support reactions, bearing life, fastener group and web root strength |
| Three-cycle nominal Glide | 19.47 N peak total normal load, 0.322 / 0.439 N·m peak modeled lift / swing torque | Motor speed–torque curve, thermal duty, gearbox, available supply and real load sharing |
| Loss of drive during swing | At 1.92 s, the simulated run peaks near 49.63 N total normal load. At 2.64 s, sampled planar excursion reaches 4.48 mm after loss | Restraint, impact, braking and isolation validation. These are separate scenarios |
| Extended travel | All six 20-cycle trials exceeded 1 mm accumulated slip, including about 1.665 mm on nominal level ground | Wear, surface variation, thermal drift and cumulative contact error |
| Passive fixture stop | Use measured moving mass, speed, energy absorption distance and eccentricity | Root stress, guide moments, bench uplift, hard-stop compliance and independent capture |

Total simulated ground load is separate from load at any individual bearing, stop or actuator. No structural proof factor or safe working load has been set.

## 6 · J01-D external passive fixture

[fixture.csv](fixture.csv) defines the 56 nominal gauge envelopes, including one removable datum. The fixture uses the same X and Z as C03, with local Y = model Y − 212.97. The fixture identifiers are separate from the robot’s P codes. The table contains box extents or X-axis cylinders centred at local Y = Z = 0. Cylinder diameter is the Y span. Through-bores follow X. The slot is the union of circles swept between the stated Y centres at Z = 0. Motion F is fixed, L translates with the lift, R lifts and swings, and D is present only at supported neutral.

| Fixture feature | Proposed geometry in mm | Review point |
|---|---|---|
| C01, C02, A01/A02 | Base 200 × 200 × 12, column face Z = −80. Overall with feet and cover 264 × 200 × 371.965, width × depth × height | Bench substrate, joint stiffness and anchoring remain unknown |
| C03r and C04–C06 | Candidate 100 long miniature rail on X = −97, one 27 × 45.4 block, installed height 13 | The 7.50 stroke is only 16.5% of block length. Confirm short-stroke lubrication, alignment and independent vertical retention |
| C07, C08, B03 | Adapter 6 thick, 45 reach to moving bar, nominal bar Y = 40 to 50 | Verify fastener and driver access at both ends |
| B04/B05 on C17 | Fork contact heights 37.05 and 54.55. Stops at −2.95 and +4.55 | Check flex under a defined reversing force and retain positive mechanical limits |
| C14/C15 | Shoe faces at Z = ±25.443327. Contact edge Y = −110 relative to the translating pin | Derived from 18 / cos(3.85°) + 110 tan(3.85°). Check edge radius and loaded deflection |
| C16 | Removable 86 × 90 × 18 reference block, top Y = −212.965 | Supported neutral only. Its +Z withdrawal path assumes front panel removal and independent immobilization |
| H01–H06, G01–G05 | Holding mechanism and enclosure reservations | No validated clamp, independent capture, interlock, external manipulation path or impact rating |

The R2 nominal envelope model bounded 1,485 free pairs and 55 neutral datum pairs. Minimum predicted base clearance was 13.35 mm. Maximum fore-aft reach was ±46.68 mm. Hardware, compliance and manufacturing variation were excluded. **Keep physical use on hold** pending independent review of load retention, locking, access protection, attachments and stop loads.

### Bearing and spacer stack

The J08 plain 100 mm pin sits in cheeks centred at X = −102 and −39. The 55.00 inside span captures B08, J07 inner ring, B09, J07b inner ring, B09b, J03 and B10 in that order. Nominal lengths 5.58 + 7 + 13 + 7 + 5.38 + 9 + 8 total 54.96. The 0.04 remaining is a **total** gap. Match the B09b allowance to measured widths. Preserve access to both interior retainers through the open side of the cage before closing the removable cheek.

The proposed pair of 8 × 22 × 7 bearings is spaced 20.00 apart. J07 locates at X = −88.90 in a 7.04 web. J07b floats at −68.90 in a 7.30 ear. Its two lips are secondary capture. Require ≥0.10 each side when centred and strictly positive remaining relief throughout reversal. Resolve lip locks, shield clearance, fillets, ring creep and actual installed fit separately.

The indicative upper axial budget is 0.05 inner stack + 0.05 locator outer gap + 0.06 internal clearance + 0.02 other movement + 0.01 final reading allowance = **0.19 mm**. Independently require assembled web play of 0.02–0.20 mm. The 0.10 ±0.03 combined external collar gap belongs to the plain pin. Exclude that gap only if the cheeks constrain the stack and the pin slides without axial transfer. Full transfer of the 0.13 upper gap would raise the budget to 0.32 mm.

### B control and D trial

Use the B **passage geometry** and D trial on the same D fixture for comparison. The original B gauge had a different support stack. Keep historical B assumptions separate from this paired review.

| Feature | B control | D trial |
|---|---:|---:|
| Fixed slot width and moving round diameter | 29.50 ±0.10 | 30.00 ±0.10 |
| Slot centre ordinates, each ±0.05 | −3.00 and +4.60 | −3.20 and +4.80 |
| Total nominal slot height | 37.10 | 38.00 |
| Nominal top ligament | 6.65 | 6.20 |
| Minimum radial room with Ø28.51 sleeve | 0.445 | 0.695 |
| Assumed fixed residual after 0.430 allocation | +0.015 | +0.265 |
| Assumed moving residual after 0.450 allocation | −0.005 | +0.245 |

The allocations illustrate sensitivity. The B control misses the proposed 0.10 mm reserve under those assumptions. Actual clearance requires measurements. No coupon result authorizes cutting the C03 walls.

### Measurement and evidence plan

[metrology.csv](metrology.csv) contains 58 proposed scalar checks for each geometry. Blank limit cells indicate one-sided bounds. A missing observation or uncertainty leaves the review incomplete. For every two-sided check, require measured value minus positive expanded uncertainty to meet the lower limit and value plus uncertainty to meet the upper limit. Apply the corresponding side for unilateral checks. Report measured differences with their combined uncertainties. The 0.002–0.010 bearing-bore-to-pin and 0.004–0.012 housing-to-bearing clearances are **diametral** matched differences. Demonstrate instrument capability before using those limits.

1. Register one fixture, installation axis, instrument set, calibrations and process lot. Define force, dwell, operator and independent reviewer in advance. Preserve three complete repeat records per specimen, six unique timestamped raw traces in total, including any rejected observations. Do not substitute a passing D record for a failed B run.
2. Record four unloaded sole corners at supported neutral before and after each cycle. Use FL, FR, RL, RR consistently from the display side. Require individual gap and guarded spread ≤0.20 mm and same-corner change plus both reading uncertainties ≤0.10 mm.
3. The free-sweep assessment excludes C16. Cover both approaches to each limit and both swing directions at low, middle and high lift. Record minimum openings through thickness, maximum sleeve diameter, actual endpoint locations and reversal maxima. Reject binding, collar migration, rocking, unintended contact or loss of restraint.
4. For each wall compute half the guarded minimum opening minus half the guarded maximum sleeve diameter. Subtract guarded full-path centre error and any separately unmeasured deflection allowance. Require **≥0.10 mm** remaining. Use distance to the actual capsule centre segment on J01 and to the circle centre on J02. Include end overrun, runout, play and measured flex once. Do not subtract the illustrative allocations again.
5. Require guarded radial reversal ≤0.10 mm, differential bearing motion ≤0.030 mm and actual roll ≤0.10°. At 20 mm span the differential corresponds to about 0.086°. At 64.10 mm sole width a 0.10° roll produces about 0.112 mm corner rise. Check the differential against actual guarded pitch times tan(0.10°). Confirm assembled axial uncertainty ≤0.010 mm, independent freedom at the floating ring and no transfer from the pin.

A complete review still requires actual retained hardware, tolerances, finished materials, bonding process, verified load cases and a separate engineering disposition. These records contain no measured pass.

## Provenance

The earlier visual C03 study adapted [TARS-AI Community V3, revision 8474aa1c0e68](https://github.com/TARS-AI-Community/TARS-AI/tree/8474aa1c0e68db53443d146940586743e324c9be) by Charles-Olivier Dion and contributors under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). The project modified its shell, internals, display, materials and motion. The tables here combine C03 geometry observations, the B gauge concept, R2 fixture and metrology proposals, R3 surface analysis and R4 modeled load cases. Preserve the underlying attribution and license when reusing adapted material.
