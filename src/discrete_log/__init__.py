"""Implementations of different Discrete Logarithm algorithms.

Example:
>>> from discrete_log import baby_step_giant_step  # Shank's algorithm for DLP
>>> from discrete_log import utils  # Utility functions
>>> x = baby_step_giant_step(2, 7, 11)  # Calculate the discrete log x
>>> print(x)
7
>>> print(utils.verify(2, 7, 11, x))  # Verify the answer is correct
True
"""
from .baby_step_giant_step import baby_step_giant_step
from .parallel_pohlig_hellman import parallel_pohlig_hellman
from .pohlig_hellman import pohlig_hellman
from .pollards_kangaroo import pollards_kangaroo
from .pollards_rho import pollards_rho


__all__ = [
    "baby_step_giant_step",
    "parallel_pohlig_hellman",
    "pohlig_hellman",
    "pollards_kangaroo",
    "pollards_rho"
]


VERSION = "0.4.2"
