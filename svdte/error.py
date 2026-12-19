"""!Custom error types for `svdte`.
"""

class IrrelevantEntityError(Exception):
    """!None of the entities in the DTE asset is relevant for the current operation.
    """
    pass


class QueueSequenceError(Exception):
    """!Queue step has been called out of sequence.
    """
    pass


class QueueBlockError(Exception):
    """!Queue step has been called out of sequence.
    """
    pass
