"""Executable, primary-source verified clinical criterion packages and single-fact grid solver."""
from .conditions import GraphError
from .criterion_grid import design
from .criterion_packages import evaluate, load_packages, quantity_map

__all__ = ["GraphError", "design", "evaluate", "load_packages", "quantity_map"]
