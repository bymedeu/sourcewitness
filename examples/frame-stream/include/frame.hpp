#pragma once
#include <cstdint>
#include <optional>
#include <span>
#include <vector>

namespace frames {
struct Frame { std::vector<std::uint8_t> payload; };
std::optional<Frame> decode(std::span<const std::uint8_t> bytes);
unsigned total(const Frame& frame);
}
