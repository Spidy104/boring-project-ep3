# FIR Filter Simulation (Python + C++ with pybind11)

This project combines **Python signal design & testing** with a **C++ FIR filter implementation** exposed through [pybind11](https://github.com/pybind/pybind11).  
It's intended to explore FIR filter design, block-based streaming, and performance comparisons between SciPy and native C++.

---

## Features

- **Filter design in Python**: generates low-pass FIR coefficients using windowed sinc.
- **Visualization**: frequency response and impulse plots (`matplotlib`).
- **C++ FIR filter**: implemented in `cpp/fir.cpp`, wrapped via `pybind11`.
- **Streaming processing**: processes data in configurable blocks (simulating real-time).
- **Parity tests**: compares C++ output vs SciPy's `lfilter`.
- **Diagnostics**: computes RMSE, aligns signals, plots differences, and generates WAVs.

---

## Requirements

- Python 3.13+ (virtual environment recommended)
- CMake ≥ 3.14
- A C++20 compiler
- Python dependencies:

```bash
pip install -r requirements.txt
```

---

## Build Instructions

From project root:

```bash
# create and activate virtualenv
python3 -m venv .venv
source .venv/bin/activate

# install dependencies
pip install -r requirements.txt

# build the extension
cmake -S cpp -B cpp/build
cmake --build cpp/build
```

This produces a shared library (`fir_ext`) in the `py/` directory, which Python can import.

---

## Running Experiments

Run the main design + simulation:

```bash
python3 py/design_and_run.py --outdir ../benchmarks/week3
```

### Options:
* `--fs`: sample rate (default 48000 Hz)
* `--cutoff`: cutoff frequency in Hz (default 3000)
* `--numtaps`: number of FIR coefficients (default 101)
* `--window`: window type (default `"hamming"`)
* `--block`: block size for streaming (default 1024)

---

## Output

* CSVs of coefficients and outputs
* Input / output WAV files (`input.wav`, `y_cpp.wav`, `y_py.wav`)
* Diagnostic WAV of the difference (`diff_norm.wav`)
* Plots:
   * Frequency and impulse response
   * Slice comparison of signals
   * Aligned slice comparison
   * Zoom into max error

---

## Development Notes

* Use `pytest -s` to run quick parity tests in `parity_test.py`.
* The C++ filter must maintain state across blocks to match SciPy's one-shot convolution.
* See diagnostic plots (`benchmarks/week3/*.png`) if RMSE is unexpectedly high.

---

## Project Structure

```
fir-filter-sim/
├── cpp/
│   ├── fir.cpp           # C++ FIR filter implementation
│   ├── fir.hpp           # FIR filter header file
│   ├── bindings.cpp      # pybind11 Python bindings
│   ├── CMakeLists.txt    # Build configuration
│   └── build/            # Build artifacts (ignored)
├── py/
│   ├── design_and_run.py # Main experiment script
│   ├── parity_test.py    # Unit tests
│   └── fir_ext.*         # Generated pybind11 extension
├── benchmarks/           # Output directory for results
├── requirements.txt      # Python dependencies
├── .gitignore           # Git ignore rules
└── README.md            # This file
```

---

## License

MIT — free to use, hack, and learn from.
