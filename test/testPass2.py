
from src.main import (
    pass1,
    generate_object_program,
    encode_data,
    encode_format1,
    encode_format2,
    encode_format34
)

# Format 1
assert encode_format1("FIX", None) == "C4"
assert encode_format1("FLOAT", None) == "C0"

# Format 2
assert encode_format2("CLEAR", "X") == "B410"
assert encode_format2("COMPR", "A,S") == "A004"
assert encode_format2("SHIFTL", "A,4") == "A403"

# Format 3
symbols = {"TARGET": 0x1006, "FAR": 0x3000}
literals = {}

code, modification = encode_format34(
    "LDA", "TARGET", 0x1003, symbols, literals
)
assert code == "032003"
assert modification is False

# Format 4
code, modification = encode_format34(
    "JSUB", "FAR", 0x1004, symbols, literals,
    extended=True
)
assert code == "4B103000"
assert modification is True

# PC-relative boundaries
symbols = {
    "LOW": 0x1003 - 2048,
    "HIGH": 0x1003 + 2047
}

code, modification = encode_format34(
    "LDA", "LOW", 0x1003, symbols, {}
)
assert modification is False

code, modification = encode_format34(
    "LDA", "HIGH", 0x1003, symbols, {}
)
assert modification is False


# Boundary tests
symbols = {
    "LOW": 0x1003 - 2048,
    "HIGH": 0x1003 + 2047
}

for name in symbols:
    code, modification = encode_format34(
        "LDA", name, 0x1003, symbols, {}
    )
    assert modification is False

print("PC-relative boundary tests passed")

# BASE-relative boundary tests
symbols = {
    "LOW": 0x2000,
    "HIGH": 0x2FFF
}

for name in symbols:
    code, modification = encode_format34(
        "LDA", name, 0x5000, symbols, {},
        base_address=0x2000
    )
    assert modification is False
print("BASE-relative boundary tests passed")

# RSUB
code, modification = encode_format34(
    "RSUB", None, 0x1003, symbols, literals
)
assert code == "4F0000"

# Data encoding
assert encode_data("BYTE", "C'ABC'", {}) == "414243"
assert encode_data("BYTE", "X'F1'", {}) == "F1"
assert encode_data("WORD", "5", {}) == "000005"
assert encode_data("WORD", "-1", {}) == "FFFFFF"

# Complete object program
with open("test/actual/input3.asm", "r") as file:
    source_lines = file.readlines()

SYMTAB, LITTAB, intermediate, startAddress, locctr, length, entry_address = pass1(source_lines)

object_program = generate_object_program(
    intermediate,
    SYMTAB,
    LITTAB,
    startAddress,
    length,
    entry_address
)

assert object_program == [
    "H^COPY  ^001000^000016",
    "T^001000^09^0320030F2003000005",
    "T^00100C^0A^4B1010134F00004F0000",
    "M^00000D^05",
    "E^001000"
]

print("Pass 2 tests passed")
