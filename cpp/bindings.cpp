//
// Created by dibo on 13/09/2025.
//
// cpp/bindings.cpp
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>            // automatic conversion for std::vector
#include <pybind11/numpy.h>
#include "fir.hpp"

namespace py = pybind11;

PYBIND11_MODULE(fir_ext, m) {
    m.doc() = "FIRFilter streaming extension";

    py::class_<FIRFilter>(m, "FIRFilter")
        .def(py::init<const std::vector<double>&>(), py::arg("taps"))
        .def("process_block",
             [](FIRFilter &self, const py::array_t<double, py::array::c_style | py::array::forcecast>& arr) {
                 const auto buf = arr.unchecked<1>();
                 std::vector<double> in(buf.shape(0));
                 for (ssize_t i=0;i<buf.shape(0);++i) in[i] = buf(i);
                 const std::vector<double> out = self.process_block(in);
                 py::array_t<double> ret(out.size());
                 auto outbuf = ret.mutable_unchecked<1>();
                 for (ssize_t i=0;i<static_cast<ssize_t>(out.size());++i) outbuf(i) = out[i];
                 return ret;
             }, py::arg("in"))

        .def("process_inplace",
             [](FIRFilter &self, py::array_t<double, py::array::c_style | py::array::forcecast> arr) {
                 auto buf = arr.mutable_unchecked<1>();
                 // copy into temporary std::vector for the C++ API
                 std::vector<double> data(buf.shape(0));
                 for (ssize_t i=0;i<buf.shape(0);++i) data[i] = buf(i);
                 self.process_inplace(data.data(), data.size());
                 for (ssize_t i=0;i<buf.shape(0);++i) buf(i) = data[i];
             }, py::arg("inout"))

        .def("reset", &FIRFilter::reset)
        .def("taps", &FIRFilter::taps);
}
