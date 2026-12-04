"""The main script that will run the different algorithms and compare run-times.
"""


import re
from time import time
from random import randint
from collections.abc import Callable
from discrete_log import (baby_step_giant_step,
                          pohlig_hellman,
                          pollards_rho,
                          pollards_kangaroo,
                          parallel_pohlig_hellman,
                          utils)


# Terminal print colours. Code adapted from:
# https://stackoverflow.com/questions/287871/how-do-i-print-colored-text-to-the-terminal
COLOURS = {
    "HEADER": '\033[95m',
    "OKBLUE": '\033[94m',
    "OKCYAN": '\033[96m',
    "OKGREEN": '\033[92m',
    "WARNING": '\033[93m',
    "FAIL": '\033[91m',
    "ENDC": '\033[0m',
    "BOLD": '\033[1m',
    "UNDERLINE": '\033[4m'
}

# Matches ANSI colour codes, so they can be ignored when measuring column widths.
ANSI_ESCAPE = re.compile(r"\033\[[0-9;]*m")

BANNER_WIDTH = 74


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def colour(text, *names: str) -> str:
    """Wraps text in one or more terminal colour codes.

    Args:
        text: The value to colour (converted to str).
        *names (str): Keys of COLOURS to apply, e.g. "OKGREEN", "BOLD".

    Returns:
        str: The coloured text.
    """
    codes = "".join(COLOURS[name] for name in names)
    return f"{codes}{text}{COLOURS['ENDC']}"


def visible_len(text: str) -> int:
    """Length of a string as it appears on screen (ignoring colour codes)."""
    return len(ANSI_ESCAPE.sub("", text))


def align(text: str, width: int, how: str) -> str:
    """Pads text to a width, ignoring colour codes.

    Args:
        text (str): The text to pad.
        width (int): The target visible width.
        how (str): "<" (left), ">" (right) or "^" (centre).

    Returns:
        str: The padded text.
    """
    padding = max(width - visible_len(text), 0)
    if how == "<":
        return text + " " * padding
    if how == ">":
        return " " * padding + text
    left = padding // 2
    return " " * left + text + " " * (padding - left)


def format_time(seconds: float) -> str:
    """Formats a duration with a sensible unit (µs, ms or s)."""
    if seconds < 1e-3:
        return f"{seconds * 1e6:.1f} µs"
    if seconds < 1:
        return f"{seconds * 1e3:.2f} ms"
    return f"{seconds:.3f} s"


def banner(title: str) -> None:
    """Prints a full-width section banner."""
    print(colour(f" {title} ".center(BANNER_WIDTH, "="), "HEADER", "BOLD"))


class Table:
    """A box-drawn table that can print its rows one at a time.

    Printing row by row means long-running tests show progress as they finish,
    so column widths must be known up front.
    """

    def __init__(self, columns: list[tuple[str, int, str]], indent: int = 2):
        """
        Args:
            columns (list[tuple[str, int, str]]): (header, min width, alignment)
                for each column. Alignment is "<", ">" or "^".
            indent (int, optional): Spaces before the table. Defaults to 2.
        """
        self.headers = [header for header, _, _ in columns]
        self.widths = [max(len(header), width) for header, width, _ in columns]
        self.aligns = [how for _, _, how in columns]
        self.indent = " " * indent

    def _rule(self, left: str, middle: str, right: str) -> str:
        return self.indent + left + middle.join("─" * (w + 2) for w in self.widths) + right

    def _line(self, cells: list, aligns: list[str]) -> str:
        parts = [align(str(cell), width, how)
                 for cell, width, how in zip(cells, self.widths, aligns)]
        return self.indent + "│ " + " │ ".join(parts) + " │"

    def top(self) -> None:
        """Prints the top border and the header row."""
        print(self._rule("┌", "┬", "┐"))
        print(self._line([colour(h, "BOLD") for h in self.headers], ["^"] * len(self.headers)))
        print(self._rule("├", "┼", "┤"))

    def row(self, cells: list) -> None:
        """Prints a single data row."""
        print(self._line(cells, self.aligns), flush=True)

    def separator(self) -> None:
        """Prints a horizontal line between rows."""
        print(self._rule("├", "┼", "┤"))

    def bottom(self) -> None:
        """Prints the bottom border."""
        print(self._rule("└", "┴", "┘"))


def print_table(headers: list[str], rows: list, aligns: list[str], indent: int = 2) -> None:
    """Prints a complete table, sizing each column to fit its contents.

    Args:
        headers (list[str]): The column headers.
        rows (list): The rows; each is a list of cells. A None row draws a separator.
        aligns (list[str]): The alignment for each column ("<", ">" or "^").
        indent (int, optional): Spaces before the table. Defaults to 2.
    """
    widths = [len(h) for h in headers]
    for row in rows:
        if row is not None:
            widths = [max(w, visible_len(str(cell))) for w, cell in zip(widths, row)]
    table = Table(list(zip(headers, widths, aligns)), indent)
    table.top()
    for row in rows:
        if row is None:
            table.separator()
        else:
            table.row(row)
    table.bottom()


# ---------------------------------------------------------------------------
# Test suite
# ---------------------------------------------------------------------------

def fail(
    *args
    ) -> int:
    """Dummy functin to fail all tests.

    Returns:
        int: 0 on all inputs.
    """
    _ = args
    return 0


def pprint_tests(tests: list[tuple]) -> None:
    """Pretty print function for the list of test cases.

    Args:
        tests (list[tuple]): A list of tuples of values (g, h, p)
    """
    rows = [[i, g, h, p, utils.smoothness(p-1)] for i, (g, h, p) in enumerate(tests, 1)]
    print_table(["No.", "g", "h", "p", "Smoothness of p-1"], rows, [">", ">", ">", ">", ">"])


def pprint_summary(functions: list[Callable], timings: dict, total: int) -> None:
    """Prints a pass/fail and run-time summary for each function.

    Args:
        functions (list[Callable]): The functions that were tested.
        timings (dict): Function name -> list of (passed, seconds) per test.
        total (int): The number of tests.
    """
    rows = []
    for func in functions:
        runs = timings[func.__name__]
        passed = sum(ok for ok, _ in runs)
        total_time = sum(t for _, t in runs)
        status = colour("PASS", "OKGREEN", "BOLD") if passed == total \
            else colour("FAIL", "FAIL", "BOLD")
        rows.append([func.__name__, f"{passed}/{total}", status,
                     format_time(total_time), format_time(total_time / total)])
    print_table(["Function", "Passed", "Status", "Total time", "Mean time"],
                rows, ["<", "^", "^", ">", ">"])


def pprint_comparison(functions: list[Callable], timings: dict, total: int) -> None:
    """Prints a test-by-function grid of run-times, highlighting the fastest per test.

    Args:
        functions (list[Callable]): The functions that were tested.
        timings (dict): Function name -> list of (passed, seconds) per test.
        total (int): The number of tests.
    """
    names = [func.__name__ for func in functions]
    rows = []
    for i in range(total):
        runs = [timings[name][i] for name in names]
        passed_times = [t for ok, t in runs if ok]
        fastest = min(passed_times) if passed_times else None
        cells = []
        for ok, t in runs:
            if not ok:
                cells.append(colour(f"✗ {format_time(t)}", "FAIL"))
            elif t == fastest and len(names) > 1:
                cells.append(colour(format_time(t), "OKGREEN", "BOLD"))
            else:
                cells.append(format_time(t))
        rows.append([i + 1, *cells])
    print_table(["No.", *names], rows, [">"] + [">"] * len(names))
    if len(names) > 1:
        print(f"  {colour('Green', 'OKGREEN', 'BOLD')} = fastest correct result, "
              f"{colour('✗', 'FAIL')} = wrong or no result")


def pprint_results(results: dict) -> None:
    """Pretty print function for the results dictionary returned by the test suites.

    Args:
        results (dict): Function name -> list of {"g", "h", "p", "x", "time"}.
    """
    rows = []
    for name, runs in results.items():
        if rows:
            rows.append(None)
        for run in runs:
            rows.append([name, run["g"], run["h"], run["p"], run["x"], format_time(run["time"])])
    if not rows:
        print("  (no passing results)")
        return
    print_table(["Function", "g", "h", "p", "x", "Time"], rows, ["<", ">", ">", ">", ">", ">"])


def _run_test(
    func: Callable,
    test: tuple,
    index: int,
    table: Table
    ) -> tuple[dict | None, tuple[bool, float]]:
    """Run one test and display its result."""
    start = time()
    x_result = func(*test)
    elapsed = time() - start
    ok = x_result is not None and utils.verify(*test, x_result)
    if ok:
        table.row([index, x_result, colour("✓", "OKGREEN"), format_time(elapsed)])
        test_result = {"g": test[0],
                       "h": test[1],
                       "p": test[2],
                       "x": x_result,
                       "time": elapsed}
    else:
        table.row([index, colour(x_result, "FAIL"), colour("✗", "FAIL"),
                   format_time(elapsed)])
        test_result = None
    return test_result, (ok, elapsed)


def _test_function(
    func: Callable,
    tests: list[tuple],
    num_width: int,
    x_width: int
    ) -> tuple[list[dict], list[tuple[bool, float]], bool]:
    """Run and display tests for one function."""
    print(f"\n  Testing function {colour(func.__name__, 'OKCYAN', 'BOLD')}")
    table = Table([("No.", num_width, ">"),
                   ("x", x_width, ">"),
                   ("Result", 6, "^"),
                   ("Time", 10, ">")])
    table.top()
    function_results = []
    function_timings = []
    passed = 0
    for i, test in enumerate(tests, 1):
        test_result, test_timing = _run_test(func, test, i, table)
        function_timings.append(test_timing)
        if test_result is not None:
            passed += 1
            function_results.append(test_result)
    table.bottom()
    all_passed = passed == len(tests)
    print(colour(
        f"  Passed [{passed}/{len(tests)}] tests: "
        f"{'passed' if all_passed else 'failed'}",
        "OKGREEN" if all_passed else "FAIL"))
    return function_results, function_timings, all_passed


def fixed_test_functions(
    functions: list[Callable],
    tests: list[tuple]
    ) -> dict:
    """Test suite for the multiple discrete logarithm algorithms on fixed test cases.

    Args:
        functions (list[Callable]): A list of the functions to be tested.
        tests (list[tuple]): A list of tuples of values (g, h, p).

    Returns:
        dict: The results of the tests.
    """
    banner("Begin Test Suite")

    print(colour("\nTest cases:", "BOLD"))
    pprint_tests(tests)

    print(colour("\nBegin tests:", "BOLD"))
    passed_functions = []
    failed_functions = []
    results = {}
    # Every run (passed or not), kept for the summary tables only.
    timings = {}
    total = len(tests)
    num_width = len(str(total))
    x_width = max(len(str(p - 1)) for _, _, p in tests)
    for func in functions:
        function_results, function_timings, all_passed = _test_function(
            func, tests, num_width, x_width)
        results[func.__name__] = function_results
        timings[func.__name__] = function_timings
        if all_passed:
            passed_functions.append(func)
        else:
            failed_functions.append(func)

    print(colour("\nSummary:", "BOLD"))
    pprint_summary(functions, timings, total)

    print(colour("\nRun-time comparison:", "BOLD"))
    pprint_comparison(functions, timings, total)

    print()
    if passed_functions:
        print(colour(f"Functions passed: [{len(passed_functions)}/{len(functions)}]: "
                     f"{', '.join(func.__name__ for func in passed_functions)}", "OKGREEN"))
    if failed_functions:
        print(colour(f"Functions failed: [{len(failed_functions)}/{len(functions)}]: "
                     f"{', '.join(func.__name__ for func in failed_functions)}", "FAIL"))
    banner("End Test Suite")
    print()
    return results


def random_test_functions(functions: list[Callable], g: int, p: int, num_tests: int = 10) -> dict:
    """Generates random tests from a generator and prime, and tests the funcitons.

    Args:
        functions (list[Callable]): The list of functions to test.
        g (int): The generator of the group.
        p (int): The prime base of the group.
        num_tests (int, optional): The number of random tests to generate. Defaults to 10.

    Returns:
        dict: The results of the tests.
    """

    tests = []
    for _ in range(num_tests):
        test = generate_random_test(g, p)
        tests.append(test)

    return fixed_test_functions(functions, tests)


def generate_random_test(g: int, p: int) -> tuple[int, int, int]:
    """Generates a random discrete log to automate testing on specific primes.

    Args:
        g (int): The generator of the group.
        p (int): The prime base of the group.

    Returns:
        tuple[int, int, int]: A tuple of (g, h, p)
    """
    x = randint(1, p-1)
    h = pow(g, x, p)
    return (g, h, p)


def main():
    """Runs the DLP algorithms on random inputs and compares the run-times.
    """
    # [ ( g, h, p ) ]
    basic_tests = [                     # Smoothness:
        (2, 7, 11),                     # 5
        (2, 435, 2579),                 # 1289
        (2, 5189, 94109),               # 3361
        (2, 255439, 377327),            # 5099
        (2, 5, 1019),                   # 509
        (2, 2220359, 2674621),          # 127
        (2, 21854006, 78386653),        # 75083
        (2, 956553292, 1001100283),     # 5573
    ]
    all_functions = [
        baby_step_giant_step,
        pollards_rho,
        pollards_kangaroo,
        pohlig_hellman,
        parallel_pohlig_hellman
    ]
    print(colour("Testing all functions...", "BOLD"))
    fixed_test_functions(all_functions, basic_tests)

    print(colour("Testing serial vs parallel Pohlig-Hellman...", "BOLD"))
    parallel_tests = [
        (2, 249617749644, 865849357141),    # 674117
        (2, 655562086919, 4580442851111),   # 9067
        (7894352216, 355407489, 604604729), # 997
        (2, 18625593847, 8696209053167)     # 5257683829
    ]
    fixed_test_functions([pohlig_hellman, parallel_pohlig_hellman], parallel_tests)

    parallel_generator, parallel_prime = 2, 8696209053167
    print(colour(f"Testing serial vs parallel Pohlig-Hellman on g={parallel_generator}, p={
        parallel_prime}...", "BOLD"))
    results = random_test_functions(
        [pohlig_hellman, parallel_pohlig_hellman],
        parallel_generator,
        parallel_prime)
    print(colour("\nResults:", "BOLD"))
    pprint_results(results)


if __name__ == "__main__":
    main()
