# parity_test_debug.py
import sys
import traceback
import numpy as np
from scipy import signal

def run_test():
    try:
        import fir_ext
    except Exception:
        print("ERROR: failed to import fir_ext", file=sys.stderr)
        traceback.print_exc()
        return 2

    print("Imported fir_ext. Available attributes:", dir(fir_ext))

    try:
        h = np.array([0.1, 0.2, 0.3, 0.4], dtype=np.float64)
        x = np.zeros(20, dtype=np.float64); x[0] = 1.0
        y_py = signal.lfilter(h, 1.0, x)

        print("y_py (first 8):", y_py[:8])

        # Try to construct filter
        try:
            fir = fir_ext.FIRFilter(h.tolist())
        except Exception:
            print("ERROR: constructing FIRFilter failed", file=sys.stderr)
            traceback.print_exc()
            return 3

        print("FIRFilter object:", fir)

        y_chunks = []
        block = 5
        for i in range(0, len(x), block):
            chunk = x[i:i+block]
            print(f"processing chunk [{i}:{i+block}] -> length {len(chunk)}")
            try:
                out = fir.process_block(chunk)
            except Exception:
                print(f"ERROR: process_block failed on chunk {i}", file=sys.stderr)
                traceback.print_exc()
                return 4

            print("  returned type:", type(out), "len (if sequence):", getattr(out, "__len__", lambda: "no len")())
            arr = np.asarray(out, dtype=np.float64)
            print("  returned (first 8):", arr[:8])
            y_chunks.append(arr)

        y_cpp = np.concatenate(y_chunks)
        print("y_cpp (first 8):", y_cpp[:8])
        if y_cpp.shape != y_py.shape:
            print("WARNING: shapes differ:", y_cpp.shape, y_py.shape)

        rmse = np.sqrt(np.mean((y_py - y_cpp)**2))
        print("RMSE:", rmse)

        if rmse < 1e-12:
            print("Test PASSED")
            return 0
        else:
            print("Test FAILED: RMSE too large")
            return 5

    except Exception:
        print("ERROR: unexpected exception in test body", file=sys.stderr)
        traceback.print_exc()
        return 9

if __name__ == "__main__":
    code = run_test()
    sys.exit(code)
