<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/gptars-porcelain.png">
    <img src="docs/gptars-blue.png" width="256" alt="gpTARS">
  </picture>
</h1>

A miniature walking robot project exploring fixed soles, local voice and independent motion control. The repository includes a reproducible physics experiment, a desktop model of the motion interlock and a one-turn voice client.

![Simulated forward and reverse travel over three two-second cycles](docs/trace.svg)

**Current stage · simulation and software tests.** No physical walk has been verified. This repository contains no motor drivers, production firmware or fabrication-ready CAD. Do not send simulation traces to actuators.

## MK1 engineering blueprint

[**Open the 20-sheet PDF**](blueprint/drawings/gpTARS-MK1-C03-Blueprint.pdf) · [Design index and reproduction instructions](blueprint/README.md) · [Parts viewer](blueprint/drawings/gpTARS-Placement.html)

The C03 design review maps all 66 component groups, including the camera below Console 03. It covers the [fixed-sole mechanism and passive gauge](blueprint/mechanical/README.md), [hardware and power interfaces](blueprint/electrical/README.md) and [local AI and control boundaries](blueprint/controls/README.md). Run `python3 -B blueprint/check.py` from a checkout to check the design records offline.

**Fabrication remains on hold.** The battery layout has unresolved overlaps. All six long Glide trials exceeded the cumulative slip limit. The Glide study is separate from the original demonstration below.

## Run it locally

Use Python 3.10+, Make and a C++17 compiler on macOS or Linux. The simulation and tests use the standard libraries only. No accounts, model downloads or robot are required.

```sh
git clone https://github.com/hizrianraz/gpTARS.git
cd gpTARS
make test
make demo
make sweep
```

| Command | Result |
| --- | --- |
| `make test` | Checks numerical behavior, contact traces, motion faults, timer wrap and mocked voice requests |
| `make demo` | Runs 12 nominal cases and writes `build/trace.svg`, `build/nominal.csv` and time series in `build/data/` |
| `make sweep` | Runs 720 simulations and writes `build/comparison.csv` and `build/trials.csv` |

For a quick sensitivity check after building the solver, run `python3 simulation/run.py --profile micro --sweep`. A focused run replaces the corresponding output tables. All generated results live in `build/`.

## What changes when the step gets bigger?

For three cycles at 1.60646 kg and a two-second period, the nominal short step travels **38.06 mm** forward with **3.83°** peak tilt. The larger step travels 115.49 mm in the nominal run but is much more sensitive to small changes in the model.

| Profile | Swing | Lift | Forward passes | Reverse passes |
| --- | ---: | ---: | ---: | ---: |
| micro | 3.5° | 3 mm | 60/60 | 60/60 |
| tiny | 4° | 3 mm | 58/60 | 59/60 |
| mid | 4.5° | 3 mm | 28/60 | 34/60 |
| calm | 3.5° | 5 mm | 37/60 | 50/60 |
| high_lift | 3.5° | 7 mm | 31/60 | 42/60 |
| hero | 10.5° | 5 mm | 13/60 | 11/60 |

Each row uses the same 60 synthetic conditions in both directions. These counts describe a numerical screen. They cannot predict reliability on a real floor. The larger profile aborted in six forward and fifteen reverse runs.

[Model and criteria](docs/simulation.md) · [Reference results](docs/comparison.csv) · [Input conditions](simulation/conditions.csv)

## Explore the code

- [Physics](simulation/dynamics.cpp) integrates body motion, compliant ground contact, friction and torque-limited drives. [The Python runner](simulation/run.py) defines the experiment.
- [Motion interlock](motion/interlock.hpp) models operator inputs and fault handling on a desktop. [Fault tests](tests/faults.cpp) exercise 1,280 input combinations and unsigned timer wrap.
- [Local voice](ai/README.md) supports English and Indonesian through a separate loopback inference service. It has no motion interface.
- [Bench log](hardware/bench-log.csv) is an empty measurement template. The [build roadmap](docs/roadmap.md) describes the evidence still needed.

## Contribute

See [CONTRIBUTING.md](CONTRIBUTING.md). A useful starting point is to reproduce the reference sweep with another compiler and report changes near the screen boundaries.

## License and credits

The software and documentation in this repository are available under the [MIT License](LICENSE). gpTARS is an independent project.

An earlier visual study adapted the [TARS-AI Community V3 geometry](https://github.com/TARS-AI-Community/TARS-AI/blob/8474aa1c0e68db53443d146940586743e324c9be/3d%20Printer%20Files/tars_v3.step) by Charles-Olivier Dion and contributors ([CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)). That geometry, derived meshes, renders and typeface files are excluded. The experiments here use a project-specific analytical model. External tools and model weights retain their own licenses.
