#!/usr/bin/env python3
"""Build the 150-question D335 bank.

Each question is an original variation of one Chapter 30 practice-lab
pattern. Expected output is checked against an independent oracle and
against executing the reference solution.
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src" / "data" / "questions.json"


def execute(code: str, stdin: str, files: dict[str, str] | None = None) -> str:
    files = files or {}
    work = tempfile.mkdtemp(prefix="d335-")
    old_cwd = os.getcwd()
    import builtins

    lines = stdin.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    iterator = iter(lines)

    def _input(prompt: str = "") -> str:
        try:
            return next(iterator)
        except StopIteration as exc:
            raise EOFError("EOF when reading a line") from exc

    buffer = io.StringIO()
    old_in, old_out, old_err = builtins.input, sys.stdout, sys.stderr
    sys.path.insert(0, work)
    try:
        os.chdir(work)
        for name, content in files.items():
            path = os.path.join(work, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", newline="\n") as handle:
                handle.write(content)
            if name.endswith(".py"):
                mod = os.path.splitext(os.path.basename(name))[0]
                sys.modules.pop(mod, None)
        builtins.input = _input
        sys.stdout = buffer
        sys.stderr = buffer
        namespace = {"__name__": "__main__"}
        exec(compile(code, "main.py", "exec"), namespace)
        return buffer.getvalue()
    finally:
        builtins.input = old_in
        sys.stdout = old_out
        sys.stderr = old_err
        os.chdir(old_cwd)
        try:
            sys.path.remove(work)
        except ValueError:
            pass
        shutil.rmtree(work, ignore_errors=True)


def hint_lines(code: str) -> list[str]:
    lines = [line for line in code.splitlines() if line.strip()]
    for line in lines:
        if "  # " not in line:
            raise SystemExit(f"Hint line is missing a comment: {line!r}")
    return lines


def finish(code: str, stdin: str, files: dict[str, str], oracle: str) -> str:
    actual = execute(code, stdin, files)
    if actual != oracle:
        raise SystemExit(
            "Oracle mismatch\n"
            f"--- code ---\n{code}\n--- stdin ---\n{stdin!r}\n"
            f"--- files ---\n{list(files)}\n"
            f"--- oracle ---\n{oracle!r}\n--- actual ---\n{actual!r}"
        )
    return actual


# ---------------------------------------------------------------------------
# Oracles
# ---------------------------------------------------------------------------

def oracle_distance(rates: list[float], counts: list[int]) -> str:
    total = sum(rate * count for rate, count in zip(rates, counts))
    return f"Distance: {total:.2f} miles\n"


def oracle_units(amount: int, small_per_medium: int, medium_per_large: int, labels: tuple[str, str, str]) -> str:
    medium_total = amount // small_per_medium
    large = medium_total // medium_per_large
    medium = medium_total % medium_per_large
    small = amount % small_per_medium
    large_label, medium_label, small_label = labels
    return f"{large_label}: {large}\n{medium_label}: {medium}\n{small_label}: {small}\n"


def oracle_element(mixture: list, index: int) -> str:
    element = mixture[index]
    kind = type(element).__name__
    if kind in {"str", "list", "dict", "tuple", "set"}:
        message = "This element is iterable."
    elif kind in {"int", "float"}:
        message = "This element is numeric."
    else:
        message = "This is a different data type."
    return f"Element: {element}, Type: {kind}, Message: {message}\n"


def oracle_trapezoid(b1: int, b2: int, h: int) -> str:
    area = ((b1 + b2) * h) / 2
    return f"Trapezoid area: {area} square meters\n"


def oracle_conversions(nums: list[int]) -> str:
    total = sum(nums)
    joined = "".join(str(n) for n in nums)
    return f"Integer: {total}\nFloat: {float(total)}\nString: {joined}\n"


def oracle_id(digits: str) -> str:
    return f"{digits[0:3]}-{digits[3:5]}-{digits[5:]}\n"


def oracle_membership(values: list[int], number: int) -> str:
    return f"Is the input present in the list? {number in values}\n"


def oracle_index(items: list[str], raw: str) -> str:
    try:
        return items[int(raw)] + "\n"
    except Exception:
        return "Error\n"


def oracle_water(temp: int) -> str:
    if temp >= 212:
        lines = ["Boiling"]
    elif temp >= 115:
        lines = ["Hot"]
    elif temp >= 80:
        lines = ["Warm"]
    elif temp >= 33:
        lines = ["Cold"]
    else:
        lines = ["Frozen", "Watch out for ice!"]
    if temp == 212:
        lines.append("Caution: Hot!")
    return "\n".join(lines) + "\n"


def oracle_prices(table: dict[str, float], symbols: list[str]) -> str:
    total = sum(table[symbol] for symbol in symbols)
    return f"Total price: ${total:.2f}\n"


def oracle_discount(table: dict[str, float], item: str, qty: int) -> str:
    if qty < 10:
        rate = 0.0
    elif qty <= 20:
        rate = 0.05
    else:
        rate = 0.10
    total = qty * table[item] * (1 - rate)
    return f"{qty} {item} total cost: ${total:.2f}\n"


def oracle_sentence(words: list[str]) -> str:
    cleaned = [word.strip() for word in words]
    lines = cleaned + [" ".join(cleaned)]
    return "\n".join(lines) + "\n"


def oracle_csv(text: str) -> str:
    rows = []
    for row in csv.reader(io.StringIO(text)):
        if not row:
            continue
        rows.append(str(row[::-1]))
    return ("\n".join(rows) + "\n") if rows else ""


def oracle_factorial(n: int, limit: int) -> str:
    import math

    fact = math.factorial(n)
    return f"The factorial value of {n} is {fact}\n{fact > limit}\n"


def oracle_age(age: int, animal: str, ratio: int) -> str:
    return f"{age} {animal} years is equivalent to {age * ratio} in human years\n"


# ---------------------------------------------------------------------------
# Solutions
# ---------------------------------------------------------------------------

def ident(text: str) -> str:
    pieces = []
    for ch in text.lower():
        pieces.append(ch if ch.isalnum() else "_")
    name = "".join(pieces)
    while "__" in name:
        name = name.replace("__", "_")
    name = name.strip("_")
    if not name or name[0].isdigit():
        name = "value_" + name
    return name


def float_literal(value: float) -> str:
    text = format(float(value), ".10f").rstrip("0").rstrip(".")
    if "." not in text:
        text += ".0"
    return text


def sol_distance(names: list[str], rates: list[float]) -> str:
    trip_vars = [f"{ident(name)}_trips" for name in names]
    lines = []
    for name, var in zip(names, trip_vars):
        lines.append(
            f"{var} = int(input())  # Read how many trips {name} makes; int() turns the text into a whole number"
        )
    products = " + ".join(
        f"({var} * {float_literal(rate)})" for var, rate in zip(trip_vars, rates)
    )
    lines.append(
        f"total = {products}  # Multiply each trip count by that person's miles-per-trip rate, then add the three products"
    )
    lines.append(
        'print(f"Distance: {total:.2f} miles")  # :.2f keeps exactly two decimals, including a trailing zero'
    )
    return "\n".join(lines) + "\n"


def sol_units(small_per_medium: int, medium_per_large: int, labels: tuple[str, str, str]) -> str:
    large_label, medium_label, small_label = labels
    small_name = ident(small_label)
    medium_name = ident(medium_label)
    large_name = ident(large_label)
    total_medium = f"total_{medium_name}"
    leftover = f"leftover_{small_name}"
    lines = [
        f"{small_name} = int(input())  # Read the {small_label.lower()} count; int() is required before // and %",
        f"{total_medium} = {small_name} // {small_per_medium}  # How many {medium_label.lower()} fit; // drops the remainder",
        f"{large_name} = {total_medium} // {medium_per_large}  # How many {large_label.lower()} fit in those {medium_label.lower()}",
        f"{medium_name} = {total_medium} % {medium_per_large}  # {medium_label} left after filling the {large_label.lower()}",
        f"{leftover} = {small_name} % {small_per_medium}  # {small_label} left from the original count, not from the {medium_label.lower()} remainder",
        f'print(f"{large_label}: {{{large_name}}}")  # Exact label, a colon, one space, then the number',
        f'print(f"{medium_label}: {{{medium_name}}}")  # Print this line even when the value is 0',
        f'print(f"{small_label}: {{{leftover}}}")  # Exact small-unit label, with no extra blank line after it',
    ]
    return "\n".join(lines) + "\n"


def sol_element(mixture: list) -> str:
    lines = [
        f"data_mixture = {mixture!r}  # Mixed values in this order; index 0 is first and -1 is last",
        "index = int(input())  # Convert the typed index with int(); text cannot be used as a list index",
        "element = data_mixture[index]  # Pull out that item; a negative index counts from the end",
        "kind = type(element).__name__  # Type name as text; bool is not int, so do not use isinstance",
        'if kind == "str" or kind == "list" or kind == "dict" or kind == "tuple" or kind == "set":  # These five types are iterable',
        '    message = "This element is iterable."  # Exact sentence, including the period',
        'elif kind == "int" or kind == "float":  # Only int and float are numeric; True and False are bool',
        '    message = "This element is numeric."  # Exact sentence for int and float only',
        "else:  # None and bool land here",
        '    message = "This is a different data type."  # Exact sentence, including the period',
        'print(f"Element: {element}, Type: {kind}, Message: {message}")  # Print the value itself so a string has no extra quotes',
    ]
    return "\n".join(lines) + "\n"


def sol_trapezoid() -> str:
    return """base_1 = int(input())  # First base; int() turns the text into a whole number
base_2 = int(input())  # Second base, on its own line
height = int(input())  # Height is the third integer
area = ((base_1 + base_2) * height) / 2  # Use / so the result stays a float such as 28.0; // would chop off the decimal
print(f"Trapezoid area: {area} square meters")  # Print the raw float; do not add :.2f
"""


def sol_conversions() -> str:
    return """number_1 = int(input())  # First integer; int() keeps a leading minus sign
number_2 = int(input())  # Second integer
number_3 = int(input())  # Third integer
number_4 = int(input())  # Fourth integer
number_5 = int(input())  # Fifth integer
integer_sum = number_1 + number_2 + number_3 + number_4 + number_5  # Add the five numbers
float_sum = float(integer_sum)  # float() forces a trailing .0 on a whole number
number_text = str(number_1) + str(number_2) + str(number_3) + str(number_4) + str(number_5)  # Concatenate the digits with no spaces, and keep each minus sign
print(f"Integer: {integer_sum}")  # Exact label, a colon, and one space
print(f"Float: {float_sum}")  # 19 must print as 19.0, not 19
print(f"String: {number_text}")  # The joined digits, not the sum
"""


def sol_id() -> str:
    return """digits = input()  # Keep the digits as text so a leading zero is not dropped
digits = digits.strip()  # strip() removes the newline that input() leaves behind
first_part = digits[0:3]  # The first three characters
middle_part = digits[3:5]  # The next two characters
last_part = digits[5:]  # The remaining four characters
formatted_id = first_part + "-" + middle_part + "-" + last_part  # Insert the dashes without converting to an int
print(formatted_id)  # The line is xxx-xx-xxxx with no extra spaces
"""


def sol_membership(values: list[int]) -> str:
    return f"""predef_list = {values!r}  # The fixed list to search; do not rebuild it from input

def is_in_list(value):  # The required function name
    if value in predef_list:  # Membership is exact; in does not do almost-equal
        return True  # Python prints this as True, capital T
    else:  # The value is not one of the list items
        return False  # Python prints this as False, capital F

number = int(input())  # The value to search for; int() rejects a stray word
answer = is_in_list(number)  # Call the function and store True or False
print(f"Is the input present in the list? {{answer}}")  # Keep the question mark and the single space
"""


def sol_index(items: list[str]) -> str:
    return f"""items = {items!r}  # The list to index; order matters
try:  # A bad index or a non-integer must not crash the program
    index = int(input())  # int() stays inside try so a word prints Error instead of a traceback
    item = items[index]  # -1 is the last item and is valid; a too-large index raises IndexError
    print(item)  # Print the item alone, with no extra label
except Exception:  # Catches both a non-integer and an index that does not exist
    print("Error")  # Exactly this word and capitalization
"""


def sol_water() -> str:
    return """temperature = int(input())  # Read the Fahrenheit temperature as a whole number
if temperature >= 212:  # Check boiling first so 212 is not labeled Hot
    print("Boiling")  # Exact word; 212 also prints the caution line later
elif temperature >= 115:  # 115 through 211 is Hot, including 211
    print("Hot")  # Exact word, with no caution text in this branch
elif temperature >= 80:  # 80 through 114 is Warm
    print("Warm")  # Exact word, with no period
elif temperature >= 33:  # 33 through 79 is Cold; 33 itself is not Frozen
    print("Cold")  # Exact word
else:  # Below 33 is Frozen
    print("Frozen")  # First line of the frozen case
    print("Watch out for ice!")  # Second line only for Frozen; keep the exclamation mark
if temperature == 212:  # A separate check, so only exactly 212 adds another line
    print("Caution: Hot!")  # Prints after Boiling, and only at 212
"""


def sol_prices(table: dict[str, float]) -> str:
    return f"""stocks = {table!r}  # Symbol-to-price table; keys must match exactly, including capitalization
count = int(input())  # How many symbols follow; 0 means the loop does not run
total = 0.0  # Start at 0.0 so a count of 0 still prints $0.00
for i in range(count):  # Read that many symbols; a repeated symbol is added again
    symbol = input()  # Read the next symbol as text
    symbol = symbol.strip()  # strip() removes the newline so the dictionary key matches
    price = stocks[symbol]  # Look up this exact key
    total = total + price  # Add this price onto the running total
print(f"Total price: ${{total:.2f}}")  # Dollar sign with no space; :.2f makes 0 print as $0.00
"""


def sol_discount(table: dict[str, float]) -> str:
    return f"""purchase = {table!r}  # Item name to unit price, before any discount
item = input()  # Read the item name
item = item.strip()  # strip() removes the newline so the name matches a dictionary key
quantity = int(input())  # Quantity chooses the discount tier
if quantity < 10:  # Under 10 is full price; 10 is not in this branch
    discount = 0.0  # No discount
elif quantity <= 20:  # 10 through 20 inclusive is 5% off
    discount = 0.05  # 20 is still this branch; 21 is not
else:  # 21 or more
    discount = 0.10  # 10% off
unit_price = purchase[item]  # Look up the price for this exact item name
cost_before_discount = quantity * unit_price  # Extend the unit price by the quantity first
discount_amount = cost_before_discount * discount  # How much money to take off
total = cost_before_discount - discount_amount  # Price the customer pays
print(f"{{quantity}} {{item}} total cost: ${{total:.2f}}")  # Quantity, one space, item, then the label; :.2f keeps the cents
"""


def sol_sentence() -> str:
    return """filename = input()  # Read the file name
filename = filename.strip()  # strip() removes the newline so the name matches the mounted file
with open(filename) as input_file:  # Open that file for reading
    word1 = input_file.readline()  # First stored word, still including its newline
    word1 = word1.strip()  # strip() removes the newline and any trailing spaces
    word2 = input_file.readline()  # Second word
    word2 = word2.strip()  # strip() removes the newline and any trailing spaces
    word3 = input_file.readline()  # Third word
    word3 = word3.strip()  # strip() removes the newline and any trailing spaces
sentence = word1 + " " + word2 + " " + word3  # One space between words, and no trailing space
with open(filename, 'w') as output_file:  # Overwrite the same file with the three words plus the sentence
    output_file.write(word1 + "\\n")  # Write the first word and end the line
    output_file.write(word2 + "\\n")  # Write the second word and end the line
    output_file.write(word3 + "\\n")  # Write the third word and end the line
    output_file.write(sentence + "\\n")  # Write the sentence and a final newline
print(word1)  # First of the four output lines
print(word2)  # Second output line
print(word3)  # Third output line
print(sentence)  # Fourth output line is the joined sentence
"""


def sol_csv() -> str:
    return """import csv  # csv.reader splits on commas; do not split the line yourself

filename = input()  # Read the file name
filename = filename.strip()  # strip() removes the newline so the name matches the mounted file
with open(filename) as input_file:  # Open that file for reading
    reader = csv.reader(input_file)  # Each row becomes a list of cells
    for row in reader:  # Walk the rows from top to bottom
        if len(row) > 0:  # Skip a blank line so it does not print an empty list
            reversed_row = row[::-1]  # [::-1] reverses the cells in this row
            print(reversed_row)  # Print the Python list, with brackets and quotes
"""


def sol_factorial() -> str:
    return """import math  # math.factorial computes n!, and 0! is 1

number = int(input())  # The value whose factorial you need
limit = int(input())  # The comparison value; it is not part of the factorial
fact = math.factorial(number)  # Store n!; 0! is 1
print(f"The factorial value of {number} is {fact}")  # Exact sentence, with one space around is
is_greater = fact > limit  # True only when the factorial is strictly greater; equal prints False
print(is_greater)  # Prints True or False with a capital letter
"""


def sol_age(module: str, function: str, animal: str) -> str:
    return f"""from {module} import {function}  # Import the function from the mounted module; do not rewrite its formula
age = int(input())  # Read the {animal}'s age as a whole number
human = {function}(age)  # Call the provided converter and store the human-year result
print(f"{{age}} {animal} years is equivalent to {{human}} in human years")  # Age, the animal word, then the exact phrase
"""


def age_module(function: str, ratio: int, animal: str) -> str:
    return (
        f'"""Convert a {animal} age into the equivalent number of human years."""\n'
        "\n"
        f"def {function}(age):\n"
        f'    """Return how many human years equal this {animal} age.\n'
        "\n"
        f"    age: whole number of {animal} years.\n"
        f"    One {animal} year equals {ratio} human years.\n"
        '    """\n'
        f"    human_years = age * {ratio}\n"
        "    return human_years\n"
    )


def help_tips(archetype: int, files: dict[str, str]) -> list[str]:
    if archetype == 15:
        modules = [name[:-3] for name in files if name.endswith(".py")]
        module = modules[0] if modules else "pigAge"
        return [f"import {module}", f"help({module})"]
    tips = {
        1: ["help(int)", "help(float)"],
        2: ["help(int)"],
        3: ["help(list)", "help(type)"],
        4: ["help(int)", "help(float)"],
        5: ["help(int)", "help(float)", "help(str)"],
        6: ["help(str.strip)", "help(str)"],
        7: ["help(list)"],
        8: ["help(ValueError)", "help(IndexError)"],
        9: ["help(int)"],
        10: ["help(dict.get)", "help(dict)"],
        11: ["help(dict.get)", "help(dict)"],
        12: ["help(open)", "help(str.strip)"],
        13: ["import csv", "help(csv.reader)"],
        14: ["import math", "help(math.factorial)"],
    }
    return tips[archetype]

# ---------------------------------------------------------------------------
# Question assembly
# ---------------------------------------------------------------------------

def q(
    archetype: int,
    variation: int,
    title: str,
    prompt: str,
    code: str,
    concepts: list[str],
    blueprint: list[str],
    gotchas: list[str],
    cousin: str,
    tests: list[dict],
    files: dict[str, str] | None = None,
) -> dict:
    files = files or {}
    packed_tests = []
    for test in tests:
        test_files = dict(files)
        test_files.update(test.get("files") or {})
        expected = finish(code, test["stdin"], test_files, test["oracle"])
        packed = {
            "name": test["name"],
            "stdin": test["stdin"],
            "expected": expected,
            "visible": test["visible"],
        }
        if test.get("files"):
            packed["files"] = test["files"]
        packed_tests.append(packed)
    visible = next(t for t in packed_tests if t["visible"])
    return {
        "id": f"{archetype:02d}-{variation:02d}",
        "archetype": archetype,
        "variation": variation,
        "title": title,
        "prompt": prompt.strip() + "\n",
        "solution": code,
        "hintLines": hint_lines(code),
        "concepts": concepts,
        "blueprint": blueprint,
        "gotchas": gotchas,
        "cousin": cousin,
        "helpTips": help_tips(archetype, files),
        "files": [{"name": name, "content": content} for name, content in files.items()],
        "stdin": visible["stdin"],
        "tests": packed_tests,
    }


def stdin_lines(values: list) -> str:
    return "\n".join(str(v) for v in values) + "\n"


ARCHETYPES = [
    {
        "id": 1,
        "lab": "30.1",
        "name": "Weighted total, two decimals",
        "blurb": "Multiply three inputs by fixed rates and print one f-string to two decimals.",
    },
    {
        "id": 2,
        "lab": "30.2",
        "name": "Floor division and remainder",
        "blurb": "Split one integer into large, medium, and leftover units with // and %.",
    },
    {
        "id": 3,
        "lab": "30.3",
        "name": "Index, type, and category",
        "blurb": "Index a mixed list, report type(element).__name__, and classify it.",
    },
    {
        "id": 4,
        "lab": "30.4",
        "name": "Trapezoid area",
        "blurb": "Compute ((b1 + b2) * h) / 2 and print the raw float.",
    },
    {
        "id": 5,
        "lab": "30.5",
        "name": "Int, float, and string sums",
        "blurb": "Sum five integers, print that sum as float, and concatenate the digits.",
    },
    {
        "id": 6,
        "lab": "30.6",
        "name": "Slice a 9-digit id",
        "blurb": "Keep the digits as a string and insert dashes: xxx-xx-xxxx.",
    },
    {
        "id": 7,
        "lab": "30.7",
        "name": "Membership function",
        "blurb": "Define is_in_list() and print True or False.",
    },
    {
        "id": 8,
        "lab": "30.8",
        "name": "try/except index lookup",
        "blurb": "Print the list item, or Error for a bad index or a non-integer.",
    },
    {
        "id": 9,
        "lab": "30.9",
        "name": "Range branches plus a second line",
        "blurb": "Classify a temperature, and add a safety line only for two exact cases.",
    },
    {
        "id": 10,
        "lab": "30.10",
        "name": "Dictionary price total",
        "blurb": "Read a count, look up that many keys, and print a money total.",
    },
    {
        "id": 11,
        "lab": "30.11",
        "name": "Dictionary discount tiers",
        "blurb": "Look up a price and apply 0%, 5%, or 10% from the quantity.",
    },
    {
        "id": 12,
        "lab": "30.12",
        "name": "Read a text file and append",
        "blurb": "Read three words, append the sentence, and print the updated lines.",
    },
    {
        "id": 13,
        "lab": "30.13",
        "name": "Reverse each CSV row",
        "blurb": "Use csv.reader and print each row reversed with [::-1].",
    },
    {
        "id": 14,
        "lab": "30.14",
        "name": "math.factorial and a boolean",
        "blurb": "Print n! and whether it is strictly greater than a second integer.",
    },
    {
        "id": 15,
        "lab": "30.15",
        "name": "Import a provided module",
        "blurb": "Import the preloaded converter and print the scaled age.",
    },
]


def build() -> dict:
    questions: list[dict] = []
    questions += build_distance()
    questions += build_units()
    questions += build_elements()
    questions += build_trapezoid()
    questions += build_conversions()
    questions += build_ids()
    questions += build_membership()
    questions += build_indexes()
    questions += build_water()
    questions += build_prices()
    questions += build_discounts()
    questions += build_files()
    questions += build_csv()
    questions += build_factorials()
    questions += build_ages()
    if len(questions) != 150:
        raise SystemExit(f"expected 150 questions, got {len(questions)}")
    ids = [item["id"] for item in questions]
    if len(set(ids)) != 150:
        raise SystemExit("duplicate question ids")
    return {"archetypes": ARCHETYPES, "questions": questions}


def build_distance() -> list[dict]:
    scenarios = [
        ("Job-site commutes", ["Avery", "Blake", "Casey"], [15.62, 41.85, 32.67], [3, 10, 5]),
        ("Campus shuttle loops", ["North", "West", "East"], [4.25, 8.5, 12.75], [2, 2, 2]),
        ("Delivery vans", ["Van 1", "Van 2", "Van 3"], [6.4, 11.05, 3.3], [8, 0, 4]),
        ("Trail segments", ["Ridge", "Creek", "Summit"], [2.5, 7.75, 9.2], [1, 1, 1]),
        ("Ferry crossings", ["Dock A", "Dock B", "Dock C"], [18.0, 4.55, 22.4], [0, 6, 1]),
        ("Survey crews", ["Crew Red", "Crew Gold", "Crew Blue"], [9.99, 1.25, 14.5], [4, 4, 0]),
        ("Mail routes", ["Route 1", "Route 2", "Route 3"], [3.08, 16.4, 5.55], [7, 2, 9]),
        ("Field techs", ["Sam", "Rio", "Noah"], [20.0, 0.75, 8.08], [1, 12, 3]),
        ("Bus lines", ["Line M", "Line K", "Line Q"], [11.11, 11.11, 2.22], [5, 5, 5]),
        ("Ranger patrols", ["Dawn", "Day", "Dusk"], [13.37, 6.02, 19.9], [2, 8, 1]),
    ]
    concepts = ["int()", "f-string :.2f", "multiplying ints by floats", "fixed output label"]
    blueprint = [
        "Read three integers. Each one is a trip count, not a distance.",
        "Multiply each count by that person's fixed miles-per-trip rate.",
        "Add the three products.",
        "Print one line. The number must have exactly two digits after the decimal, then a space and the word miles.",
    ]
    gotchas = [
        "The label is Distance: with a colon and one space. The unit miles is required.",
        "Use :.2f. A bare float can print 628.7100000001 or drop a trailing zero.",
        "Do not round the rates yourself before multiplying. Format only the final total.",
        "A count of 0 must contribute 0.00, not be skipped with a missing line.",
    ]
    cousin = "Chapter 29 cousins: 29.3 Convert to dollars and 29.4 Driving costs. Same trap: one f-string, exactly two decimal places, and a fixed label."
    built = []
    for index, (title, names, rates, sample) in enumerate(scenarios, start=1):
        rate_lines = "\n".join(
            f"- {name}: {rate:.2f} miles per trip" for name, rate in zip(names, rates)
        )
        prompt = f"""
Practice Lab 30.1 pattern. {title}.

Read three integers: how many trips {names[0]}, {names[1]}, and {names[2]} make.
Rates are fixed:

{rate_lines}

Print the total miles in exactly this form:

Distance: total miles

Sample input:
{stdin_lines(sample).rstrip()}
"""
        code = sol_distance(names, rates)
        tests = [
            {"name": "Sample", "stdin": stdin_lines(sample), "visible": True, "oracle": oracle_distance(rates, sample)},
            {"name": "All zeros", "stdin": stdin_lines([0, 0, 0]), "visible": False, "oracle": oracle_distance(rates, [0, 0, 0])},
            {"name": "One each", "stdin": stdin_lines([1, 1, 1]), "visible": False, "oracle": oracle_distance(rates, [1, 1, 1])},
            {"name": "Larger counts", "stdin": stdin_lines([12, 3, 20]), "visible": False, "oracle": oracle_distance(rates, [12, 3, 20])},
        ]
        built.append(q(1, index, title, prompt, code, concepts, blueprint, gotchas, cousin, tests))
    return built


def build_units() -> list[dict]:
    scenarios = [
        ("Ounces to tons", 16, 2000, ("Tons", "Pounds", "Ounces"), "ounces", 32500),
        ("Seconds to hours", 60, 60, ("Hours", "Minutes", "Seconds"), "seconds", 3661),
        ("Inches to yards", 12, 3, ("Yards", "Feet", "Inches"), "inches", 50),
        ("Minutes to days", 60, 24, ("Days", "Hours", "Minutes"), "minutes", 1500),
        ("Cents to dollars", 100, 100, ("Hundreds", "Dollars", "Cents"), "cents", 12345),
        ("Grams to kilograms", 1000, 1000, ("Tonnes", "Kilograms", "Grams"), "grams", 1000),
        ("Eggs to crates", 12, 12, ("Crates", "Dozens", "Eggs"), "eggs", 0),
        ("Seconds to days", 60, 1440, ("Days", "Minutes", "Seconds"), "seconds", 86400),
        ("Inches to miles-style chains", 12, 5280, ("Miles", "Feet", "Inches"), "inches", 63396),
        ("Pounds to short tons", 1, 2000, ("Tons", "Pounds", "Ounces"), "pounds", 2001),
    ]
    # Last one is awkward because small_per_medium is 1 and leftover "ounces" is always 0.
    # Replace with cups/quarts/gallons: 4 cups per quart, 4 quarts per gallon.
    scenarios[9] = ("Cups to gallons", 4, 4, ("Gallons", "Quarts", "Cups"), "cups", 19)
    concepts = ["//", "%", "two-level conversion", "labeled lines in order"]
    blueprint = [
        "Read one integer. It is a count of the smallest unit.",
        "Divide by the small-to-medium size to get a medium total and a small remainder.",
        "Divide that medium total by the medium-to-large size. The quotient is the large unit. The remainder is the medium unit.",
        "Print three lines, largest unit first. Spell the labels exactly.",
    ]
    gotchas = [
        "Use // and %, not int(a / b). True division creates a float and the printed line will not match.",
        "The remainder at each level uses the original group size for that level, not the leftover from a later step.",
        "There is no blank line and no trailing space after the number.",
        "Zero input still prints all three labels with 0.",
    ]
    cousin = "Chapter 29 cousins: 29.6 Phone number breakdown and 29.8 Exact change. Both peel a number apart with // and % and then print an exact label."
    built = []
    for index, (title, small, medium, labels, unit_name, sample) in enumerate(scenarios, start=1):
        prompt = f"""
Practice Lab 30.2 pattern. {title}.

Read one integer: a number of {unit_name}.
There are {small} {unit_name} in one {labels[1][:-1].lower() if False else labels[1].lower().rstrip('s')}, grouped as follows:

- {small} {unit_name} = 1 {labels[1].lower().rstrip("s") if labels[1].endswith("s") else labels[1].lower()}
- {medium} {labels[1].lower()} = 1 {labels[0].lower().rstrip("s") if labels[0].endswith("s") else labels[0].lower()}

Print exactly:

{labels[0]}: value
{labels[1]}: value
{labels[2]}: value

Sample input:
{sample}
"""
        # The grouping sentence above is easy to get wrong for irregular plurals.
        # State the factors plainly instead.
        prompt = f"""
Practice Lab 30.2 pattern. {title}.

Read one integer number of {unit_name}. Convert it with these exact group sizes:

- {small} {unit_name} make 1 {labels[1]}
- {medium} {labels[1]} make 1 {labels[0]}
- leftover {unit_name} are printed as {labels[2]}

Print exactly these three lines, in this order:

{labels[0]}: value
{labels[1]}: value
{labels[2]}: value

Sample input:
{sample}
"""
        code = sol_units(small, medium, labels)
        hidden_values = [0, 1, small * medium, small - 1]
        tests = [
            {
                "name": "Sample",
                "stdin": stdin_lines([sample]),
                "visible": True,
                "oracle": oracle_units(sample, small, medium, labels),
            }
        ]
        for name, value in zip(["Zero", "One", "Exact large unit", "Just under a medium unit"], hidden_values):
            tests.append(
                {
                    "name": name,
                    "stdin": stdin_lines([value]),
                    "visible": False,
                    "oracle": oracle_units(value, small, medium, labels),
                }
            )
        built.append(q(2, index, title, prompt, code, concepts, blueprint, gotchas, cousin, tests))
    return built


def build_elements() -> list[dict]:
    mixtures = [
        ["Python is fun", 2024, 5.67, ["apple", "banana", "coconut"], None, {"name": "John", "age": 25}, True],
        ["ready", 0, 1.5, ("north", "south"), None, {"ok": False}, False],
        ["", 8, -2.0, ["only"], None, {}, True],
        ["Ada", -15, 0.0, ["x", "y"], None, {"n": 1}, False],
        ["line", 100, 3.14, ("a",), None, {"k": "v"}, True],
        ["notes", 7, 9.5, ["red", "blue"], None, {"qty": 2}, False],
        ["lab", 1, 2.25, [], None, {"a": 1, "b": 2}, True],
        ["WGU", 42, -0.5, ["go"], None, {"flag": True}, False],
        ["row", 99, 10.0, ("left", "right"), None, {"empty": None}, True],
        ["done", -1, 6.0, ["z"], None, {"price": 1.5}, False],
    ]
    concepts = ["indexing", "type(value).__name__", "classifying by type name", "f-string"]
    blueprint = [
        "Read one integer index. Do not wrap this lookup in try/except for this lab.",
        "Pull that element out of the list.",
        "Get the type name with type(element).__name__. Do not use isinstance for the category, because bool is a subclass of int.",
        "str, list, dict, tuple, and set are iterable. int and float are numeric. Everything else, including bool and None, gets the third message.",
        "Print one line. Lists, tuples, and dicts show their usual quotes. A string does not gain extra quotes.",
    ]
    gotchas = [
        "Message text is exact, including the period: This element is iterable. / This element is numeric. / This is a different data type.",
        "True and False are type bool, not int. None is NoneType. Both use the third message.",
        "A negative index is valid Python. -1 is the last element, not an error.",
        "Print the element with an f-string, not repr(), or a string element will grow quotes.",
    ]
    cousin = "Chapter 29 does not repeat this lab. The same type-name habit shows up whenever a later lab prints a list or a dictionary and the quotes have to match."
    built = []
    for index, mixture in enumerate(mixtures, start=1):
        visible_index = index % len(mixture)
        prompt = f"""
Practice Lab 30.3 pattern. Mixed list lookup {index}.

The list is exactly:

data_mixture = {mixture!r}

Read one integer index. Print the element at that index in this form:

Element: value, Type: type_name, Message: category

Categories:
- iterable types (str, list, dict, tuple, set): This element is iterable.
- numeric types (int, float): This element is numeric.
- every other type: This is a different data type.

Sample input:
{visible_index}
"""
        code = sol_element(mixture)
        tests = []
        for offset, name in enumerate(["Sample", "First item", "None value", "Boolean value"]):
            pick = (visible_index + offset * 2) % len(mixture)
            if offset == 0:
                pick = visible_index
            elif offset == 1:
                pick = 0
            elif offset == 2:
                pick = 4  # None in every mixture above
            else:
                pick = 6  # bool
            tests.append(
                {
                    "name": name,
                    "stdin": stdin_lines([pick]),
                    "visible": offset == 0,
                    "oracle": oracle_element(mixture, pick),
                }
            )
        built.append(
            q(3, index, f"Mixed list {index}", prompt, code, concepts, blueprint, gotchas, cousin, tests)
        )
    return built


def build_trapezoid() -> list[dict]:
    samples = [
        (3, 4, 5, "Garden bed"),
        (3, 5, 7, "Roof span"),
        (2, 2, 4, "Window bay"),
        (1, 2, 1, "Plot marker"),
        (8, 2, 3, "Canal cross-section"),
        (5, 5, 2, "Stage platform"),
        (0, 6, 4, "Loading ramp"),
        (9, 1, 2, "Trail cut"),
        (4, 7, 6, "Patio"),
        (10, 0, 5, "Retaining wall"),
    ]
    concepts = ["int()", "true division /", "default float formatting", "no :.2f"]
    blueprint = [
        "Read three integers: base 1, base 2, then height.",
        "Area = ((base 1 + base 2) * height) / 2. The / 2 is true division, so the result is a float.",
        "Print the float with its default formatting. Do not add :.2f and do not round.",
    ]
    gotchas = [
        "28 prints as 28.0, not 28 and not 28.00. 17.5 must stay 17.5.",
        "The label is Trapezoid area: with one space, then the number, then a space and square meters.",
        "Using // 2 drops the .5 cases.",
        "A base of 0 is valid. Still print the float.",
    ]
    cousin = "Chapter 29.4 Driving costs is the opposite formatting choice: that lab wants :.2f. This lab wants the untouched float."
    code = sol_trapezoid()
    concepts_local = concepts
    built = []
    for index, (b1, b2, h, title) in enumerate(samples, start=1):
        prompt = f"""
Practice Lab 30.4 pattern. {title}.

Read three integers: base 1, base 2, and height, in that order.
Area = ((b1 + b2) * h) / 2

Print the exact float. Do not round and do not force extra decimal places.

Trapezoid area: area_value square meters

Sample input:
{b1}
{b2}
{h}
"""
        alts = [(1, 1, 1), (2, 4, 3), (0, 0, 5)]
        tests = [
            {"name": "Sample", "stdin": stdin_lines([b1, b2, h]), "visible": True, "oracle": oracle_trapezoid(b1, b2, h)}
        ]
        for name, triple in zip(["Unit trapezoid", "Whole number that must stay .0", "Zero bases"], alts):
            tests.append(
                {
                    "name": name,
                    "stdin": stdin_lines(list(triple)),
                    "visible": False,
                    "oracle": oracle_trapezoid(*triple),
                }
            )
        built.append(q(4, index, title, prompt, code, concepts_local, blueprint, gotchas, cousin, tests))
    return built


def build_conversions() -> list[dict]:
    samples = [
        [1, 3, 6, 2, 7],
        [0, 0, 0, 0, 0],
        [-1, 2, 0, 4, 5],
        [10, 20, 30, 40, 50],
        [8, 8, 8, 8, 8],
        [100, 0, 1, 0, 2],
        [-4, -3, -2, -1, 10],
        [9, 8, 7, 6, 5],
        [2, 0, 2, 0, 2],
        [15, 1, 1, 1, 1],
    ]
    concepts = ["int()", "addition", "float()", "string concatenation"]
    blueprint = [
        "Read five integers.",
        "Line 1 is their sum as an int.",
        "Line 2 is that same sum converted with float(), so a whole number still shows .0.",
        "Line 3 concatenates the five original numbers as text, including a minus sign. Do not add spaces or plus signs.",
    ]
    gotchas = [
        "Float: 19.0 is correct. Float: 19 is wrong.",
        "String concatenation is not addition. 1 and 3 become 13, not 4.",
        "A negative number contributes the minus sign to the string: -1 then 2 becomes -12.",
        "Labels are Integer, Float, and String. Each has a colon and one space.",
    ]
    cousin = "Chapter 29.2 Mad Lib is the other 'read several inputs and drop them into one exact sentence' pattern. Here the third line is concatenation, not a sentence with spaces."
    code = sol_conversions()
    built = []
    for index, sample in enumerate(samples, start=1):
        prompt = f"""
Practice Lab 30.5 pattern. Five-value conversion {index}.

Read five integers, one per line. Print three lines:

Integer: the sum as an int
Float: the sum after converting it with float()
String: the five inputs concatenated, in order, with no separator

Sample input:
{stdin_lines(sample).rstrip()}
"""
        pool = [
            [1, 2, 3, 4, 5],
            [-2, -2, 4, 0, 1],
            [0, 10, 0, 0, 0],
        ]
        tests = [
            {"name": "Sample", "stdin": stdin_lines(sample), "visible": True, "oracle": oracle_conversions(sample)}
        ]
        for name, nums in zip(["Small positives", "Negatives", "Mostly zeros"], pool):
            tests.append(
                {"name": name, "stdin": stdin_lines(nums), "visible": False, "oracle": oracle_conversions(nums)}
            )
        built.append(q(5, index, f"Five-value conversion {index}", prompt, code, concepts, blueprint, gotchas, cousin, tests))
    return built


def build_ids() -> list[dict]:
    samples = [
        ("Student id", "123456789"),
        ("Badge number", "000111222"),
        ("Invoice", "987654321"),
        ("Locker code", "100200300"),
        ("Ticket", "555121299"),
        ("Asset tag", "314159265"),
        ("Member id", "808808808"),
        ("Lab kit", "102030405"),
        ("Permit", "675309001"),
        ("File key", "246801357"),
    ]
    concepts = ["input() as text", "slicing", "f-string assembly"]
    blueprint = [
        "Read the nine digits as a string. Do not convert with int(), or leading zeros disappear.",
        "Slice index 0:3, 3:5, and 5:.",
        "Join those three pieces with dashes and nothing else.",
    ]
    gotchas = [
        "123456789 becomes 123-45-6789. The groups are 3, 2, and 4.",
        "int('000111222') is 111222, and the dashes land in the wrong place.",
        "No spaces around the dashes.",
        "The lab guarantees 9 digits. Do not add validation.",
    ]
    cousin = "Chapter 29.10 Print string in reverse and 29.13 Palindrome use the same slicing habits. Reverse there is [::-1]. Here the slices are fixed widths."
    code = sol_id()
    built = []
    for index, (title, sample) in enumerate(samples, start=1):
        prompt = f"""
Practice Lab 30.6 pattern. {title}.

Read one line containing exactly nine digits. Do not treat it as an integer.
Print it as xxx-xx-xxxx.

Sample input:
{sample}
"""
        hidden = ["000000000", "999999999", "010203040"]
        tests = [{"name": "Sample", "stdin": sample + "\n", "visible": True, "oracle": oracle_id(sample)}]
        for name, digits in zip(["All zeros", "All nines", "Leading zero"], hidden):
            tests.append({"name": name, "stdin": digits + "\n", "visible": False, "oracle": oracle_id(digits)})
        built.append(q(6, index, title, prompt, code, concepts, blueprint, gotchas, cousin, tests))
    return built


def build_membership() -> list[dict]:
    lists = [
        [4, -27, 15, 33, -10],
        [0, 1, 2, 3, 4],
        [-1, -2, -3],
        [100],
        [8, 8, 13],
        [50, 60, 70, 80],
        [-100, 100],
        [2, 4, 6, 8, 10],
        [33, 32, 34],
        [9, 0, -9],
    ]
    concepts = ["def", "in", "bool printing", "int()"]
    blueprint = [
        "Store the given list.",
        "Define is_in_list(value) so it returns value in that list. The tests call your program, and the function is part of the required shape.",
        "Read one integer and print the question label plus the boolean.",
    ]
    gotchas = [
        "Python prints True and False with capital letters. true and false will fail.",
        "The label is Is the input present in the list? with a question mark and one space before the boolean.",
        "Membership is exact. 33.0 is not what you read; you read an int.",
        "-27 is in the exam-shaped list. The minus sign is part of the value.",
    ]
    cousin = "Chapter 29.7 Smallest number also reads a few integers and makes one decision. There you print min(). Here you print a boolean from a function."
    built = []
    for index, values in enumerate(lists, start=1):
        present = values[0]
        missing = present + 1
        while missing in values:
            missing += 1
        prompt = f"""
Practice Lab 30.7 pattern. Membership list {index}.

predef_list = {values!r}

Define a function named is_in_list that returns True when its argument is in predef_list and False otherwise.
Read one integer and print:

Is the input present in the list? Boolean_value

Sample input:
{present}
"""
        code = sol_membership(values)
        tests = [
            {"name": "Present", "stdin": stdin_lines([present]), "visible": True, "oracle": oracle_membership(values, present)},
            {"name": "Missing", "stdin": stdin_lines([missing]), "visible": False, "oracle": oracle_membership(values, missing)},
            {"name": "Zero", "stdin": stdin_lines([0]), "visible": False, "oracle": oracle_membership(values, 0)},
            {"name": "Last item", "stdin": stdin_lines([values[-1]]), "visible": False, "oracle": oracle_membership(values, values[-1])},
        ]
        built.append(q(7, index, f"Membership list {index}", prompt, code, concepts, blueprint, gotchas, cousin, tests))
    return built


def build_indexes() -> list[dict]:
    lists = [
        ["Django", "Flask", "CherryPy", "Bottle", "Web2Py", "TurboGears"],
        ["mercury", "venus", "earth", "mars"],
        ["red", "green", "blue"],
        ["Ada", "Grace", "Katherine", "Margaret"],
        ["north", "east", "south", "west"],
        ["csv", "math", "json"],
        ["oak", "pine", "fir", "ash", "elm"],
        ["one"],
        ["alpha", "beta"],
        ["cat", "chases", "dog", "today"],
    ]
    concepts = ["try", "except", "IndexError", "ValueError", "indexing"]
    blueprint = [
        "Put both the int() conversion and the list lookup inside the try.",
        "On success, print the string and nothing else.",
        "On any exception, print Error. That covers a non-integer and an index that does not exist.",
        "Leave negative indexes alone. Python accepts them.",
    ]
    gotchas = [
        "The failure text is Error. Not error, not Invalid index, no extra words.",
        "int('2') must be inside the try. If it is outside, a bad input crashes instead of printing Error.",
        "-1 prints the last item. It is not an error.",
        "An index equal to len(items) is an error. The last valid index is len(items) - 1.",
    ]
    cousin = "Chapter 29 cousins: 29.16 Simple integer division and 29.17 Step counter. Those name the exception. This lab swallows every exception and prints one word."
    built = []
    for index, items in enumerate(lists, start=1):
        prompt = f"""
Practice Lab 30.8 pattern. Safe index {index}.

items = {items!r}

Read one input. If it is an integer index inside the list, print that string.
If the input is not an integer, or the index is out of range, print:

Error

Sample input:
0
"""
        code = sol_index(items)
        tests = [
            {"name": "First", "stdin": "0\n", "visible": True, "oracle": oracle_index(items, "0")},
            {"name": "Last valid", "stdin": f"{len(items) - 1}\n", "visible": False, "oracle": oracle_index(items, str(len(items) - 1))},
            {"name": "Too big", "stdin": f"{len(items)}\n", "visible": False, "oracle": oracle_index(items, str(len(items)))},
            {"name": "Not an integer", "stdin": "abc\n", "visible": False, "oracle": oracle_index(items, "abc")},
            {"name": "Negative index", "stdin": "-1\n", "visible": False, "oracle": oracle_index(items, "-1")},
        ]
        built.append(q(8, index, f"Safe index {index}", prompt, code, concepts, blueprint, gotchas, cousin, tests))
    return built


def build_water() -> list[dict]:
    samples = [118, 32, 212, 33, 80, 115, 211, 213, 79, 0]
    titles = [
        "Hot sample",
        "Frozen sample",
        "Exact boiling point",
        "Cold boundary",
        "Warm boundary",
        "Hot boundary",
        "Just below boiling",
        "Above boiling",
        "Just below warm",
        "Hard freeze",
    ]
    concepts = ["if / elif / else", "boundary values", "a second print that is not always run"]
    blueprint = [
        "Read one integer temperature.",
        "Choose exactly one state. Check boiling first, then hot, warm, cold, then frozen.",
        "Frozen is the only state that immediately prints a second line: Watch out for ice!",
        "After the state, if and only if the temperature is exactly 212, print Caution: Hot!",
    ]
    gotchas = [
        "33 is Cold, not Frozen. Frozen is below 33.",
        "80 is Warm. 115 is Hot. 211 is still Hot. 212 is Boiling.",
        "213 is Boiling with no caution line. Caution is only for exactly 212.",
        "Spelling and punctuation: Watch out for ice! and Caution: Hot!",
        "Do not print a blank line when there is no safety comment.",
    ]
    cousin = "Chapter 29.8 Exact change and 29.15 Car wash are the other 'sometimes print an extra line' labs. Skip the line entirely when it does not apply."
    code = sol_water()
    built = []
    hidden_pool = [32, 33, 79, 80, 114, 115, 211, 212, 213]
    for index, (title, sample) in enumerate(zip(titles, samples), start=1):
        prompt = f"""
Practice Lab 30.9 pattern. Water state — {title}.

Read one integer, a water temperature in degrees Fahrenheit.

- below 33: Frozen, then a second line Watch out for ice!
- 33 through 79: Cold
- 80 through 114: Warm
- 115 through 211: Hot
- 212 and above: Boiling
- exactly 212 also prints Caution: Hot! after Boiling

Print the state and, only when required, the safety line. No other text.

Sample input:
{sample}
"""
        tests = [{"name": "Sample", "stdin": stdin_lines([sample]), "visible": True, "oracle": oracle_water(sample)}]
        extras = [t for t in hidden_pool if t != sample][:4]
        for temp in extras:
            tests.append(
                {"name": f"{temp} F", "stdin": stdin_lines([temp]), "visible": False, "oracle": oracle_water(temp)}
            )
        built.append(q(9, index, f"Water state — {title}", prompt, code, concepts, blueprint, gotchas, cousin, tests))
    return built


def build_prices() -> list[dict]:
    tables = [
        {"TSLA": 912.86, "BBBY": 24.84, "AAPL": 174.26, "SOFI": 6.92, "KIRK": 8.72, "AURA": 22.12, "AMZN": 141.28, "EMBK": 12.29, "LVLU": 2.33},
        {"PEN": 1.25, "INK": 4.5, "PAD": 3.75},
        {"OAK": 12.0, "PINE": 8.5, "FIR": 9.25},
        {"BUS": 2.75, "RAIL": 6.4, "FERRY": 11.0},
        {"SOUP": 3.49, "SALAD": 7.25, "TEA": 1.8},
        {"MAP": 5.0, "LENS": 19.99, "LAMP": 14.5},
        {"RED": 0.99, "BLUE": 0.99, "GOLD": 2.5},
        {"A": 10.0, "B": 10.5, "C": 0.25, "D": 100.0},
        {"NORTH": 4.04, "SOUTH": 5.06},
        {"KIT": 15.55, "BAG": 6.1, "TAG": 0.4, "BOX": 2.2},
    ]
    samples = [
        ["SOFI", "AMZN", "LVLU"],
        ["PEN", "PEN"],
        ["OAK"],
        ["BUS", "RAIL", "FERRY", "BUS"],
        ["TEA", "SOUP"],
        ["MAP", "LAMP"],
        ["RED", "GOLD", "BLUE"],
        ["D", "C"],
        ["NORTH", "SOUTH", "NORTH"],
        ["TAG", "TAG", "BOX"],
    ]
    concepts = ["dict lookup", "int count then a loop", ":.2f money", "accumulating a float"]
    blueprint = [
        "Read how many symbols are coming.",
        "Read exactly that many symbols. Look each one up and add the price. A repeated symbol is added again.",
        "Start the total at 0.0 so a count of 0 still prints $0.00.",
        "Print Total price: $ and the total with two decimals.",
    ]
    gotchas = [
        "The dollar sign is attached to the number: $150.53, not $ 150.53.",
        "Two decimals are required even when the total is whole: $10.00.",
        "Keys are case-sensitive and must match the dictionary.",
        "Do not sort the symbols. Add them in input order. Order does not change a sum, but a missing key will crash.",
    ]
    cousin = "Chapter 29.15 Car wash is a smaller dictionary lookup: two optional keys, then a total. Chapter 29.19 Word frequencies builds a dictionary instead of reading one."
    built = []
    for index, (table, sample) in enumerate(zip(tables, samples), start=1):
        keys = list(table)
        prompt = f"""
Practice Lab 30.10 pattern. Price total {index}.

stocks = {table!r}

Read an integer count, then that many stock symbols, one per line.
Add the price of each symbol. Print:

Total price: $cost

The cost has two digits after the decimal.

Sample input:
{stdin_lines([len(sample), *sample]).rstrip()}
"""
        code = sol_prices(table)
        alt = [keys[0], keys[-1]]
        tests = [
            {
                "name": "Sample",
                "stdin": stdin_lines([len(sample), *sample]),
                "visible": True,
                "oracle": oracle_prices(table, sample),
            },
            {"name": "None purchased", "stdin": "0\n", "visible": False, "oracle": oracle_prices(table, [])},
            {
                "name": "First and last",
                "stdin": stdin_lines([2, *alt]),
                "visible": False,
                "oracle": oracle_prices(table, alt),
            },
            {
                "name": "Same key twice",
                "stdin": stdin_lines([2, keys[0], keys[0]]),
                "visible": False,
                "oracle": oracle_prices(table, [keys[0], keys[0]]),
            },
        ]
        built.append(q(10, index, f"Price total {index}", prompt, code, concepts, blueprint, gotchas, cousin, tests))
    return built


def build_discounts() -> list[dict]:
    tables = [
        {"bananas": 1.85, "steak": 19.99, "cookies": 4.52, "celery": 2.81, "milk": 4.34},
        {"pencils": 0.5, "paper": 3.25, "clips": 1.1},
        {"soil": 6.4, "seeds": 2.15, "pots": 8.0},
        {"tickets": 12.5, "posters": 4.0},
        {"apples": 0.99, "bread": 2.49, "eggs": 3.09},
        {"cable": 1.75, "switch": 9.4, "tape": 2.05},
        {"mugs": 7.0, "soap": 1.25},
        {"rice": 1.1, "beans": 0.85, "oil": 5.55},
        {"yarn": 3.3, "needles": 2.2, "cloth": 6.6},
        {"bolts": 0.4, "boards": 11.25, "nails": 2.0},
    ]
    samples = [
        ("bananas", 12),
        ("pencils", 9),
        ("soil", 10),
        ("tickets", 20),
        ("apples", 21),
        ("cable", 1),
        ("mugs", 25),
        ("rice", 11),
        ("yarn", 0),
        ("boards", 15),
    ]
    concepts = ["dict lookup", "if / elif / else discounts", ":.2f", "quantity times price"]
    blueprint = [
        "Read the item name, then the integer quantity.",
        "Look up the unit price.",
        "Fewer than 10: no discount. 10 through 20 inclusive: 5%. 21 or more: 10%.",
        "Discount the extended price, not the unit price alone, and print quantity, item, and total.",
    ]
    gotchas = [
        "10 and 20 get 5%. 9 gets 0%. 21 gets 10%. The edges are inclusive only on the 5% band.",
        "Output shape: 12 bananas total cost: $21.09. The item name is singular as typed. There is no extra comma.",
        "Money uses :.2f. 144 cookies at 10% off must round the way an f-string rounds.",
        "Quantity 0 is a 0% case and prints $0.00.",
    ]
    cousin = "Chapter 29.15 Car wash adds optional dictionary prices onto a base fee. This lab multiplies first, then takes a percent off."
    built = []
    for index, (table, sample) in enumerate(zip(tables, samples), start=1):
        item, qty = sample
        other = next(key for key in table if key != item)
        prompt = f"""
Practice Lab 30.11 pattern. Discount checkout {index}.

purchase = {table!r}

Read an item name and an integer quantity.

- quantity under 10: full price
- quantity 10 through 20 inclusive: 5% off
- quantity 21 or more: 10% off

Print:

quantity item total cost: $total

The total has two decimal places.

Sample input:
{item}
{qty}
"""
        code = sol_discount(table)
        cases = [
            ("Sample", item, qty, True),
            ("Just under 5%", other, 9, False),
            ("Start of 5%", other, 10, False),
            ("Start of 10%", item, 21, False),
        ]
        tests = []
        for name, case_item, case_qty, visible in cases:
            tests.append(
                {
                    "name": name,
                    "stdin": f"{case_item}\n{case_qty}\n",
                    "visible": visible,
                    "oracle": oracle_discount(table, case_item, case_qty),
                }
            )
        built.append(q(11, index, f"Discount checkout {index}", prompt, code, concepts, blueprint, gotchas, cousin, tests))
    return built


def build_files() -> list[dict]:
    samples = [
        ("notes.txt", ["cat", "chases", "dog"]),
        ("birds.txt", ["wren", "meets", "finch"]),
        ("route.txt", ["bus", "passes", "oak"]),
        ("lab.txt", ["ada", "writes", "code"]),
        ("trail.txt", ["rain", "finds", "root"]),
        ("desk.txt", ["pen", "marks", "page"]),
        ("dock.txt", ["ship", "leaves", "bay"]),
        ("market.txt", ["red", "apple", "cart"]),
        ("studio.txt", ["song", "fills", "room"]),
        ("garden.txt", ["bee", "finds", "mint"]),
    ]
    concepts = ["open()", "readline()", "strip()", "string concatenation", "writing the file back"]
    blueprint = [
        "Read the filename, then open it for reading.",
        "Strip each line so the newline does not become part of the word.",
        "Build one sentence with a single space between the words.",
        "Append that sentence, write all four lines back, and print those same four lines.",
    ]
    gotchas = [
        "strip() each line. A leftover newline makes a blank-looking extra gap in the sentence.",
        "The sentence uses one space. No comma, no period.",
        "Print four lines: the three original words, then the sentence. Do not print the filename.",
        "Write the file back as well as printing. The stdout is what the tests compare.",
    ]
    cousin = "Chapter 29.18 Thesaurus also opens a text file whose name comes from input, then groups lines. Chapter 29.14 Parsing dates splits text instead of files. Word frequencies (29.19) is the CSV cousin of this read-and-report shape."
    code = sol_sentence()
    built = []
    for index, (filename, words) in enumerate(samples, start=1):
        content = "\n".join(words) + "\n"
        alt_name = f"alt{index}.txt"
        alt_words = ["one", "two", "three"]
        prompt = f"""
Practice Lab 30.12 pattern. Three-word file {index}.

Read a filename. The file contains exactly three lines, one word each.
Strip the words, join them with a single space, and append that sentence as a fourth line.
Print the three words and then the sentence.

The sample file {filename} contains:
{content.rstrip()}

Sample input:
{filename}
"""
        tests = [
            {
                "name": "Sample file",
                "stdin": filename + "\n",
                "visible": True,
                "oracle": oracle_sentence(words),
                "files": {filename: content},
            },
            {
                "name": "Another file",
                "stdin": alt_name + "\n",
                "visible": False,
                "oracle": oracle_sentence(alt_words),
                "files": {alt_name: "\n".join(alt_words) + "\n"},
            },
            {
                "name": "Trailing spaces",
                "stdin": "padded.txt\n",
                "visible": False,
                "oracle": oracle_sentence(["sun", "warms", "stone"]),
                "files": {"padded.txt": "sun  \nwarms\nstone  \n"},
            },
        ]
        built.append(
            q(
                12,
                index,
                f"Three-word file {index}",
                prompt,
                code,
                concepts,
                blueprint,
                gotchas,
                cousin,
                tests,
                files={filename: content},
            )
        )
    return built


def build_csv() -> list[dict]:
    tables = [
        ["fruits,sports,countries", "banana,football,United States", "apple,soccer,Brazil", "orange,volleyball,Canada"],
        ["a,b", "c,d"],
        ["red,green,blue,gold"],
        ["id,name", "1,Ada", "2,Grace"],
        ["north,east", "south,west", "up,down"],
        ["only"],
        ["cat,dog", "dog,cat"],
        ["q1,q2,q3", "yes,no,yes"],
        ["city,state", "Austin,Texas", "Bend,Oregon", "Boise,Idaho"],
        ["left,right", "read,write", "open,close", "push,pop"],
    ]
    concepts = ["csv.reader", "open()", "[::-1]", "printing a list"]
    blueprint = [
        "Read the filename and open it as text.",
        "Wrap the file in csv.reader so commas, not split(), define the fields.",
        "Reverse each row with [::-1] and print the list itself.",
        "Skip a completely empty row so you do not print [].",
    ]
    gotchas = [
        "Print the list. Joining with commas will not match, because the grader wants quotes and square brackets.",
        "csv.reader already removes the line break. Do not strip the whole line before parsing or you can damage the last field.",
        "United States stays one field. split(',') happens to work here, but csv.reader is the tool the lab asks for.",
        "Field order flips. The row order does not.",
    ]
    cousin = "Chapter 29.19 Word frequencies reads a CSV and counts tokens instead of reversing rows. Chapter 29.18 Thesaurus is the plain-text version of 'open the name you were given'."
    code = sol_csv()
    built = []
    for index, rows in enumerate(tables, start=1):
        filename = f"input{index}.csv"
        content = "\n".join(rows) + "\n"
        alt_name = f"extra{index}.csv"
        alt_content = "one,two\nthree,four\n"
        prompt = f"""
Practice Lab 30.13 pattern. Reverse CSV rows {index}.

Read a filename. Open that CSV and print every row reversed, as a Python list.

Sample file {filename}:
{content.rstrip()}

Sample input:
{filename}

A reversed row of fruits,sports,countries prints as:
['countries', 'sports', 'fruits']
"""
        tests = [
            {
                "name": "Sample file",
                "stdin": filename + "\n",
                "visible": True,
                "oracle": oracle_csv(content),
                "files": {filename: content},
            },
            {
                "name": "Two columns",
                "stdin": alt_name + "\n",
                "visible": False,
                "oracle": oracle_csv(alt_content),
                "files": {alt_name: alt_content},
            },
        ]
        built.append(
            q(
                13,
                index,
                f"Reverse CSV rows {index}",
                prompt,
                code,
                concepts,
                blueprint,
                gotchas,
                cousin,
                tests,
                files={filename: content},
            )
        )
    return built


def build_factorials() -> list[dict]:
    samples = [(6, 500), (4, 50), (0, 1), (1, 0), (5, 120), (5, 119), (7, 5000), (3, 6), (10, 100), (2, 2)]
    concepts = ["import math", "math.factorial", "boolean comparison", "> rather than >="]
    blueprint = [
        "Import math.",
        "Read the number, then the comparison limit.",
        "math.factorial handles 0 and 1. 0! is 1.",
        "Print the sentence, then on the next line print whether the factorial is strictly greater than the limit.",
    ]
    gotchas = [
        "The sentence is The factorial value of 6 is 720 with no comma and no exclamation mark.",
        "The boolean is a second line. True and False use Python capitalization.",
        "Equal is False. Greater than, not greater than or equal.",
        "0! is 1. A comparison against 1 is False.",
    ]
    cousin = "Chapter 29.11 Fibonacci is the other 'call a small numeric function and print a fixed sentence' lab. This one uses the math module instead of recursion."
    code = sol_factorial()
    built = []
    for index, (number, limit) in enumerate(samples, start=1):
        prompt = f"""
Practice Lab 30.14 pattern. Factorial compare {index}.

Read two integers. The first is n. The second is a limit.
Use math.factorial. Print:

The factorial value of n is factorial_value
Boolean_value

Boolean_value is True only when the factorial is greater than the limit.

Sample input:
{number}
{limit}
"""
        hidden = [(0, 0), (1, 1), (6, 720)]
        tests = [
            {
                "name": "Sample",
                "stdin": stdin_lines([number, limit]),
                "visible": True,
                "oracle": oracle_factorial(number, limit),
            }
        ]
        for n, lim in hidden:
            tests.append(
                {
                    "name": f"{n} vs {lim}",
                    "stdin": stdin_lines([n, lim]),
                    "visible": False,
                    "oracle": oracle_factorial(n, lim),
                }
            )
        built.append(q(14, index, f"Factorial compare {index}", prompt, code, concepts, blueprint, gotchas, cousin, tests))
    return built


def build_ages() -> list[dict]:
    scenarios = [
        ("pigAge", "pigAge_converter", "pig", 5, 8),
        ("pigAge", "pigAge_converter", "pig", 5, 0),
        ("pigAge", "pigAge_converter", "pig", 5, 1),
        ("pigAge", "pigAge_converter", "pig", 5, 12),
        ("dogAge", "dogAge_converter", "dog", 7, 3),
        ("catAge", "catAge_converter", "cat", 6, 4),
        ("goatAge", "goatAge_converter", "goat", 4, 9),
        ("henAge", "henAge_converter", "hen", 3, 5),
        ("foxAge", "foxAge_converter", "fox", 8, 2),
        ("cowAge", "cowAge_converter", "cow", 5, 6),
    ]
    concepts = ["import", "calling a function from another module", "f-string"]
    blueprint = [
        "The converter module is already on disk. Import the function named in the prompt. Do not rewrite the formula if the module is provided.",
        "Read one integer age.",
        "Call the converter with that age.",
        "Print the sentence with both ages. The animal name is part of the sentence.",
    ]
    gotchas = [
        "The exam module is pigAge and the function is pigAge_converter. Later variations rename both. Import the names this question gives you.",
        "One year scales by the ratio inside the module. Print the returned number, not age * ratio computed a second time beside it, unless that is how you fill the sentence.",
        "Sentence shape: 8 pig years is equivalent to 40 in human years",
        "No colon, no period, no extra words.",
    ]
    cousin = "Chapter 29 does not use a custom module. The nearest habit is 29.11, where a function result is dropped into a fixed sentence."
    built = []
    for index, (module, function, animal, ratio, sample) in enumerate(scenarios, start=1):
        filename = f"{module}.py"
        module_code = age_module(function, ratio, animal)
        prompt = f"""
Practice Lab 30.15 pattern. {animal.title()} age {index}.

A module named {module} is already available. It defines {function}(age).
One {animal} year equals {ratio} human years. The function does that conversion.

Read one integer {animal} age and print:

input_age {animal} years is equivalent to converted_age in human years

Sample input:
{sample}
"""
        code = sol_age(module, function, animal)
        files = {filename: module_code}
        tests = []
        for name, age, visible in [("Sample", sample, True), ("Zero", 0, False), ("One", 1, False), ("Ten", 10, False)]:
            tests.append(
                {
                    "name": name,
                    "stdin": stdin_lines([age]),
                    "visible": visible,
                    "oracle": oracle_age(age, animal, ratio),
                }
            )
        built.append(
            q(
                15,
                index,
                f"{animal.title()} age {index}",
                prompt,
                code,
                concepts,
                blueprint,
                gotchas,
                cousin,
                tests,
                files,
            )
        )
    return built


def main() -> None:
    bank = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(bank, indent=2) + "\n")
    print(f"wrote {OUT} ({len(bank['questions'])} questions)")


if __name__ == "__main__":
    main()
