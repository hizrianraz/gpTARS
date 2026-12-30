# C03 control, motion and local AI

**Engineering status — digital evidence only.** The full configuration contains P01 through P66. The model restores the P36 OV5647 camera in the original aperture, P52 proposed 3S pack, P53 battery management board and P60 battery loom. Their presence in CAD establishes neither a working vision system nor a qualified power source. There is no camera capture, image inference or visual navigation in this study. Motion results predate this complete assembly export. The simulated lumped masses, inertia, cable constraints and energy assumptions still need reconciliation with the full configuration.

This chapter separates three evidence sets. R2 covers a desktop interlock and voice benchmark harness. R3 covers fixed-sole motion studies and an offline conversation prototype. R4 covers browser simulation, synthetic turn taking and a learned support estimate. No combined on-device run has been demonstrated.

## Run the public checks

From the repository root with Python 3.10 or newer, run the standard-library tests.

```sh
python3 -B blueprint/controls/review.py
```

[review.py](review.py) checks a synthetic status stream, timing arithmetic, all 34 [Glide summaries](glide.csv) and the classifier counts. It independently applies the screening rules to stored simulation outputs. It does not rerun the physics solver, train a model, read a serial port or emit commands. Six tests should pass. No recordings, prompts, credentials or weights are required.

## Control authority and proposed timing

| Boundary | Responsibilities | Evidence still needed |
|---|---|---|
| Physical controls and independent protection | Local hold, arm, single step, stop, reset, guard and separately supervised power interruption | Independent energy removal, mechanical support, brownout and restart protection |
| Pico 2 candidate | Input snapshot, calibration check, four-axis scheduling, response validation and latched faults | Target firmware, calibrated limits, independent heartbeat source, actual feedback and timing traces |
| Pi 5 status reader | Receive isolated telemetry and timestamp arrival on a monotonic clock | One-way isolation, physical drain, port assignment and absence of backfeed |
| Pi 5 audio and AI | Consented capture, one local response, optional playback and fixed presentation stage | Verified physical mute, cancellation, acoustic timing, offline isolation and temperature |
| Console 03 | Compose display state from fresh readings | No writable controller link, motion credentials, reset action or control output |

The independent chain must be able to inhibit energy even if software stalls. Neither Linux uptime nor a repeating hardware timer demonstrates a healthy controller. The controller cannot infer standstill from a dark rail.

**Proposed 5 ms tick.** Snapshot switch edges, protection inputs, sensor validity and independently sequenced supervisor, drive reply and planner markers. Reject duplicates, impossible timestamps and expired evidence using unsigned 32-bit elapsed time. Evaluate stop, unsafe inputs and elapsed deadlines before completion or a new request. Record first cause plus additional causes. Service the watchdog only after successful monitored work. Queue status every tenth tick and discard a diagnostic update if necessary to avoid blocking. Timing overruns invalidate the run. Keep allocation, blocking I/O and logging outside the critical path.

| State | Entry or progress in the R2 host model | Exit or fault |
|---|---|---|
| OFF | No request. Require supported home, removed load energy, healthy chain, calibration, IMU, source voltage, current, contacts and supervisor. | Hold plus a fresh arm edge enters READY. A held startup level or simultaneous step cannot initiate motion. |
| READY | Already requests permission. Wait for final contact, load voltage, verified drives and fresh response. Consume premature step edges. | A separate step edge after a verified tick enters STEP. The 3,000 ms deadline wins at equality. |
| STEP | Require fresh planner tokens from the next tick onward. Poll responses and heartbeat cannot substitute. | Supported home and completion proof return OFF before 2,500 ms. Missing proof or timeout faults. |
| FAULT | Withdraw request and latch causes. A stop dominates any state. Loss of hold or prerequisites faults enabled states. | New manual reset edge with released controls, health, support, home and confirmed energy removal returns only to OFF. Require a new arm edge. |

OFF and FAULT can both await feedback drop. Unexpected energy blocks re-entry. The four-state report hides READY verification and the drop interval. Software fault history does not survive every reset. Hardware restart prevention remains a design dependency.

The model rejects supervisor age at 150 ms. Synthetic test assumptions use 25 ms planner age, 20 ms response age, 100 ms rise and release windows and a separate 20 ms watchdog transition deadline. These are fault-injection values. In one fixture the last planner update at 55 ms led to a fault at 80 ms while other signals continued. Another independently advanced observer lost permission at 35 ms after its last transition at 15 ms. The host study passed 43 tests including 1,024 combinations of ten prerequisites. Neither test measures stopping.

**Four-axis bus budget.** A hypothetical Protocol 2.0 exchange has 34 group-write bytes, 18 group-read bytes and four replies of 21 payload plus 11 overhead bytes. Three separate diagnostic reads add 198 bytes. At ten wire bits per byte the following margins remain within one hypothetical tick.

| Bit rate | Bytes | Wire ms | Other work ms | Margin ms |
|---:|---:|---:|---:|---:|
| 57,600 | 180 | 31.25 | 0 | −26.25 |
| 1,000,000 | 180 | 1.80 | 0 | 3.20 |
| 1,000,000 | 378 | 3.78 | 0 | 1.22 |
| 1,000,000 | 386 | 3.86 | 1.50 | −0.36 |

The last row assumes eight extra stuffing bytes. Measure actual stuffing, response delay, direction changes, missing replies, sensor traffic and computation before assigning any timing margin. Verify exact device identity, current scaling, power-on torque behavior and fault configuration independently.

## Receive-only status v1 proposal

The candidate link runs from Pico GP4 UART1 TX through one-way isolation to Pi GPIO15 RX. Header assignment needs verification on the chosen OS. At 115,200 bit/s, 8N1, 20 frames/s, a 24-byte frame occupies 2.083 ms and 4.17% of line capacity. No return wire, acknowledgment, remote arming or command format exists.

| Byte offset | Unsigned little-endian field |
|---:|---|
| 0–1 | ASCII GT |
| 2 | Version 1 |
| 3 | OFF 0, READY 1, STEP 2, FAULT 3 |
| 4–7 | Nonzero boot identifier changed each boot |
| 8–11 | Scheduled sequence, increments by one modulo 2³² |
| 12–15 | Controller monotonic milliseconds modulo 2³² |
| 16–19 | Fault mask, nonzero exactly in FAULT |
| 20–23 | CRC-32 over bytes 0–19 using Python zlib conventions |

Bits 0 through 11 denote stop, chain, hold, calibration, IMU, voltage, current, contacts, supervisor, deadline, internal error and final feedback respectively. Reject higher bits. An OFF fixture at boot 7, sequence 12 and tick 500 encodes as `47540100070000000c000000f401000000000000d955bca6`.

Start UNKNOWN after a confirmed transport drain. Require two consecutive valid packets on one boot. Sender intervals must be 40–60 ms and arrivals 20–90 ms. Accumulate `lag = max(0, lag + arrival_interval − sender_interval)`. Refresh display age as lag plus silence. At 250 ms, on invalid frames, clock reversal, restart or sequence loss, latch UNKNOWN. Flush the device and partial bytes before opening a new segment. The test reviews a single drained segment. CRC detects corruption. A one-way reader cannot authenticate the sender or reveal a constant initial delay. The display deadline has no role in physical protection.

## Fixed-sole gait and sensitivity

The virtual plant has a six-degree free base and two outer pods with slide and swing each. The 1 ms integrator uses three rigid bodies, up to twelve corner contacts, unilateral normal impulses, Coulomb friction and 14 contact sweeps by default. Simulated targets update every 10 ms, with a 4,096-count proxy and lift rounded through a crank conversion. The browser stores a frame every 10 ms. Forward, left and up are the solver axes. Solver left appears on the viewer's right in the front view.

For Glide, each segment uses clamped local time u from 0 to 1 and the transition 10u³ − 15u⁴ + 6u⁵. The kinematic slide in mm is 212.97(cos b − 1) + 32.50|sin b| + outer lift − centre lift, with swing b in radians. This is a geometry model. Actual linkage calibration, backlash, pad deformation and cable routing are unresolved.

| Cycle fraction | Virtual phase |
|---|---|
| 0–14% | Raise both outer pods |
| 14–34% | Swing out |
| 34–47% | Lower outer pair |
| 47–60% | Raise centre |
| 60–83% | Return swing |
| 83–97% | Lower centre |
| 97–100% | Hold |

**R3 main comparison.** Each profile had 768 simulated cases across two directions with varied mass, friction, slope, delay, drive and geometric assumptions. Rows share a model and input families. The counts compare hypotheses and cannot estimate physical reliability.

| Profile | Swing ° | Lift mm | Cycle s | Cycles | Within criteria | Peak slip mm |
|---|---:|---:|---:|---:|---:|---:|
| Reference | 3.50 | 3.00 | 2.00 | 3 | 0 / 768 | 1.114 |
| R2 comparison | 3.25 | 2.75 | 2.00 | 3 | 0 / 768 | 0.926 |
| Glide | 2.55 | 2.00 | 1.55 | 3 | 768 / 768 | 0.848 |
| Fine step | 1.75 | 1.80 | 1.80 | 1 | 768 / 768 | 0.289 |
| Wide pivot | 1.15 | 1.90 | 1.80 | 1 | 490 / 768 | 1.480 |
| Small pivot | 0.85 | 1.70 | 1.70 | 1 | 595 / 768 | 0.545 |

Compare minimum slide against the provisional loom screen of −1.98 mm. Both earlier profiles failed that check in all main cases. Glide reached −1.9074 mm, leaving just 0.0726 mm in the slide coordinate. This is not a measured surface clearance. Glide lasts 4.65 s over three cycles, longer than the 2.5 s STEP deadline. There is no validated mapping between a simulated sequence and a controller step. Do not extend the deadline to fit a replay.

The common digital criteria reject abort, clipping, recorded flight, tilt ≥5°, slide outside −2.75 to +4.35 mm, absolute swing above 3.60°, breach of the loom screen or cumulative slip above 1 mm. Straight runs also require travel within 20% of the signed target, absolute yaw below 5° and lateral drift below 10 mm. Fine step uses signed advance 4–7 mm, yaw magnitude below 1° and lateral drift below 1 mm. Pivot trials use direction-adjusted yaw 0.50–2.00° and planar drift at most 1 mm.

**R4 duration and failure study.** The [CSV](glide.csv) contains paired forward and reverse simulation summaries for 17 cases. Angles are in degrees, lengths in mm and times in seconds. Friction, derating and clipped fraction are dimensionless. Slope follows the forward axis even in reverse. Blank cut, crossing or excursion fields mean the corresponding event was absent. The default uses 1.60646 kg, friction 0.65, level floor, 15 ms delay, 0.125° lost motion and 0.70 torque derating. No mass measurement supports that assumption for the complete assembly.

| Observation | Result |
|---|---|
| Nominal three-cycle forward | 27.880 mm travel against 28.522 mm geometric goal, 2.399° peak tilt, 0.250 mm slip |
| Six 20-cycle trials | All exceed 1 mm slip. Range 1.665–2.471 mm across nominal and heavier sloped cases |
| Two uphill stress cases | Approximately 19.52 mm absolute travel against 28.52 mm target |
| Twelve injected torque losses | Maximum sampled planar excursion 4.483 mm after a cut at 2.64 s during swing return |
| Numerical sensitivity | Forward slip at 7, 14 and 28 sweeps was 0.2764, 0.2497 and 0.2481 mm |

Slip integrates normal-load-weighted tangential speed above 1 N total modeled load. Keep its running value across cycles. A cut removes drive torque while contact, gravity and damping continue. Excursion is the greatest sampled planar distance from the cut frame through the remaining simulation. Sampling can miss peaks. No physical braking distance follows. Fourteen rows met all digital criteria, six failed slip alone, two failed progress alone and twelve combined cut, clipping and progress failures. These are selected scenarios.

## Conversation, Console 03 and diagnostics

**Proposed isolated Pi 5, 16 GB.** Separate identities own the receive-only UART, physical mute feedback, audio session, local model, snapshot composer and display. Publish only complete timestamped status snapshots and a fixed voice stage. No transcript enters the controller or console. Keep motion devices inaccessible to audio, inference and display. The chosen OS, read-only model inventory, executable hashes, dependencies, model terms and hardware isolation need separate review. No automatic downloads or cloud fallback.

| Layer | Existing scope and remaining boundary |
|---|---|
| R2 voice candidate | Explicitly consented mono PCM16 at 16 kHz, multilingual whisper.cpp base, loopback llama.cpp with Qwen2.5-1.5B-Instruct Q4_K_M and Piper English or Indonesian output. Check model terms and voice compatibility before use. Hardware latency and intelligibility are unmeasured. |
| R3 host prototype | Bilingual curated retrieval, source references, optional topic memory and bounded response handling. Per-session single-use tickets invalidate late results. Synthetic echo alignment failed at a 32-sample offset. Real room echoes, noise and buffer cancellation remain untested. |
| R4 browser guide | Text intent matching, bilingual facts, limited translations and simulated telemetry. It refuses movement requests. No microphone, live recognition, general language model, tuning or device access. Simulated voice timing uses synthetic signals. |
| Memory and privacy | Default off. Retain one topic code only with opt-in. Forget it on opt-out, user change or invalidated session. Clear visible history separately. Keep any future consent records, transcripts, model logs and audio outside public artifacts. |

**Console priority.** Unknown controller status, motion FAULT or unknown microphone feedback shows Stopped. Confirmed hard mute then takes priority as Muted. An unavailable worker or invalid stage shows Stopped. Otherwise display Standby, Listening, Thinking or Speaking in stage order. Close capture and invalidate queued callbacks on gate loss. Audio silence cannot verify physical mute. Stopped describes a presentation state and cannot certify standstill. The interactive simulator has its own playback states and software controls.

**Learned support diagnostic.** A 195-parameter network uses twelve geometry features over 100 ms, twelve tanh units and three softmax outputs. Force, requested motion and time are excluded from the features. Solver normal forces label the current frame. A centre share above 80% means Centre, below 20% means Outer pair and the rest means Shared. Suppress output for stale data, faults, inadequate history or total modeled load at most 1 N. No permission or support proof uses this estimate.

| Solver label / predicted | Centre | Outer pair | Shared |
|---|---:|---:|---:|
| Centre | 2,674 | 0 | 48 |
| Outer pair | 0 | 2,344 | 71 |
| Shared | 16 | 11 | 2,460 |

Forty training runs, six development runs and 24 held-out runs used disjoint profile names. Held-out accuracy was 7,478 / 7,624 (98.08% rounded directly) versus 97.35% for a fitted geometric rule. At transitions it fell to 156 / 201 (77.61%). Synthetic input rounding lowered a nominal subset from 99.27% to 92.44%. Overlapping frames are correlated. Scores are uncalibrated and do not forecast loss of support.

## Evidence required for the next review

1. Reconcile all 66 groups with measured mass, centre of gravity, harness motion and passive supported joint geometry. Recheck the loom margin and contact model before interpreting longer runs.
2. Independently review load retention, energy isolation and restart inhibition. With outputs inhibited, verify startup, stuck inputs, watchdog freeze, stale replies, feedback mismatch, simultaneous faults and power restoration. Record request, external interruption and actual load state separately.
3. Establish worst-case timing, calibrated sensing and independent stopping evidence under a separately reviewed test plan. Revisit swing return and long-duration slip first. Keep powered motion on hold.
4. Verify offline voice on isolated hardware with consent. The proposed protocol uses 60 alternating English and Indonesian turns at 30 s intervals, a 6 s capture window and independently synchronized acoustic evidence. Report failures, timeouts, aborted attempts, median and p95 end-of-speech to audible response, uncertainty, heat, memory and power flags. Compare changed models separately. No device performance threshold has been established.

Relevant primary references include [Protocol 2.0 framing](https://emanual.robotis.com/docs/en/dxl/protocol2/), [XM430-W210](https://emanual.robotis.com/docs/en/dxl/x/xm430-w210/), [XC330-T288](https://emanual.robotis.com/docs/en/dxl/x/xc330-t288/), [Pi UART configuration](https://www.raspberrypi.com/documentation/computers/configuration.html#configure-uarts), [Pico SDK watchdog](https://www.raspberrypi.com/documentation/pico-sdk/hardware.html#hardware_watchdog), [whisper.cpp](https://github.com/ggml-org/whisper.cpp), [Qwen GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) and [Piper](https://github.com/OHF-Voice/piper1-gpl).
