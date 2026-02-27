from dataclasses import dataclass
from typing import List


@dataclass
class CuttingStockInstance:
    roll_length: int
    product_lengths: List[int]
    demands: List[int]


@dataclass
class Pattern:
    quantities: List[int]