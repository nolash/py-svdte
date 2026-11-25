import logging
import sys

from svdte.dte import DTEType
from svdte.schema import template_from

logging.basicConfig(level=logging.DEBUG)

if __name__ == '__main__':
    k = sys.argv[1].upper()
    v = getattr(DTEType, k)
    print(template_from(v))
