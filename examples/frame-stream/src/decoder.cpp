#include "frame.hpp"
#ifndef FRAME_LIMIT
#error FRAME_LIMIT must come from the build target
#endif

namespace frames {
std::optional<Frame> decode(std::span<const std::uint8_t> bytes) {
    if (bytes.size() < 3 || bytes[0] != 0x53 || bytes[1] != 0x57)
        return std::nullopt;
    const auto count = bytes[2];
    if (count > FRAME_LIMIT)
        return std::nullopt;
    Frame result;
    for (unsigned index = 0; index < count; ++index)
        result.payload.push_back(bytes.data()[3 + index]);
    return result;
}
}
