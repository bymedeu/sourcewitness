#include "frame.hpp"
#include <string_view>

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    const std::string_view mode = argv[1];
    if (mode == "complete") {
        const std::vector<std::uint8_t> bytes{0x53, 0x57, 2, 4, 9};
        const auto frame = frames::decode(bytes);
        return !frame || frames::total(*frame) != 13;
    }
    if (mode == "header") {
        const std::vector<std::uint8_t> bytes{0, 0, 0};
        return frames::decode(bytes).has_value();
    }
    if (mode == "partial") {
        const std::vector<std::uint8_t> bytes{0x53, 0x57, 2, 4};
        const auto frame = frames::decode(bytes);
        return !frame;
    }
    return 2;
}
