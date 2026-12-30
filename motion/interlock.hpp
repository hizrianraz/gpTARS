#pragma once
#include <cstdint>
// Hardware-independent review model, not a complete safety controller.
// tick() must run every 5 ms with fresh sensor flags. Only firmware events
// from the physical operator go here. Never parse LLM output into these events.
struct Interlock {
  enum State { OFF, READY, STEP, FAULT };
  enum Event { NONE, ARM_EDGE, STEP_EDGE, STOP, RESET_EDGE };
  struct Input {
    bool chain, held, calibrated, imu_ok, voltage_ok, current_ok, contacts_ok;
    uint32_t age_ms; // age of last valid in-sequence supervisor heartbeat
  };
  State state = OFF;
  uint32_t started = 0;
  bool enable() const { return state == READY || state == STEP; }
  State tick(uint32_t now, Input v, Event e, bool phase_complete = false) {
    const bool ok = v.chain && v.calibrated && v.imu_ok && v.voltage_ok && v.current_ok &&
                    v.contacts_ok && v.age_ms < 150;
    if (state == FAULT) {
      if (e == RESET_EDGE && ok && !v.held)
        state = OFF;
    } else if (e == STOP || (enable() && (!ok || !v.held)))
      state = FAULT;
    else if (state == OFF) {
      if (ok && v.held && e == ARM_EDGE) {
        state = READY;
        started = now;
      }
    } else if (state == READY) {
      if (uint32_t(now - started) >= 3000)
        state = FAULT;
      else if (e == STEP_EDGE) {
        state = STEP;
        started = now;
      }
    } else if (state == STEP) {
      if (uint32_t(now - started) >= 2500)
        state = FAULT;
      else if (phase_complete)
        state = OFF; // verified stable, supported home only
    }
    return state;
  }
};
