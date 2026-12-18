"""!External correspondance about DTE asset lifecycles.
"""
import enum


class ReceiptFlag(enum.IntEnum):
    ## Include a plain text in the notification.
    PLAIN = 1
    ## Include a formatted text in the notification.
    FORMATTED = 2
    ## Include the serialized json of the DTE.
    EXPORT = 4
    ## Create a graphical representation of the DTE.
    PRINTABLE = 8


class ReceiptRender:
    """!Interface for rendering notification content from DTE and optional extra information.
    """

    def render(self, dte, render_mode=ReceiptFlag.PLAIN, extra=None):
        """!Renders a DTE.

        The render mode decides what content should be part of the result, or'd together. For example, an SMS describing the time and date and amount of a purchase would have simply ReceiptFlag.PLAIN. Whereas a full email could have all four; `ReceiptType.PLAIN | ReceiptType.FORMATTED | ReceiptType.EXPORT | ReceiptType.PRINTABLE`

        Extra data can be passed to the renderer. The interpretation of this extra data can have any form and is implementation dependent.

        The return value from this method is a list of 3-element tuples, containing the elements to be sent through the `ReceiptBase` implementation. The tuples contain the content itself, the MIME type of the content, and the encoding of the content, in that order. If the *encoding* of the content is irrelevant, the second element will be `None`.

        For example, In the case of an email message render, there would only be one element, most likely a multipart message with any export and printable part attached.

        Or, in the case of an instant messenger render, there may be separate messages for each item to be transmitted, e.g. one for a PDF, one for a JSON document, and one textual description.

        @param dte The DTE to render
        @param render_mode `RenderMode` bit flags or'd together (see description above).
        @param extra Custom data to pass to the renderer.
        @return A list of 3-element tuples (see description above).
        """
        return NotImplementedError()



class ReceiptBase:
    """!Interface for sending receipts as notification messages.

    @param cfg Global configurations across all notification types.
    @param render Renderer to use for the notification generation.
    """
    def __init__(self, cfg, render=None):
        self.cfg = cfg
        self.renderer = render


    def probe(self):
        """!Do preliminary checks to verify that the notification endpoint is available and can be authenticated against.

        @return True
        """
        return NotImplementedError()


    def send(self, dte, recipients=[], extra=None):
        """!Send a receipt for the given DTE.

        An implementer must provide a default renderer if no renderer is supplied as an argument.

        @param dte A DTE object to be rendered.
        @param render A rendeer 
        """
        return NotImplementedError() 
