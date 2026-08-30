"""User-facing boundary errors."""


class ScenarioError(ValueError):
    """Raised when a scenario cannot be parsed into the public model."""


class OutputError(ValueError):
    """Raised when a complete output directory cannot be published."""


class VerificationError(ValueError):
    """Raised when a saved plan is not the canonical plan for its scenario."""
