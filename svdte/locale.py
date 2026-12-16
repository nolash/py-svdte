"""!Translation handling.
"""
import os
import gettext

from svdte.registry import data_path

fp = os.path.join(data_path, 'locale')

gettext.bindtextdomain('svdte', fp)

tr = gettext.gettext
