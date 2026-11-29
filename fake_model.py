# fake_model.py
# Author: Madison DiStefano


class FakeModel:
    """A model for tests that plays back prepared decisions."""

    def __init__(self, decisions):
        """Store the decisions to play back, in order."""
        self.decisions = decisions
        self.calls = 0

    def decide(self, instructions, history, tools):
        """Return the next decision in the list."""
        if self.calls >= len(self.decisions):
            return None

        decision = self.decisions[self.calls]
        self.calls += 1
        return decision
