<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/gptars-porcelain.png">
    <img src="docs/gptars-blue.png" width="256" alt="gpTARS">
  </picture>
</h1>

**gpTARS is an open-source project to build a miniature walking robot that speaks English and Indonesian offline.** The MK1 design has three fixed soles. Its two outer sections lift and swing to take a step. A separate motion controller keeps the voice assistant out of the control loop.

[**Engineering blueprint · 20 sheets**](blueprint/drawings/gpTARS-MK1-C03-Blueprint.pdf) · [Parts viewer](blueprint/drawings/gpTARS-Placement.html) · [Hardware list](blueprint/electrical/hardware.csv) · [Roadmap](docs/roadmap.md)

**Simulation and desktop testing only.** Physical walking and speech on the target Raspberry Pi 5 remain unverified. Fabrication is on hold while we resolve component fit and foot slip. There are no motor drivers, production firmware or fabrication-ready CAD in this repository. Never send simulation traces to actuators.

## Run the walking simulation

On macOS or Linux, use Python 3.10+, Make and a C++17 compiler. After cloning, these checks run offline without a robot, model weights or extra Python packages.

```sh
git clone https://github.com/hizrianraz/gpTARS.git
cd gpTARS
make test
make demo
```

Open `build/trace.svg` to see how far the simulated robot travels in each direction. The demo runs 12 cases and saves the summary in `build/nominal.csv` and the time series in `build/data/`.

![Simulated travel over three two-second cycles, about 38 mm forward and 38 mm in reverse](docs/trace.svg)

## Explore the MK1 design

The [C03 blueprint](blueprint/README.md) maps **66 component groups**. Download the [parts viewer](blueprint/drawings/gpTARS-Placement.html) using **Download raw file** and open it locally. Select **P36** to locate the proposed camera below Console 03 or **P52** to inspect the battery layout.

| Area | What to look for |
| --- | --- |
| [Mechanism and joint gauge](blueprint/mechanical/README.md) | Four drive positions, fixed soles, crank travel and the [unpowered joint gauge](blueprint/analysis/joint.scad) |
| [Power and electronics](blueprint/electrical/README.md) | Separate compute and drive power, [controller signals](blueprint/electrical/controller-io.csv) and the [open verification checks](blueprint/electrical/verification.csv) |
| [Motion control](motion/interlock.hpp) | A desktop model of physical arming, step requests and latched faults. The [fault tests](tests/faults.cpp) exercise 1,280 combinations and timer wrap. |
| [Local voice and Console 03](blueprint/controls/README.md) | Receive-only status, microphone mute, interruption handling and the six display states |

The first prototype will use tethered power. In the proposed battery layout, the pack overlaps both the right contact switch and the management board. The [interface register](blueprint/mechanical/interfaces.csv) lists all 83 pairs under review.

## Try the offline guide

Run `make chat` to ask about the MK1 in English or Indonesian. Begin each line with `en` or `id`. Try a follow-up in a different language, then clear the topic with the last line. Press Ctrl-D to exit.

```text
en memory on
id Berapa resolusi layar?
en Tell me more
id Lupakan
```

The [guide](ai/README.md) answers from project notes. Memory starts off and can hold one topic per session. The microphone and camera stay off.

Run `make session` to replay all six Console 03 states with synthetic audio, interruptions, mute, controller faults and stale telemetry. Use `python3 -B -m gptars --trace` to inspect the display snapshots. The [session](gptars/session.py) only receives controller status and checks permission before each simulated output block.

## Try the one-turn voice client

The [one-turn client](ai/README.md) includes a mock test you can run with `python3 ai/test_voice.py`. To try these examples, first start a compatible local inference server at `http://127.0.0.1:8081/v1/chat/completions` with the model alias `gptars`.

```sh
python3 ai/voice.py --text "How does a fixed sole work?"
python3 ai/voice.py --language id --text "Mengapa robot ini punya tiga kaki?"
```

**Development update.** A separate offline prototype outside this checkout passed 22 synthetic scenarios across all six Console 03 states. The next voice milestone is a 30-minute offline benchmark on a cooled 16 GB Pi 5. The [model comparison tool](docs/model-review.md) can compare two scored runs by language.

## What the simulations show

### Original step comparison

The [simulation runner](simulation/run.py) compares six step profiles in the [physics solver](simulation/dynamics.cpp). In three two-second cycles at a modeled mass of 1.60646 kg, `micro` traveled **38.06 mm** forward with **3.83°** peak tilt. The larger `hero` step traveled **115.49 mm** in the nominal run but passed fewer cases when conditions varied.

| Profile | Swing | Lift | Forward passes | Reverse passes |
| --- | ---: | ---: | ---: | ---: |
| micro | 3.5° | 3 mm | 60/60 | 60/60 |
| tiny | 4° | 3 mm | 58/60 | 59/60 |
| mid | 4.5° | 3 mm | 28/60 | 34/60 |
| calm | 3.5° | 5 mm | 37/60 | 50/60 |
| high_lift | 3.5° | 7 mm | 31/60 | 42/60 |
| hero | 10.5° | 5 mm | 13/60 | 11/60 |

Across the same [60 conditions](simulation/conditions.csv) in each direction, **483 of 720** runs met the [original criteria](docs/simulation.md). All 21 aborts involved `hero` (six forward and fifteen reverse). They count as failures. These numbers describe the model only.

### Glide and longer walks

The later [Glide study](blueprint/controls/glide.csv) checks cable clearance and cumulative foot slip. In three cycles, the nominal forward run covered **27.88 mm** with **0.250 mm** of slip. All six 20-cycle runs exceeded the **1 mm** limit. A run can finish close to its target while the soles slip a little on every step.

## Reproduce the checks

The first two commands use the quick-start tools. The last two use Node.js 22.

| Command | Result |
| --- | --- |
| `make sweep` | Runs 720 cases and writes `build/comparison.csv` and `build/trials.csv`. Compare with the [reference table](docs/comparison.csv). |
| `python3 -B blueprint/check.py` | Checks component placements, hardware references, linkage geometry, control timing and saved results. |
| `node blueprint/analysis/scenarios.cjs` | Reruns 34 Glide scenarios, including drive loss. |
| `node blueprint/analysis/support.cjs` | Trains and evaluates a read-only support estimator on simulated motion. It has no control output. |

For a shorter sweep after `make demo`, run `python3 simulation/run.py --profile micro --sweep`. A focused run replaces the corresponding tables in `build/`.

## Contribute

Start with the [contribution guide](CONTRIBUTING.md). Useful next steps include reproducing the sweep with a different compiler and testing how asymmetric loads affect slip. Use the [bench log](hardware/bench-log.csv) for physical measurements and keep simulated results separate.

## License and credits

The software and documentation in this repository are available under the [MIT License](LICENSE). gpTARS is an independent project.

An earlier visual study adapted the [TARS-AI Community V3 geometry](https://github.com/TARS-AI-Community/TARS-AI/blob/8474aa1c0e68db53443d146940586743e324c9be/3d%20Printer%20Files/tars_v3.step) by Charles-Olivier Dion and contributors ([CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)). That geometry, derived meshes, renders and typeface files are excluded. The experiments here use a project-specific analytical model. External tools and model weights retain their own licenses.
