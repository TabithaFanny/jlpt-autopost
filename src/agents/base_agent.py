"""
Base Agent class for all agents in the system.
"""


class Agent:
    """Base class for all agents."""

    role: str = "base"
    goal: str = ""

    def execute(self, *args, **kwargs):
        """Execute the agent's main task."""
        raise NotImplementedError("Subclasses must implement execute()")

    def review(self) -> bool:
        """Review the agent's output and return True if acceptable."""
        raise NotImplementedError("Subclasses must implement review()")
