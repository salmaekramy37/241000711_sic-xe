from src.main import pass1

#tes1 from input1.asm

lines1 = [
    "COPY    START   1000\n",
    "FIRST   STL     RETADR\n",
    "       ADD     VALUE\n",
    "RETADR  RESW    1\n",
    "       END     FIRST\n"
]
SYMTAB, LITTAB, intermediate, startAddress, locctr, length, entry_address = pass1(lines1)
assert startAddress == 0x1000
assert locctr == 0x1009
assert length == 9
assert SYMTAB["COPY"] == 0x1000
assert SYMTAB["FIRST"] == 0x1000
assert SYMTAB["RETADR"] == 0x1006

print("test1 passed")

#test2 from input2.asm
lines2 = ["COPY    START   2000\n",
    "FIRST   LDA     VALUE\n",
    "        WORD    5\n",
    "VALUE   BYTE    C'ABC'\n",
    "BUFFER  RESB    4\n",
    "        END     FIRST"
    ]

SYMTAB, LITTAB, intermediate, startAddress, locctr, length, entry_address = pass1(lines2)
assert startAddress == 0x2000
assert locctr == 0x200D
assert length == 13
assert SYMTAB["VALUE"] == 0x2006
assert SYMTAB["BUFFER"] == 0x2009

print("test2 passed")

#testing literals
lines3 = [
    "COPY    START   3000\n",
    "FIRST   LDA     =C'EOF'\n",
    "        LDX     =X'05'\n",
    "        LTORG\n",
    "        END     FIRST\n"
]

SYMTAB, LITTAB, intermediate, startAddress, locctr, length, entry_address = pass1(lines3)
assert startAddress == 0x3000
assert LITTAB["=C'EOF'"]["address"] == 0x3006
assert LITTAB["=X'05'"]["address"] == 0x3009
assert length == 10

print("Test 3 passed")

#testing literals allocation at END
lines4 = [
    "COPY    START   4000\n",
    "FIRST   LDA     =C'EOF'\n",
    "        END     FIRST\n"
]

SYMTAB, LITTAB, intermediate, startAddress, locctr, length, entry_address = pass1(lines4)
assert startAddress == 0x4000
assert LITTAB["=C'EOF'"]["address"] == 0x4003
assert length == 6
print("Test 4 passed")