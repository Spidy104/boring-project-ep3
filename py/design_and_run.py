# py/design_and_run.py
import numpy as np
import scipy.signal as ss
import matplotlib.pyplot as plt
from scipy.io import wavfile
import os, argparse, time

try:
    import fir_ext
except Exception as e:
    raise RuntimeError("Could not import fir_ext. Build extension first. Error: " + str(e))

def sinc(x): return np.sinc(x)

def design_lp(numtaps, fc, window='hamming'):
    m = (numtaps - 1) / 2.0
    n = np.arange(numtaps)
    h = 2 * fc * sinc(2 * fc * (n - m))
    w = ss.get_window(window, numtaps, fftbins=False)
    h *= w
    h /= np.sum(h)
    return h.astype(np.float64)

def plot_responses(h, fs, prefix):
    w, H = ss.freqz(h, worN=4096)
    freqs = w / (2*np.pi) * fs
    mag = 20*np.log10(np.maximum(np.abs(H), 1e-12))
    plt.figure(figsize=(6,3)); plt.plot(freqs, mag); plt.title("Magnitude (dB)"); plt.xlabel("Hz"); plt.grid(True)
    plt.xlim(0, fs/2); plt.tight_layout(); plt.savefig(prefix + "_freqresp.png"); plt.close()
    plt.figure(figsize=(6,2)); plt.plot(h); plt.title("Impulse h[n]"); plt.tight_layout(); plt.savefig(prefix + "_impulse.png"); plt.close()

def main(args):
    os.makedirs(args.outdir, exist_ok=True)
    fs = args.fs
    fc = args.cutoff / fs
    h = design_lp(args.numtaps, fc, args.window)
    np.savetxt(os.path.join(args.outdir, "coeffs.csv"), h, delimiter=",")
    plot_responses(h, fs, os.path.join(args.outdir, "design"))

    # create a test signal (chord + BPSK style shaped signal)
    t = np.arange(0, 3.0, 1.0/fs)
    chord = 0.3*np.sin(2*np.pi*440*t) + 0.15*np.sin(2*np.pi*660*t) + 0.1*np.sin(2*np.pi*880*t)

    rng = np.random.RandomState(123)
    sps = 24

    # ensure the upsampled (repeated) bit stream covers the entire duration of t
    nbits = int(np.ceil(t.size / sps))
    bits = rng.randint(0, 2, size=nbits) * 2 - 1           # values in {-1, +1}
    up = np.repeat(bits.astype(np.float64), sps)

    # shaping pulse
    pulse = np.ones(7, dtype=np.float64) / 7.0
    shaped_full = np.convolve(up, pulse, mode='same') * 0.6

    # trim/pad shaped to exactly t.size
    if shaped_full.size >= t.size:
        shaped = shaped_full[:t.size]
    else:
        pad_len = t.size - shaped_full.size
        shaped = np.concatenate([shaped_full, np.zeros(pad_len, dtype=np.float64)])

    # debug check of sizes
    print(f"DEBUG sizes -> t: {t.size}, chord: {chord.size}, up: {up.size}, shaped: {shaped.size}")

    x = (chord + shaped).astype(np.float64)

    # write original
    wavfile.write(os.path.join(args.outdir, "input.wav"), fs, np.int16(np.clip(x, -1, 1)*32767))

    # python reference one-shot
    y_py = ss.lfilter(h, 1.0, x).astype(np.float64)
    np.savetxt(os.path.join(args.outdir, "y_py_full.csv"), y_py, delimiter=",")

    # streaming via C++ FIRFilter in chunks
    fir = fir_ext.FIRFilter(h.tolist())  # pybind11 converts vector
    block = args.block
    y_chunks = []
    t0 = time.time()
    for i in range(0, len(x), block):
        blk = x[i:i+block]
        # convert to numpy double C-contiguous
        blk_arr = np.ascontiguousarray(blk, dtype=np.float64)
        out = fir.process_block(blk_arr)   # returns numpy array
        y_chunks.append(np.asarray(out))
    t1 = time.time()
    y_cpp = np.concatenate(y_chunks)
    print(f"C++ streaming time: {t1-t0:.3f}s")

    np.savetxt(os.path.join(args.outdir, "y_cpp_full.csv"), y_cpp, delimiter=",")
    wavfile.write(os.path.join(args.outdir, "y_cpp.wav"), fs, np.int16(np.clip(y_cpp, -1, 1)*32767))
    wavfile.write(os.path.join(args.outdir, "y_py.wav"), fs, np.int16(np.clip(y_py, -1, 1)*32767))

    # === diagnostics & robust comparison ===
    import numpy as _np
    import matplotlib.pyplot as _plt
    from scipy import signal as _sig
    from scipy.io import wavfile as _wavfile
    import os as _os

    # ensure lengths match for initial analysis (we'll handle alignment)
    L_py = y_py.size
    L_cpp = y_cpp.size
    print(f"Lengths: y_py={L_py}, y_cpp={L_cpp}")

    # compute naive RMSE (no alignment)
    def rmse(a, b): return _np.sqrt(_np.mean((a - b)**2))

    common_len = min(L_py, L_cpp)
    rmse_naive = rmse(y_py[:common_len], y_cpp[:common_len])
    print(f"Naive RMSE (trim to min length {common_len}): {rmse_naive:.12f}")

    # 1) Check sample-level stats on first N samples
    N = 64
    print("first samples (py vs cpp):")
    for i in range(min(N, common_len)):
        if abs(y_py[i] - y_cpp[i]) > 1e-6:
            print(f" i={i:4d}  py={y_py[i]: .6e}  cpp={y_cpp[i]: .6e}  diff={y_py[i]-y_cpp[i]: .6e}")
            break
    else:
        print(" first samples match up to 1e-6 (no early large diffs)")

    # 2) Find integer delay by cross-correlation (search window limited for speed)
    # Use a segment with good energy to avoid silence bias: middle chunk
    max_search = 5000  # samples to search for lag (unused but kept for context)
    seg_start = int(common_len * 0.2)
    seg_len = int(min(common_len - seg_start, 40000))
    seg_py = y_py[seg_start:seg_start+seg_len]
    seg_cpp = y_cpp[seg_start:seg_start+seg_len]
    # compute cross-correlation via FFT (fast)
    corr = _sig.correlate(seg_py, seg_cpp, mode='full')
    lags = _np.arange(-len(seg_cpp)+1, len(seg_py))
    best_idx = _np.argmax(corr)
    best_lag = lags[best_idx]
    print(f"Cross-correlation best lag (py - cpp) = {best_lag} samples (positive => py is ahead of cpp)")

    # If best_lag nonzero, try aligning by shifting
    if best_lag > 0:
        a = y_py[best_lag:common_len]
        b = y_cpp[:common_len-best_lag]
        align_note = f"trimmed py by {best_lag} at start"
    elif best_lag < 0:
        lag = -best_lag
        a = y_py[:common_len-lag]
        b = y_cpp[lag:common_len]
        align_note = f"trimmed cpp by {lag} at start"
    else:
        a = y_py[:common_len]; b = y_cpp[:common_len]; align_note = "no shift"

    aligned_rmse = rmse(a, b)
    print(f"Alignment note: {align_note}")
    print(f"Aligned RMSE: {aligned_rmse:.12f}")

    # 3) Detailed statistics on the error
    err = (a - b)
    abs_err = _np.abs(err)
    print(f"Error stats: mean={_np.mean(err):.6e}, std={_np.std(err):.6e}, max={_np.max(err):.6e}, median_abs={_np.median(abs_err):.6e}")

    # 4) Save a WAV of the difference (normalized) for listening
    diff_wav = _np.clip(err / (max(1e-9, _np.max(_np.abs(err)))) * 0.9, -1.0, 1.0)
    _wavfile.write(_os.path.join(args.outdir, "diff_norm.wav"), fs, _np.int16(diff_wav * 32767))

    # 5) Save full plotted diagnostics
    s0 = max(0, seg_start); s1 = min(s0 + 4000, a.size)
    _plt.figure(figsize=(12,4))
    _plt.plot(a[s0:s1], label='y_py (aligned)')
    _plt.plot(b[s0:s1], '--', label='y_cpp (aligned)')
    _plt.plot(err[s0:s1], ':', label='error (py-cpp)')
    _plt.legend(); _plt.title(f"Aligned slice compare (RMSE={aligned_rmse:.3e})"); _plt.tight_layout()
    _plt.savefig(_os.path.join(args.outdir, "aligned_slice_compare.png")); _plt.close()

    # 6) Zoom into the region of max absolute error
    idx_max = int(_np.argmax(abs_err))
    z0 = max(0, idx_max - 64); z1 = min(err.size, idx_max + 64)
    _plt.figure(figsize=(10,3))
    _plt.plot(a[z0:z1], label='y_py')
    _plt.plot(b[z0:z1], '--', label='y_cpp')
    _plt.plot(err[z0:z1], ':', label='error')
    _plt.legend(); _plt.title(f"Zoom at max-err idx {idx_max} (err max={abs_err.max():.3e})"); _plt.tight_layout()
    _plt.savefig(_os.path.join(args.outdir, "zoom_max_err.png")); _plt.close()

    if aligned_rmse < 1e-12:
        print("Aligned signals match to numerical precision — the difference was pure delay/alignment.")
    else:
        print("Aligned signals DO NOT match. See aligned_slice_compare.png and zoom_max_err.png for visual clues.")
        print("Common next steps:")
        print(" - Check C++ filter internal state across blocks (initial zeros? buffer wrap?).")
        print(" - Verify C++ uses same coefficient order and normalization.")
        print(" - Test with deterministic inputs (step, ramp, single-tone, long sine) to isolate error patterns.")
        print(" - Inspect first filter length samples to see boundary behavior.")

    print("Diagnostics saved to:", args.outdir, " (diff_norm.wav, aligned_slice_compare.png, zoom_max_err.png)")

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--fs", type=int, default=48000)
    p.add_argument("--cutoff", type=float, default=3000.0)
    p.add_argument("--numtaps", type=int, default=101)
    p.add_argument("--window", type=str, default="hamming")
    p.add_argument("--outdir", type=str, default="../benchmarks/week3")
    p.add_argument("--block", type=int, default=1024, help="streaming block size for C++ FIR")
    args = p.parse_args()
    main(args)
