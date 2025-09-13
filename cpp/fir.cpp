//
// Created by dibo on 13/09/2025.
//
// cpp/fir.cpp
#include "fir.hpp"
#include <algorithm>
#include <cstring>
#include <stdexcept>

FIRFilter::FIRFilter(const std::vector<double>& taps)
  : m_taps(taps)
{
    const std::size_t M = m_taps.size();
    if (M == 0) throw std::runtime_error("FIRFilter: empty taps");
    m_state.assign(M - 1, 0.0);
}

std::vector<double> FIRFilter::process_block(const std::vector<double>& in) {
    std::size_t N = in.size();
    std::size_t M = m_taps.size();
    std::vector out(N, 0.0);

    // For each output sample y[n] = sum_{k=0..M-1} h[k] * x[n-k]
    for (std::size_t n = 0; n < N; ++n) {
        double acc = 0.0;
        // previous-state part
        for (std::size_t k = 1; k <= std::min<std::size_t>(m_state.size(), M-1); ++k) {
            if (n < k) {
                // use state[M-1-k + n] => index mapping: older samples first
                std::size_t st_idx = m_state.size() - (k - n);
                acc += m_taps[k] * m_state[st_idx];
            } else break;
        }
        // direct input part
        std::size_t kmax = std::min<std::size_t>(M, n + 1);
        for (std::size_t k = 0; k < kmax; ++k) {
            acc += m_taps[k] * in[n - k];
        }
        out[n] = acc;
    }

    // update state: keep last M-1 samples from (state + input)
    if (!m_state.empty()) {
        std::vector<double> new_state;
        new_state.reserve(m_state.size());
        // append tail of previous state + tail of input
        // Build a combined buffer = (old_state) + in
        std::size_t old = m_state.size();
        std::vector<double> combined;
        combined.reserve(old + N);
        for (double v : m_state) combined.push_back(v);
        for (double v : in) combined.push_back(v);
        // take last `old` entries
        std::size_t start = (combined.size() >= old) ? combined.size() - old : 0;
        for (std::size_t i = start; i < combined.size(); ++i) new_state.push_back(combined[i]);
        m_state.swap(new_state);
    }

    return out;
}

void FIRFilter::process_inplace(double* inout, std::size_t N) {
    const std::vector input_copy(inout, inout + N);
    const auto out = process_block(input_copy);
    std::memcpy(inout, out.data(), sizeof(double) * N);
}

void FIRFilter::reset() {
    std::ranges::fill(m_state, 0.0);
}
