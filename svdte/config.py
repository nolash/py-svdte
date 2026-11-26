import logging
import os

import confini

from .base import data_path
schema_path = os.path.join(data_path, 'config')

logg = logging.getLogger('config')


Cfg = confini.Config

def load_config(config_dir, env_prefix='SVDTE'):
    """Load configuration from the given directory path.

    All files ending with `.ini` will be read and merged. There is no guarantee in which order they will be applied.

    :param config_dir: Configuration path.
    :type config_dir: str
    :return: Configuration
    :rtype: Cfg

    """
    o = Cfg(schema_path, override_dirs=[config_dir], env_prefix=env_prefix)
    o.process()
    return o
