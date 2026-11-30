import string

OPTAB = {}
for fmt, codes in {
    1: "FIX:C4 FLOAT:C0 HIO:F4 NORM:C8 SIO:F0 TIO:F8",
    2: "ADDR:90 CLEAR:B4 COMPR:A0 DIVR:9C MULR:98 RMO:AC SHIFTL:A4 "
       "SHIFTR:A8 SUBR:94 SVC:B0 TIXR:B8",
    3: "ADD:18 ADDF:58 AND:40 COMP:28 COMPF:88 DIV:24 DIVF:64 J:3C JEQ:30 "
       "JGT:34 JLT:38 JSUB:48 LDA:00 LDB:68 LDCH:50 LDF:70 LDL:08 LDS:6C "
       "LDT:74 LDX:04 MUL:20 OR:44 RD:D8 RSUB:4C STA:0C STB:78 STCH:54 "
       "STL:14 STS:7C STSW:E8 STT:84 STX:10 SUB:1C TD:E0 TIX:2C WD:DC "
       "MULF:60 SUBF:5C LPS:D0 SSK:EC STF:80 STI:D4",
}.items():
    for item in codes.split():
        name, code = item.split(":")
        OPTAB[name] = (code, fmt)

REGTAB = {"A": 0, "X": 1, "L": 2, "B": 3, "S": 4, "T": 5, "F": 6, "PC": 8, "SW": 9}



def split_op(operation):
    """'+JSUB' -> ('JSUB', True)"""
    if operation.startswith("+"):
        return operation[1:], True
    return operation, False


def parse_constant(text):
    """C'EOF' or X'F1' -> hex string of its bytes"""
    if text[:2] == "C'" and text.endswith("'"):
        try:
            return text[2:-1].encode("ascii").hex().upper()
        except UnicodeEncodeError:
            raise ValueError("Character constant must be ASCII: " + text)
    if text[:2] == "X'" and text.endswith("'"):
        value = text[2:-1]
        if not value or len(value) % 2 or any(c not in string.hexdigits for c in value):
            raise ValueError("Invalid hexadecimal constant: " + text)
        return value.upper()
    raise ValueError("Invalid constant: " + text)


def register(name):
    if name not in REGTAB:
        raise ValueError("Invalid register: " + name)
    return REGTAB[name]


#encoders
def encode_format1(mnemonic, operand):
    if operand is not None:
        raise ValueError("Format 1 instruction takes no operand: " + mnemonic)
    return OPTAB[mnemonic][0]


def encode_format2(mnemonic, operand):
    if operand is None:
        raise ValueError("Missing operand for: " + mnemonic)

    parts = [p.strip().upper() for p in operand.split(",")]
    expected = 1 if mnemonic in ("CLEAR", "TIXR", "SVC") else 2
    if len(parts) != expected:
        raise ValueError(f"{mnemonic} expects {expected} operand(s)")

    if mnemonic in ("CLEAR", "TIXR"):
        r1, r2 = register(parts[0]), 0
    elif mnemonic == "SVC":
        r1, r2 = int(parts[0]), 0
        if not 0 <= r1 <= 15:
            raise ValueError("SVC code must be between 0 and 15")
    elif mnemonic in ("SHIFTL", "SHIFTR"):
        r1, r2 = register(parts[0]), int(parts[1]) - 1
        if not 0 <= r2 <= 15:
            raise ValueError("Shift count must be between 1 and 16")
    else:
        r1, r2 = register(parts[0]), register(parts[1])

    opcode = int(OPTAB[mnemonic][0], 16)
    return f"{(opcode << 8) | (r1 << 4) | r2:04X}"


def encode_format34(mnemonic, operand, next_address, SYMTAB, LITTAB,
                    base_address=None, extended=False):
    """Returns (object code, needs modification record)"""
    if mnemonic == "RSUB":
        return ("4F100000" if extended else "4F0000"), False
    if operand is None:
        raise ValueError("Missing operand for: " + mnemonic)

    #addressing mode
    operand = operand.strip()
    n, i = 1, 1
    if operand.startswith("#"):
        n, i, operand = 0, 1, operand[1:].strip()
    elif operand.startswith("@"):
        n, i, operand = 1, 0, operand[1:].strip()

    x = 0
    if operand.upper().endswith(",X"):
        if (n, i) != (1, 1):
            raise ValueError("Indexed addressing must use simple mode")
        x, operand = 1, operand[:-2].strip()

    # target value
    numeric = relocatable = False
    try:
        value = int(operand)
        numeric = True
    except ValueError:
        if operand in SYMTAB:
            value = SYMTAB[operand]
        elif operand in LITTAB and LITTAB[operand]["address"] is not None:
            value = LITTAB[operand]["address"]
        else:
            raise ValueError("Undefined symbol or literal: " + operand)
        relocatable = True

    first_byte = (int(OPTAB[mnemonic][0], 16) & 0xFC) | (n << 1) | i

    # format 4
    if extended:
        if not 0 <= value <= 0xFFFFF:
            raise ValueError("Format 4 address is out of range")
        code = (first_byte << 24) | (((x << 3) | 1) << 20) | value
        return f"{code:08X}", relocatable

    # format 3
    b = p = 0
    if numeric:
        if (n, i) != (0, 1) or not 0 <= value <= 0xFFF:
            raise ValueError("Numeric target must be immediate and fit in 12 bits")
        disp = value
    else:
        disp = value - next_address
        if -2048 <= disp <= 2047:
            p = 1
            disp &= 0xFFF
        elif base_address is not None and 0 <= value - base_address <= 4095:
            b = 1
            disp = value - base_address
        else:
            raise ValueError("Target is out of PC-relative/BASE-relative range")

    code = (first_byte << 16) | (((x << 3) | (b << 2) | (p << 1)) << 12) | disp
    return f"{code:06X}", False


def encode_data(operation, operand, LITTAB):
    if operation == "BYTE":
        return parse_constant(operand.strip())
    if operation == "WORD":
        try:
            value = int(operand.strip())
        except ValueError:
            raise ValueError("WORD operand must be an integer")
        if not -0x800000 <= value <= 0xFFFFFF:
            raise ValueError("WORD value is outside the 3-byte range")
        return f"{value & 0xFFFFFF:06X}"
    if operation == "LITERAL":
        return LITTAB[operand]["hex"]
    raise ValueError("Unsupported data operation: " + operation)


#pass 2
def generate_object_program(intermediate, SYMTAB, LITTAB,
                            startAddress, program_length, entry_address):
    name = next((r["label"] or "" for r in intermediate
                 if r["operation"] == "START"), "")
    records = [f"H^{name[:6].ljust(6)}^{startAddress:06X}^{program_length:06X}"]
    texts, mods = [], []
    cur = [None, ""]         
    base = None

    def flush():
        if cur[1]:
            texts.append(f"T^{cur[0]:06X}^{len(cur[1]) // 2:02X}^{cur[1]}")
        cur[0], cur[1] = None, ""

    def add(address, code):
        if not code:
            return
        
        if cur[1] and (address != cur[0] + len(cur[1]) // 2
                       or len(cur[1]) + len(code) > 60):
            flush()
        if not cur[1]:
            cur[0] = address
        cur[1] += code

    for rec in intermediate:
        op, operand, address = rec["operation"], rec["operand"], rec["address"]

        if op == "START":
            continue
        if op == "END":
            break

        if op == "BASE":
            base = SYMTAB[operand] if operand in SYMTAB else int(operand)
        elif op == "NOBASE":
            base = None
        elif op in ("RESB", "RESW"):
            flush()
        elif op == "LTORG":
            pass
        elif op in ("BYTE", "WORD", "LITERAL"):
            add(address, encode_data(op, operand, LITTAB))
        else:
            mnemonic, extended = split_op(op)
            fmt = OPTAB[mnemonic][1]
            if fmt == 1:
                code = encode_format1(mnemonic, operand)
            elif fmt == 2:
                code = encode_format2(mnemonic, operand)
            else:
                size = 4 if extended else 3
                code, relocatable = encode_format34(
                    mnemonic, operand, address + size,
                    SYMTAB, LITTAB, base, extended)
                if relocatable:
                    mods.append(f"M^{address - startAddress + 1:06X}^05")
            add(address, code)

    flush()
    if entry_address is None:
        entry_address = startAddress
    return records + texts + mods + [f"E^{entry_address:06X}"]


#pass 1
def add_literal(LITTAB, literal):
    if literal not in LITTAB:
        hex_value = parse_constant(literal[1:])   # drop the leading '='
        LITTAB[literal] = {"address": None, "hex": hex_value,
                           "length": len(hex_value) // 2}


def allocate_literals(LITTAB, locctr, intermediate):
    for literal, info in LITTAB.items():
        if info["address"] is None:
            info["address"] = locctr
            intermediate.append({"address": locctr, "label": None,
                                 "operation": "LITERAL", "operand": literal})
            locctr += info["length"]
    return locctr


def parse_line(line):
    line = line.rstrip("\r\n")
    if not line.strip() or line.lstrip().startswith("."):
        return None

    parts = line.split(maxsplit=2)
    if line[0].isspace():                       # no label
        label, operation = None, parts[0].upper()
        operand = parts[1] if len(parts) > 1 else None
    else:
        label = parts[0]
        if len(parts) < 2:
            raise ValueError("Missing operation: " + line)
        operation = parts[1].upper()
        operand = parts[2].strip() if len(parts) > 2 else None
    return label, operation, operand


def pass1(lines):
    SYMTAB, LITTAB, intermediate = {}, {}, []
    startAddress = locctr = 0
    first_executable = entry_address = None

    for line_number, line in enumerate(lines, start=1):
        parsed = parse_line(line)
        if parsed is None:
            continue
        label, operation, operand = parsed
        line_address = locctr
        mnemonic, extended = split_op(operation)

        if operation == "START":
            if intermediate:
                raise ValueError("START must be the first statement")
            try:
                startAddress = locctr = line_address = int(operand, 16)
            except (ValueError, TypeError):
                raise ValueError("Invalid START address")

        elif operation == "END":
            locctr = allocate_literals(LITTAB, locctr, intermediate)
            if operand and operand not in SYMTAB:
                raise ValueError("Undefined END symbol: " + operand)
            entry_address = SYMTAB[operand] if operand else first_executable
            intermediate.append({"address": line_address, "label": label,
                                 "operation": operation, "operand": operand})
            break

        if label:
            if label in SYMTAB:
                raise ValueError("Duplicate symbol: " + label)
            SYMTAB[label] = locctr

        intermediate.append({"address": line_address, "label": label,
                             "operation": operation, "operand": operand})

        if operation in ("WORD", "BYTE", "RESW", "RESB", "BASE") and operand is None:
            raise ValueError(f"Line {line_number}: {operation} requires an operand")

        if operation == "START":
            pass
        elif mnemonic in OPTAB:
            fmt = OPTAB[mnemonic][1]
            if extended and fmt != 3:
                raise ValueError("Extended format is only allowed for format 3")
            if operand and operand.split(",")[0].strip().startswith("="):
                add_literal(LITTAB, operand.split(",")[0].strip())
            if first_executable is None:
                first_executable = locctr
            locctr += 4 if extended else fmt
        elif operation == "WORD":
            locctr += 3
        elif operation == "BYTE":
            locctr += len(parse_constant(operand)) // 2
        elif operation == "RESW":
            locctr += 3 * int(operand)
        elif operation == "RESB":
            locctr += int(operand)
        elif operation == "LTORG":
            locctr = allocate_literals(LITTAB, locctr, intermediate)
        elif operation in ("BASE", "NOBASE"):
            pass
        else:
            raise ValueError(f"Line {line_number}: Unknown operation {operation}")

        if not line_address <= locctr <= 0x100000:
            raise ValueError(f"Line {line_number}: Invalid location counter")
    else:
        raise ValueError("Missing END statement")

    length = locctr - startAddress
    return (SYMTAB, LITTAB, intermediate, startAddress,
            locctr, length, entry_address)


if __name__ == "__main__":

    filename = "test/actual/input2.asm"   

    with open(filename, "r") as file:
        lines = file.readlines()

    SYMTAB, LITTAB, intermediate, startAddress, locctr, length, entry_address = pass1(lines)

    object_program = generate_object_program(
        intermediate,
        SYMTAB,
        LITTAB,
        startAddress,
        length,
        entry_address
    )

    with open("output.obj", "w") as file:
       for record in object_program:
           file.write(record + "\n")

    with open("output.obj", "r") as file:
       print(file.read())

