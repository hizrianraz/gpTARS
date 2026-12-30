#include "interlock.hpp"
#include <cassert>
#include <iostream>
using M = Interlock;
int main() {
  int n = 0;
  M::Input good{true, true, true, true, true, true, true, 0u};
  for (unsigned mask = 0; mask < 128; mask++)
    for (unsigned age : {0u, 149u, 150u, 151u, 5000u})
      for (bool done : {false, true}) {
        M::Input s{bool(mask & 1),  bool(mask & 2),  bool(mask & 4),  bool(mask & 8),
                   bool(mask & 16), bool(mask & 32), bool(mask & 64), age};
        bool ok = mask == 127 && age < 150;
        M m;
        m.tick(0, good, M::ARM_EDGE);
        m.tick(1, good, M::STEP_EDGE);
        assert(m.tick(150, s, M::NONE, done) == (!ok ? M::FAULT : done ? M::OFF : M::STEP));
        n++;
      }
  M m;
  m.tick(UINT32_MAX - 300, good, M::ARM_EDGE);
  m.tick(UINT32_MAX - 100, good, M::STEP_EDGE);
  assert(m.tick(2398, good, M::NONE) == M::STEP);
  assert(m.tick(2399, good, M::NONE) == M::FAULT);
  std::cout << n << " input/age/completion combinations and 32-bit timer wrap passed\n";
}
