#include "frame.hpp"
#include <numeric>

namespace frames {
unsigned total(const Frame& frame) {
    return std::accumulate(frame.payload.begin(), frame.payload.end(), 0u);
}
}
