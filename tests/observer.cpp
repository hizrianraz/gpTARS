// Fixed desktop-only operator script. There is no input stream from the observer.
#include "interlock.hpp"
#include <iostream>

int main() {
  using M = Interlock;
  M model;
  for (uint32_t ms = 0; ms < 5000; ms += 5) {
    const bool held = (900 <= ms && ms < 1600) || (2000 <= ms && ms <= 4000);
    M::Input in{true, held, true, true, true, true, true, 0};
    auto event = M::NONE;
    switch (ms) {
    case 900:
    case 1400: // Re-arming during a latched fault must fail.
    case 2000:
      event = M::ARM_EDGE;
      break;
    case 1000:
    case 2100:
      event = M::STEP_EDGE;
      break;
    case 1300:
      event = M::STOP;
      break;
    case 1500: // Held, so the reset must fail.
    case 1900:
      event = M::RESET_EDGE;
      break;
    }
    const auto state = model.tick(ms, in, event, ms == 4000);
    std::cout << ms << ' ' << state << ' ' << model.started << ' ' << model.enable() << '\n';
  }
}
