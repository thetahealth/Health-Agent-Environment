"""The clinical graph: conditions, what they show, how they are diagnosed, and what they are mistaken for.

The data are the YAML files under ``graph/``; every statement names the public source it comes from.
Education and evaluation only, not medical advice.
"""
from haenv.graph.model import Graph, load

__all__ = ["Graph", "load"]
