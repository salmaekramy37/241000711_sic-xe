

OPTAB = {
    "FIX": ("C4", 1),
    "FLOAT": ("C0", 1),
    "HIO": ("F4", 1),
    "NORM": ("C8", 1),
    "SIO": ("F0", 1),
    "TIO": ("F8", 1),

    "ADDR": ("90", 2),
    "CLEAR": ("B4", 2),
    "COMPR": ("A0", 2),
    "DIVR": ("9C", 2),
    "MULR": ("98", 2),
    "RMO": ("AC", 2),
    "SHIFTL": ("A4", 2),
    "SHIFTR": ("A8", 2),
    "SUBR": ("94", 2),
    "SVC": ("B0", 2),
    "TIXR": ("B8", 2),

    "ADD": ("18", 3),
    "ADDF": ("58", 3),
    "AND": ("40", 3),
    "COMP": ("28", 3),
    "COMPF": ("88", 3),
    "DIV": ("24", 3),
    "DIVF": ("64", 3),
    "J": ("3C", 3),
    "JEQ": ("30", 3),
    "JGT": ("34", 3),
    "JLT": ("38", 3),
    "JSUB": ("48", 3),
    "LDA": ("00", 3),
    "LDB": ("68", 3),
    "LDCH": ("50", 3),
    "LDF": ("70", 3),
    "LDL": ("08", 3),
    "LDS": ("6C", 3),
    "LDT": ("74", 3),
    "LDX": ("04", 3),
    "MUL": ("20", 3),
    "OR": ("44", 3),
    "RD": ("D8", 3),
    "RSUB": ("4C", 3),
    "STA": ("0C", 3),
    "STB": ("78", 3),
    "STCH": ("54", 3),
    "STL": ("14", 3),
    "STS": ("7C", 3),
    "STSW": ("E8", 3),
    "STT": ("84", 3),
    "STX": ("10", 3),
    "SUB": ("1C", 3),
    "TD": ("E0", 3),
    "TIX": ("2C", 3),
    "WD": ("DC", 3),
}
def parse_line(line):
    line = line.rstrip("\r\n")
    if line.strip() == "":
        return None
    if line.startswith("."):
        return None

    parts = line.split(maxsplit=2)

    if line[0].isspace():
        label = None
        operation = parts[0]
        operand = parts[1] if len(parts) > 1 else None
    else:
        label = parts[0]
        operation = parts[1] if len(parts) > 1 else None
        operand = parts[2] if len(parts) > 2 else None

    return label, operation, operand


def pass1(lines):
    SYMTAB = {}
    intermediate = []
    startAddress = 0
    locctr = 0

    for line in lines:
        result = parse_line(line)
        if result is not None:
            label, operation, operand = result
            if operation == "START":
                startAddress = int(operand, 16)
                locctr = startAddress
                if label:
                    SYMTAB[label] = locctr
                print("Starting address:", hex(startAddress))

            else:
                if label:
                    SYMTAB[label] = locctr
                if operation in OPTAB:
                    opcode, instruction_format = OPTAB[operation]
                    print(hex(locctr), operation)
                    locctr += instruction_format
                elif operation == "RESW":
                    print(hex(locctr), operation, operand)
                    locctr += 3 * int(operand)
                elif operation == "RESB":
                    print(hex(locctr), operation, operand)
                    locctr += int(operand)
                elif operation == "WORD":
                    print(hex(locctr), operation, operand)
                    locctr += 3
                elif operation == "BYTE":
                    print(hex(locctr), operation, operand)
                    if operand.startswith("C'") and operand.endswith("'"):
                        locctr += len(operand) - 3
                    elif operand.startswith("X'") and operand.endswith("'"):
                        locctr += (len(operand) - 3) // 2
                    else:
                        print("Invalid BYTE operand:", operand)
                elif operation == "END":
                    print("Program ends at:", hex(locctr))
                else:
                    print(operation, "not found in OPTAB")
    length = locctr - startAddress

    return SYMTAB, intermediate, startAddress, locctr, length


if __name__ == "__main__":

    filename = "test/actual/input2.asm"

    with open(filename, "r") as file:
        lines = file.readlines()

    SYMTAB, intermediate, startAddress, locctr, length = pass1(lines)

    print("Program length:", hex(length))
    print("SYMTAB:", SYMTAB)

