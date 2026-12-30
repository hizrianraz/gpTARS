# Contributing to gpTARS

Please open an issue for changes to model assumptions or hardware scope. For a focused fix, fork the repository, create a branch and open a pull request against main.

1. Run `make test` and `make demo` from a clean checkout.
2. For physics changes run `make sweep` and explain any differences from [the reference table](docs/comparison.csv). Include OS, compiler version, affected case IDs and a minimal reproduction.
3. Keep nominal examples, simulated sweeps and physical measurements clearly labeled. Include aborts in the denominator. Explain any changes to the screening criteria.
4. Keep AI output separate from physical control. Use mocks in automated tests.
5. Submit only work that you can distribute under the project license. Leave out private data, secrets, recordings, third-party meshes, proprietary fonts and model weights.

New test cases are particularly welcome for asymmetric mass distributions, convergence across time steps and voice failures. For a documentation-only change, check relative links and examples.
