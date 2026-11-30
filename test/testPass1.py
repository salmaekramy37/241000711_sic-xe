from src.main import pass1
lines = ["COPY    START   1000\n",
    "FIRST   STL     RETADR\n",
    "        ADD     VALUE\n",
    "RETADR  RESW    1\n",
    "        END     FIRST\n"
    ]

SYMTAB, intermediate, startAddress, locctr, length = pass1(lines)
assert startAddress == 0x1000
assert locctr == 0x1009
assert length == 9
assert SYMTAB["COPY"] == 0x1000
assert SYMTAB["FIRST"] == 0x1000
assert SYMTAB["RETADR"] == 0x1006

print("Pass 1 test passed")