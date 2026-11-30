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
Run the tests using:

```bash
python -m unittest discover -s test
```

## Technologies
- Python
- Git and GitHub