# MK1 build roadmap

The goal is a supervised, tethered miniature that can walk in both directions and converse offline. The public implementation currently covers simulation and software checks.

| Stage | Next evidence |
| --- | --- |
| Mechanical fit | Measure one unpowered fixed-sole joint. Record dimensions, play, binding, flatness and mass against an engineering drawing. |
| Bench review | Document component ratings, operator controls, independent stop, restraint, instrumentation and fault handling. Review before any powered work. |
| Single axis | Record guarded load, tracking, current, heat and stop behavior under a reviewed plan. |
| Walking | Calibrate the assembled chassis. Repeat both simulation directions with measured inputs before considering supervised restrained trials. |
| Local AI, in parallel | Benchmark offline speech on a cooled Raspberry Pi 5. Record each software and model version, latency, temperature and power events. |
| Integration | Reweigh the final assembly. Repeat the accepted tests with display, mute, fault indication and voice active. Keep physical results separate from simulated results. |

## Boundaries

The interlock header is a desktop state machine for reviewing logic. It has no physical I/O. Its simulated timing values are placeholders. The model checks an operator hold, an arm edge, a separate step edge and independent readiness flags. A fault stays latched until a valid reset with the hold released. This code cannot verify a physical power cut or safe stop.

The voice client cannot signal the interlock. Keep generated text outside the control path. Do not connect motor drivers to either demonstration.

The [bench log](../hardware/bench-log.csv) preserves earlier linkage fields. Use N/A for details that do not apply to a fixed sole. Include the configuration revision, units, test conditions and any failed trials. Exclude personal contact information, serial numbers and secrets from public reports.
