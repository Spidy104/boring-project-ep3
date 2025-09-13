//
// Created by dibo on 13/09/2025.
//

#pragma once

#include <vector>


class FIRFilter {
public:
    // construct from taps (double precision)
    explicit FIRFilter(const std::vector<double>& taps);

    // process a block (append output for given input block)
    // stateful: maintains previous samples internally for continuity
    std::vector<double> process_block(const std::vector<double>& in);

    // process in-place (faster path)
    void process_inplace(double* inout, std::size_t N);

    // reset internal state to zero
    void reset();

    // access taps
    const std::vector<double>& taps() const noexcept { return m_taps; }

private:
    std::vector<double> m_taps;
    std::vector<double> m_state; // size = M-1, stores last M-1 input samples
};
