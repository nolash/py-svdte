import os
import gettext

from svdte.dte.registry import data_path

fp = os.path.join(data_path, 'locale')

gettext.bindtextdomain('svdte', fp)

tr = gettext.gettext
