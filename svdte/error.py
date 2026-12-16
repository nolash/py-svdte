"""!Custom error types for `svdte`.
"""

class IrrelevantEntityError(Exception):
    """!None of the entities in the DTE asset is relevant for the current operation.
    """
    pass
