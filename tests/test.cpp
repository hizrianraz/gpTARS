#include "interlock.hpp"
#include <cassert>
#include <iostream>
int main() {
  using M = Interlock;
  M::Input good{true, true, true, true, true, true, true, 0};
  for (int i = 0; i < 8; i++) {
    M m;
    auto v = good;
    switch (i) {
    case 0:
      v.chain = false;
      break;
    case 1:
      v.held = false;
      break;
    case 2:
      v.calibrated = false;
      break;
    case 3:
      v.imu_ok = false;
      break;
    case 4:
      v.voltage_ok = false;
      break;
    case 5:
      v.current_ok = false;
      break;
    case 6:
      v.contacts_ok = false;
      break;
    case 7:
      v.age_ms = 150;
      break;
    }
    assert(m.tick(0, v, M::ARM_EDGE) == M::OFF);
    assert(m.tick(1, good, M::STEP_EDGE) == M::OFF);
    assert(m.tick(2, good, M::ARM_EDGE) == M::READY);
    assert(m.tick(3, good, M::STEP_EDGE) == M::STEP);
    assert(m.tick(4, v, M::NONE, true) == M::FAULT && !m.enable());
    assert(m.tick(5, good, M::ARM_EDGE) == M::FAULT);
    assert(m.tick(6, good, M::RESET_EDGE) == M::FAULT);
    v = good;
    v.held = false;
    assert(m.tick(7, v, M::RESET_EDGE) == M::OFF);
  }
  M m;
  m.tick(0, good, M::ARM_EDGE);
  assert(m.tick(3000, good, M::STEP_EDGE) == M::FAULT);
  m = M{};
  m.tick(0, good, M::ARM_EDGE);
  m.tick(10, good, M::STEP_EDGE);
  assert(m.tick(2510, good, M::NONE, true) == M::FAULT);
  m = M{};
  m.tick(0, good, M::ARM_EDGE);
  m.tick(10, good, M::STEP_EDGE);
  assert(m.tick(1000, good, M::NONE, true) == M::OFF);
  assert(m.tick(1005, good, M::STEP_EDGE) == M::OFF);
  m.tick(1010, good, M::ARM_EDGE);
  assert(m.tick(1015, good, M::STOP) == M::FAULT);
  std::cout << "Motion interlock model passed\n";
}
