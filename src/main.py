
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

REGTAB = {
    "A": 0,
    "X": 1,
    "L": 2,
    "B": 3,
    "S": 4,
    "T": 5,
    "F": 6,
    "PC": 8,
    "SW": 9
}

def encode_format1(mnemonic, operand):
    if mnemonic not in OPTAB or OPTAB[mnemonic][1] != 1:
        raise ValueError("Not a Format 1 instruction: " + mnemonic)

    if operand is not None:
        raise ValueError("Format 1 instruction takes no operand: " + mnemonic)

    return OPTAB[mnemonic][0]

def encode_format2(mnemonic, operand):
    if mnemonic not in OPTAB or OPTAB[mnemonic][1] != 2:
        raise ValueError("Not a Format 2 instruction: " + mnemonic)

    if operand is None:
        raise ValueError("Missing operand for: " + mnemonic)

    parts = [part.strip().upper() for part in operand.split(",")]

    if mnemonic in ("CLEAR", "TIXR"):
        if len(parts) != 1 or parts[0] not in REGTAB:
            raise ValueError("Invalid register operand for: " + mnemonic)

        r1 = REGTAB[parts[0]]
        r2 = 0

    elif mnemonic in ("ADDR", "COMPR", "DIVR", "MULR", "RMO", "SUBR"):
        if len(parts) != 2:
            raise ValueError("Expected two registers for: " + mnemonic)

        if parts[0] not in REGTAB or parts[1] not in REGTAB:
            raise ValueError("Invalid register for: " + mnemonic)

        r1 = REGTAB[parts[0]]
        r2 = REGTAB[parts[1]]

    elif mnemonic in ("SHIFTL", "SHIFTR"):
        if len(parts) != 2 or parts[0] not in REGTAB:
            raise ValueError("Invalid operands for: " + mnemonic)

        try:
            count = int(parts[1])
        except ValueError:
            raise ValueError("Shift count must be a number")

        if count < 1 or count > 16:
            raise ValueError("Shift count must be between 1 and 16")

        r1 = REGTAB[parts[0]]
        r2 = count - 1

    elif mnemonic == "SVC":
        if len(parts) != 1:
            raise ValueError("SVC takes one operand")

        try:
            service_code = int(parts[0])
        except ValueError:
            raise ValueError("SVC operand must be a number")

        if service_code < 0 or service_code > 15:
            raise ValueError("SVC code must be between 0 and 15")

        r1 = service_code
        r2 = 0

    else:
        raise ValueError("Unsupported Format 2 instruction: " + mnemonic)

    opcode = int(OPTAB[mnemonic][0], 16)

    machine_code = (opcode << 8) | (r1 << 4) | r2

    return f"{machine_code:04X}"

def encode_format34(mnemonic, operand, address, next_address,
                    SYMTAB, LITTAB, base_address=None, extended=False):

    if mnemonic not in OPTAB or OPTAB[mnemonic][1] != 3:
        raise ValueError("Not a Format 3/4 instruction: " + mnemonic)

    if mnemonic == "RSUB":
        if operand is not None:
            raise ValueError("RSUB takes no operand")
        if extended:
            return "4F100000", False
        return "4F0000", False
    if operand is None:
        raise ValueError("Missing operand for: " + mnemonic)
    operand = operand.strip()
    if operand.startswith("#"):
        n, i = 0, 1
        target = operand[1:].strip()
    elif operand.startswith("@"):
        n, i = 1, 0
        target = operand[1:].strip()
    else:
        n, i = 1, 1
        target = operand

    if not target:
        raise ValueError("Missing target for: " + mnemonic)
    indexed = False 

    if "," in target:
        parts = [part.strip() for part in target.split(",")]

        if len(parts) != 2 or parts[1].upper() != "X":
            raise ValueError("Invalid indexed operand: " + operand)

        if n != 1 or i != 1:
            raise ValueError("Indexed addressing must use simple mode")

        target = parts[0]
        indexed = True
    x = 1 if indexed else 0

    is_numeric = False
    relocatable = False

    try:
        target_value = int(target)
        is_numeric = True
    except ValueError:
        if target in SYMTAB:
            target_value = SYMTAB[target]
            relocatable = True
        elif target in LITTAB and LITTAB[target]["address"] is not None:
            target_value = LITTAB[target]["address"]
            relocatable = True
        else:
            raise ValueError("Undefined symbol or literal: " + target)

    opcode = int(OPTAB[mnemonic][0], 16) & 0xFC
    first_byte = opcode | (n << 1) | i

    if extended:
        if target_value < 0 or target_value > 0xFFFFF:
            raise ValueError("Format 4 address is out of range")

        flags = (x << 3) | 1
        second_part = (flags << 20) | target_value
        machine_code = (first_byte << 24) | second_part

        return f"{machine_code:08X}", relocatable

    if is_numeric:
        if n == 0 and i == 1:
            if target_value < 0 or target_value > 0xFFF:
                raise ValueError("Immediate value does not fit Format 3")

            flags = (x << 3)
            machine_code = (first_byte << 16) | (flags << 12) | target_value

            return f"{machine_code:06X}", False

        raise ValueError("Numeric target must use immediate addressing")

    displacement = target_value - next_address

    if -2048 <= displacement <= 2047:
        p = 1
        b = 0
        displacement &= 0xFFF

    elif base_address is not None:
        displacement = target_value - base_address

        if 0 <= displacement <= 4095:
            b = 1
            p = 0
        else:
            raise ValueError("Target is outside PC-relative and BASE-relative range")

    else:
        raise ValueError("Target is outside PC-relative range and BASE is not set")

    flags = (x << 3) | (b << 2) | (p << 1)
    machine_code = (first_byte << 16) | (flags << 12) | displacement

    return f"{machine_code:06X}", False
 
def encode_instructions(intermediate, SYMTAB, LITTAB):
    object_codes = []
    base_address = None

    for record in intermediate:
        operation = record["operation"]
        operand = record["operand"]
        address = record["address"]

        if operation == "BASE":
            if operand in SYMTAB:
                base_address = SYMTAB[operand]
            else:
                try:
                    base_address = int(operand)
                except (ValueError, TypeError):
                    raise ValueError("Invalid BASE operand: " + str(operand))

            continue

        if operation == "NOBASE":
            base_address = None
            continue

        if operation == "LITERAL" or operation not in OPTAB and not operation.startswith("+"):
            continue
        extended = operation.startswith("+")
        mnemonic = operation[1:] if extended else operation
        if mnemonic not in OPTAB:
            raise ValueError("Unknown instruction: " + operation)

        instruction_format = OPTAB[mnemonic][1]

        if instruction_format == 1:
            size = 1
        elif instruction_format == 2:
            size = 2
        elif instruction_format == 3:
            size = 4 if extended else 3
        else:
            raise ValueError("Unsupported instruction format")

        next_address = address + size
        if instruction_format == 1:
            machine_code = encode_format1(mnemonic, operand)
            modification = False
        elif instruction_format == 2:
            machine_code = encode_format2(mnemonic, operand)
            modification = False
        else:
            machine_code, modification = encode_format34(
                mnemonic,
                operand,
                address,
                next_address,
                SYMTAB,
                LITTAB,
                base_address,
                extended
            )
        object_codes.append({
            "address": address,
            "operation": operation,
            "object_code": machine_code,
            "modification": modification
        })

    return object_codes

def encode_data(operation, operand, LITTAB):
    if operation == "BYTE":
        if operand is None:
            raise ValueError("BYTE requires an operand")
        operand = operand.strip()
        if operand.startswith("C'") and operand.endswith("'"):
            value = operand[2:-1]

            try:
                return value.encode("ascii").hex().upper()
            except UnicodeEncodeError:
                raise ValueError("BYTE character constant must contain ASCII characters")
        elif operand.startswith("X'") and operand.endswith("'"):
            value = operand[2:-1]

            if len(value) == 0 or len(value) % 2 != 0:
                raise ValueError("Invalid hexadecimal BYTE constant")

            try:
                int(value, 16)
            except ValueError:
                raise ValueError("Invalid hexadecimal BYTE constant")

            return value.upper()
        else:
            raise ValueError("Invalid BYTE operand: " + operand)
    elif operation == "WORD":
        if operand is None:
            raise ValueError("WORD requires an operand")
        try:
            value = int(operand.strip(), 10)
        except ValueError:
            raise ValueError("WORD operand must be an integer")

        if value < -0x800000 or value > 0xFFFFFF:
            raise ValueError("WORD value is outside the 3-byte range")

        return f"{value & 0xFFFFFF:06X}"
    
    elif operation == "LITERAL":
        if operand not in LITTAB:
            raise ValueError("Literal not found in LITTAB: " + str(operand))
        info = LITTAB[operand]
        value = info["value"]
        if operand.startswith("=C'"):
            try:
                return value.encode("ascii").hex().upper()
            except UnicodeEncodeError:
                raise ValueError("Character literal must contain ASCII characters")

        elif operand.startswith("=X'"):
            return value.upper()
        else:
            raise ValueError("Invalid literal: " + operand)
    else:
        raise ValueError("Unsupported data operation: " + operation)

def generate_object_program(intermediate, SYMTAB, LITTAB,
                            startAddress, program_length, entry_address):

    program_name = ""

    for record in intermediate:
        if record["operation"] == "START":
            program_name = record["label"] or ""
            break

    program_name = program_name[:6].ljust(6)

    # Header record
    object_records = [
        f"H^{program_name}^{startAddress:06X}^{program_length:06X}"
    ]

    text_records = []
    modification_records = []

    current_text_start = None
    current_text = ""

    base_address = None

    def flush_text_record():
        nonlocal current_text_start, current_text

        if current_text:
            byte_count = len(current_text) // 2

            text_records.append(
                f"T^{current_text_start:06X}^{byte_count:02X}^{current_text}"
            )

        current_text_start = None
        current_text = ""

    def add_object_code(address, machine_code):
        nonlocal current_text_start, current_text

        if not machine_code:
            return

        if current_text and address != current_text_start + len(current_text) // 2:
            flush_text_record()
        remaining_code = machine_code

        while remaining_code:
            if not current_text:
                current_text_start = address

            available_bytes = 30 - len(current_text) // 2
            available_hex_chars = available_bytes * 2

            piece = remaining_code[:available_hex_chars]
            current_text += piece

            bytes_added = len(piece) // 2
            address += bytes_added
            remaining_code = remaining_code[len(piece):]

            if len(current_text) == 60:
                flush_text_record()


    for record in intermediate:
        operation = record["operation"]
        operand = record["operand"]
        address = record["address"]

        if operation == "START":
            continue

        if operation == "END":
            break

        if operation == "BASE":
            if operand in SYMTAB:
                base_address = SYMTAB[operand]
            else:
                try:
                    base_address = int(operand)
                except (ValueError, TypeError):
                    raise ValueError("Invalid BASE operand: " + str(operand))
            continue

        if operation == "NOBASE":
            base_address = None
            continue

        extended = operation.startswith("+")
        mnemonic = operation[1:] if extended else operation
        if mnemonic in OPTAB:
            instruction_format = OPTAB[mnemonic][1]

            if instruction_format == 1:
                machine_code = encode_format1(mnemonic, operand)
            elif instruction_format == 2:
                machine_code = encode_format2(mnemonic, operand)
            else:
                size = 4 if extended else 3
                machine_code, modification = encode_format34(
                    mnemonic,
                    operand,
                    address,
                    address + size,
                    SYMTAB,
                    LITTAB,
                    base_address,
                    extended
                )
                if modification:
                    modification_records.append(
                        f"M^{address - startAddress + 1:06X}^05"
                    )

            add_object_code(address, machine_code)
            continue

        if operation in ("BYTE", "WORD", "LITERAL"):
            machine_code = encode_data(operation, operand, LITTAB)
            add_object_code(address, machine_code)
            continue

        if operation in ("RESB", "RESW"):
            flush_text_record()
            continue

        if operation == "LTORG":
            continue

        raise ValueError("Unsupported operation in Pass 2: " + operation)

    flush_text_record()

    object_records.extend(text_records)
    object_records.extend(modification_records)

    if entry_address is None:
        entry_address = startAddress
    object_records.append(f"E^{entry_address:06X}")

    return object_records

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


