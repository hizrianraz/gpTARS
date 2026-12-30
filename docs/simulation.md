# Fixed-sole experiment

## Reproduction

From the repository root, run `make test`, `make demo` and `make sweep`. Compare the aggregate results with `diff -u docs/comparison.csv build/comparison.csv`. The reference was generated on macOS with a C++17 compiler at -O3. Changes in floating-point evaluation can affect contact transitions and borderline cases. Report the compiler and changed case IDs with a discrepancy.

The solver uses ten generalized velocities. Six describe the free body and two per outer pod model slide and swing. The nominal torso center is 105 mm above the floor. The center carries 54% of total mass and each outer pod carries 23% before skew. The experiment fixes the sole to its pod. In the source, E=0 selects this configuration and smart=1 selects the higher torque drive approximation.

Each pod has four contact corners. At each 1 ms step the solver builds a mass matrix, applies gravity and bounded drive torques, and iterates contact impulses 14 times. Tangential impulses are projected onto a friction disk. The gait sets joint targets. Torso travel emerges from integration. A 400 ms settling interval precedes three two-second cycles and a 550 ms hold. Traces sample every 10 ms. Summary peaks use the integration steps.

## How to read a run

- In the nominal trace files, t is seconds relative to the start of the command. Position x, y, z is in metres, with x forward, y left and z up. The next nine entries describe the torso basis. The displacement figure uses the first six seconds after settling.
- liftL and liftR use metres. swingL and swingR use radians. The ref columns are simulated joint targets. forceL, forceC and forceR are upward forces in newtons. TL, SL, TR and SR are shaft torques in N·m. Tilt uses degrees, slip metres and positive mechanical work joules.
- The summary reports signed displacement after settling in millimetres. An aborted trial only covers its simulated interval. The terminal two digits in a sweep ID give the zero-based row index in [conditions.csv](../simulation/conditions.csv).
- The 60 frozen input rows vary friction coefficient, fore-aft offset and torso height in metres, mass skew, drive derating, per-corner stiffness in N/m, slope in degrees, latency in seconds, backlash in degrees, gain scale and initial tilt in degrees. The legacy err column is inactive for a fixed sole.

## Numerical screen

A trial passes only when all of these conditions hold.

- Integration completes without an abort.
- Peak tilt and absolute final yaw are each below 5°.
- Absolute lateral drift is below 10 mm.
- Signed travel differs from the signed kinematic goal by at most the greater of 3 mm or 20% of the goal magnitude.
- Maximum positive slide is below 16.005 mm.

The solver aborts at 25° tilt or more, either absolute slide above 20 mm, or torso center height below 50 mm. These are numerical cutoffs. They do not specify a physical controller.

The solver omits flexible frames, hard end-stop impacts, cable forces, active balancing and heating. Actual friction, center of mass, drive response and actuator margins remain unmeasured. The 60 conditions are a small matched sample, and the profiles were explored on related inputs. Counts are unsuitable as population success probabilities.
