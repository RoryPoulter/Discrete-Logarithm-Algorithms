"""The main script that will run the different algorithms and compare run-times.
"""


from test import (colour,
                  fixed_test_functions,
                  random_test_functions,
                  pprint_results)
from discrete_log import (baby_step_giant_step,
                          pohlig_hellman,
                          pollards_rho,
                          pollards_kangaroo,
                          parallel_pohlig_hellman)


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
