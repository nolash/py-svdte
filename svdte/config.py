import logging
import os

import confini

from .base import data_path
schema_path = os.path.join(data_path, 'config')

logg = logging.getLogger('config')


def load_config(config_dir):
    o = confini.Config(schema_path, override_dirs=[config_dir], env_prefix='SVDTE')
    o.process()
    return o
