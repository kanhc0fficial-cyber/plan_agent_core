class NotFoundError(Exception):
    """Requested domain entity does not exist in the current workspace."""


class ConflictError(Exception):
    """Requested state transition conflicts with current state."""
