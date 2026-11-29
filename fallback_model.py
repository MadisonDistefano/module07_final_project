# fallback_model.py
# Author: Madison DiStefano


class FallbackModel:
    """Try the primary model first, then use the backup if needed."""

    def __init__(self, primary, backup):
        """Store the primary and backup models."""
        self.primary = primary
        self.backup = backup

    def decide(self, instructions, history, tools):
        """Use the backup model if the primary model is unavailable."""
        decision = self.primary.decide(instructions, history, tools)

        if decision is None:
            return self.backup.decide(instructions, history, tools)

        return decision
