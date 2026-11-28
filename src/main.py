filename = "test/actual/input1.asm"

with open(filename, "r") as file:
    lines = file.readlines()

print("Assembly file contents:")
for line in lines:
    print(line, end="")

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

for line in lines:
    result = parse_line(line)
    if result is not None:
        print(result)
