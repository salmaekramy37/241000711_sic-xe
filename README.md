# SIC/XE Assembler
## Description
A Python implementation of a two-pass SIC/XE assembler. It translates SIC/XE assembly language into object code.

## Features
- Two-pass assembler.
- Supports instruction formats 1, 2, 3, and 4.
- Supports SIC/XE addressing modes.
- Handles assembler directives such as START, END, BYTE, WORD, RESB, RESW, BASE, NOBASE, and LTORG.
- Generates Header, Text, Modification, and End records.
- Generates an object file named `output.obj`.

## Project Structure
```text
src/          Main assembler code
test/         Pass 1 and Pass 2 tests
test/actual/  Assembly input files
screenshot/   Project screenshots
```

## How to Run
From the project root directory, run:

```bash
python src/main.py
```

The assembler reads the selected assembly input file and generates `output.obj` in the project root directory.

## Running Tests

Run the Pass 1 tests:

```bash
python -m test.testPass1
```

Run the Pass 2 tests:

```bash
python -m test.testPass2
```

## Screenshots

### Run 1: Undefined symbol using input1.asm (The undefined symbol error in input1.asm is detected during Pass 2, when the assembler attempts to generate the object code.)
![Run 1](screenshot/input1.png)

### Run 2: Successful assembly using input2.asm
![Run 2](screenshot/input2.png)

### Run 3: Format 4 and Modification record using input3.asm
![Run 3](screenshot/input3.png)

### Run 4: Invalid operation
![Run 4](screenshot/invalid.png)

## Technologies
- Python
- Git and GitHub