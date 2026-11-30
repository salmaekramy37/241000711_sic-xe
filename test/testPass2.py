from src.main import (
    pass1,
    generate_object_program,
    encode_data,
    encode_format1,
    encode_format2,
    encode_format34,
    encode_instructions
)

#format 1 test
assert encode_format1("FIX", None) == "C4"
assert encode_format1("FLOAT", None) == "C0"

#format 2 test
assert encode_format2("CLEAR", "X") == "B410"
assert encode_format2("COMPR", "A,S") == "A004"
assert encode_format2("ADDR", "A,X") == "9001"
assert encode_format2("TIXR", "T") == "B850"
assert encode_format2("SHIFTL", "A,4") == "A403"
assert encode_format2("SVC", "5") == "B050"


# Format 3: different addressing modes

symbols = {
    "TARGET": 0x1006,
    "FAR": 0x3000
}
literals = {}
code, modification = encode_format34(
    "LDA", "TARGET", 0x1000, 0x1003, symbols, literals
)
assert code == "032003"
assert modification is False

code, modification = encode_format34(
    "LDA", "#5", 0x1000, 0x1003, symbols, literals
)
assert code == "010005"

code, modification = encode_format34(
    "LDA", "@TARGET", 0x1000, 0x1003, symbols, literals
)
assert code == "022003"

code, modification = encode_format34(
    "LDA", "TARGET,X", 0x1000, 0x1003, symbols, literals
)
assert code == "03A003"

code, modification = encode_format34(
    "LDA", "FAR", 0x1000, 0x1003,
    symbols, literals, base_address=0x2FF0
)
assert code == "034010"


#format 4 
code, modification = encode_format34(
    "JSUB", "FAR", 0x1000, 0x1004,
    symbols, literals, extended=True
)
assert code == "4B103000"
assert modification is True


# RSUB
code, modification = encode_format34(
    "RSUB", None, 0x1000, 0x1003, symbols, literals
)
assert code == "4F0000"

print("Pass 2 Format 1, 2, 3 and 4 tests passed")


#encoding instructions from intermediate records
intermediate = [
    {
        "address": 0x1000,
        "operation": "LDA",
        "operand": "TARGET"
    },
    {
        "address": 0x1003,
        "operation": "CLEAR",
        "operand": "X"
    },
    {
        "address": 0x1005,
        "operation": "+JSUB",
        "operand": "ROUTINE"
    },
    {
        "address": 0x1009,
        "operation": "BASE",
        "operand": "FAR"
    },
    {
        "address": 0x1009,
        "operation": "LDA",
        "operand": "FAR"
    },
    {
        "address": 0x100C,
        "operation": "NOBASE",
        "operand": None
    }
]
symbols = {
    "TARGET": 0x1006,
    "ROUTINE": 0x3000,
    "FAR": 0x2FF0
}
literals = {}
results = encode_instructions(intermediate, symbols, literals)
assert results[0]["object_code"] == "032003"
assert results[1]["object_code"] == "B410"
assert results[2]["object_code"] == "4B103000"
assert results[2]["modification"] is True
assert results[3]["object_code"] == "034000"

print("Instruction integration tests passed")

#data encoding tests
assert encode_data("BYTE", "C'ABC'", {}) == "414243"

assert encode_data("BYTE", "X'F1'", {}) == "F1"

assert encode_data("WORD", "5", {}) == "000005"
assert encode_data("WORD", "100", {}) == "000064"
assert encode_data("WORD", "-1", {}) == "FFFFFF"

literal_table = {
    "=C'EOF'": {
        "address": 0x1000,
        "value": "EOF",
        "length": 3
    }
}

assert encode_data("LITERAL", "=C'EOF'", literal_table) == "454F46"

literal_table["=X'05'"] = {
    "address": 0x1003,
    "value": "05",
    "length": 1
}

assert encode_data("LITERAL", "=X'05'", literal_table) == "05"

print("Pass 2 data encoding tests passed")


#complete object program test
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
# for record in object_program:
#     print(record)

# assert object_program[0].startswith("H^COPY")
# assert object_program[-1] == "E^001000"
# assert any(record.startswith("T^") for record in object_program)
# assert any(record.startswith("M^") for record in object_program)
assert object_program == [
    "H^COPY  ^001000^000016",
    "T^001000^09^0320030F2003000005",
    "T^00100C^0A^4B1010134F00004F0000",
    "M^00000D^05",
    "E^001000"
]

print("Complete object program test passed")