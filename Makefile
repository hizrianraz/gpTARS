CXX ?= c++
CXXFLAGS ?= -O3 -Wall -Wextra -pedantic
PYTHON ?= python3
FLAGS = $(CXXFLAGS) -std=c++17 -UNDEBUG

.PHONY: demo test sweep clean chat session soak
demo: build/solver
	$(PYTHON) simulation/run.py
	$(PYTHON) simulation/plot.py

build:
	mkdir -p build

build/solver: simulation/dynamics.cpp | build
	$(CXX) $(FLAGS) $< -o $@

build/%: tests/%.cpp motion/interlock.hpp | build
	$(CXX) $(FLAGS) -Imotion $< -o $@

session:
	$(PYTHON) -B -m gptars

chat:
	$(PYTHON) -B -m gptars --chat

soak:
	$(PYTHON) -B -m unittest discover -s tests -p soak.py -v

test: build/solver build/test build/faults build/observer soak
	./build/test
	./build/faults
	$(PYTHON) ai/test_voice.py
	$(PYTHON) -m unittest discover -s tests -v

sweep: build/solver
	$(PYTHON) simulation/run.py --sweep

clean:
	rm -rf build
