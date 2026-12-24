"""`haenv bench`: run or score a model or an agent on the fixed question set of the published board.

SYNTHETIC data, evaluation only, not medical advice.
"""

from haenv.bench.session import questions
from haenv.interaction.recorded import load_answers

__all__ = ["questions", "load_answers"]
