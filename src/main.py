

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
    "MULF": ("60", 3),
    "SUBF": ("5C", 3),
    "LPS": ("D0", 3),
    "SSK": ("EC", 3),
    "STF": ("80", 3),
    "STI": ("D4", 3)

}

def add_literal(LITTAB, literal):
    if literal in LITTAB:
        return
    if literal.startswith("=C'") and literal.endswith("'"):
        value = literal[3:-1]
        length = len(value)
    elif literal.startswith("=X'") and literal.endswith("'"):
        value = literal[3:-1]
        if len(value) == 0 or len(value) % 2 != 0:
            raise ValueError("Invalid hexadecimal literal: " + literal)
        try:
            int(value, 16)
        except ValueError:
            raise ValueError("Invalid hexadecimal literal: " + literal)
        length = len(value) // 2
    else:
        raise ValueError("Invalid literal: " + literal)

    LITTAB[literal] = {
        "address": None,
        "value": value,
        "length": length
    }


def allocate_literals(LITTAB, locctr, intermediate):
    for literal, info in LITTAB.items():
        if info["address"] is None:
            info["address"] = locctr
            intermediate.append({
                "address": locctr,
                "label": None,
                "operation": "LITERAL",
                "operand": literal
            })
            locctr += info["length"]

    return locctr


def parse_line(line):
    line = line.rstrip("\r\n")

    if not line.strip() or line.lstrip().startswith("."):
        return None
    
    parts = line.split(maxsplit=2)

    if line[0].isspace():
        label = None
        operation = parts[0].upper()
        operand = parts[1] if len(parts) > 1 else None
    else:
        label = parts[0]
        operation = parts[1].upper() if len(parts) > 1 else None
        operand = parts[2].strip() if len(parts) > 2 else None

    if operation is None:
        raise ValueError("Missing operation: " + line)

    return label, operation, operand


def pass1(lines):
    SYMTAB = {}
    LITTAB = {}
    intermediate = []
    startAddress = 0
    locctr = 0
    first_executable_address = None
    entry_address = None
    start_found = False
    end_found = False

    for line_number, line in enumerate(lines, start=1):
        result = parse_line(line)
        if result is None:
            continue
        label, operation, operand = result

        if operation == "START":
            if start_found:
                raise ValueError("Multiple START statements")
            if intermediate:
                raise ValueError("START must be the first statement")
            if operand is None:
                raise ValueError("START requires an address")
            try:
                startAddress = int(operand, 16)
            except ValueError:
                raise ValueError("Invalid START address")

            if not 0 <= startAddress <= 0xFFFFF:
                raise ValueError("START address out of range")

            locctr = startAddress
            start_found = True
            if label:
                if label in SYMTAB:
                    raise ValueError("Duplicate symbol: " + label)
                SYMTAB[label] = locctr

            intermediate.append({
                "address": locctr,
                "label": label,
                "operation": operation,
                "operand": operand
            })

            continue
        line_address = locctr

        if operation == "END":
            locctr = allocate_literals(
                LITTAB, locctr, intermediate
            )
            if operand:
                if operand not in SYMTAB:
                    raise ValueError(
                        "Undefined END symbol: " + operand
                    )
                entry_address = SYMTAB[operand]
            else:
                entry_address = first_executable_address

            intermediate.append({
                "address": line_address,
                "label": label,
                "operation": operation,
                "operand": operand
            })

            end_found = True
            break
        if label:
            if label in SYMTAB:
                raise ValueError("Duplicate symbol: " + label)
            SYMTAB[label] = locctr

        intermediate.append({
            "address": line_address,
            "label": label,
            "operation": operation,
            "operand": operand
        })
        extended = operation.startswith("+")

        if extended:
            mnemonic = operation[1:]
        else:
            mnemonic = operation

        if mnemonic in OPTAB:
            opcode, instruction_format = OPTAB[mnemonic]
            if extended and instruction_format != 3:
                raise ValueError(
                    "Extended format is only allowed for format 3 instructions"
                )

            instruction_size = instruction_format
            if extended:
                instruction_size = 4
            if operand:
                literal_operand = operand.split(",")[0].strip()
                if literal_operand.startswith("="):
                    add_literal(LITTAB, literal_operand)

            if first_executable_address is None:
                first_executable_address = locctr

            locctr += instruction_size

        elif operation == "WORD":
            if operand is None:
                raise ValueError("WORD requires an operand")

            locctr += 3

        elif operation == "BYTE":

            if operand is None:
                raise ValueError("BYTE requires an operand")

            if operand.startswith("C'") and operand.endswith("'"):

                value = operand[2:-1]
                locctr += len(value)

            elif operand.startswith("X'") and operand.endswith("'"):

                value = operand[2:-1]

                if len(value) == 0 or len(value) % 2 != 0:
                    raise ValueError("Invalid BYTE hexadecimal constant")

                try:
                    int(value, 16)
                except ValueError:
                    raise ValueError("Invalid BYTE hexadecimal constant")

                locctr += len(value) // 2

            else:
                raise ValueError("Invalid BYTE operand: " + operand)

        elif operation == "RESW":

            if operand is None:
                raise ValueError("RESW requires an operand")

            count = int(operand)

            if count < 0:
                raise ValueError("RESW cannot be negative")

            locctr += 3 * count

        elif operation == "RESB":

            if operand is None:
                raise ValueError("RESB requires an operand")

            count = int(operand)

            if count < 0:
                raise ValueError("RESB cannot be negative")

            locctr += count

        elif operation == "LTORG":

            locctr = allocate_literals(
                LITTAB, locctr, intermediate
            )

        elif operation == "BASE":

            if operand is None:
                raise ValueError("BASE requires an operand")

        elif operation == "NOBASE":
            pass

        else:
            raise ValueError(
                f"Line {line_number}: Unknown operation {operation}"
            )

        if locctr > 0x100000:
            raise ValueError(
                f"Line {line_number}: Program exceeds SIC/XE memory"
            )

    if not end_found:
        raise ValueError("Missing END statement")

    length = locctr - startAddress

    return (
        SYMTAB,
        LITTAB,
        intermediate,
        startAddress,
        locctr,
        length,
        entry_address
    )

if __name__ == "__main__":

    filename = "test/actual/input2.asm"

    with open(filename, "r") as file:
        lines = file.readlines()

    SYMTAB, LITTAB, intermediate, startAddress, locctr, length, entry_address = pass1(lines)

    print("Program length:", hex(length))
    print("SYMTAB:", SYMTAB)


