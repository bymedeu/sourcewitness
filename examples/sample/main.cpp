#include <array>
#include <cstddef>
#include <optional>

std::optional<int> lookup(const std::array<int, 3>& values, std::size_t index)
{
    if (index >= values.size())
        return std::nullopt;
    return values[index];
}

int main()
{
    const std::array<int, 3> values{2, 4, 6};
    return lookup(values, 3).has_value() || lookup(values, 1) != 4;
}
