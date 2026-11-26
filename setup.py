import os

script_dir = os.path.realpath(os.path.dirname(__file__))
req_path = os.path.join(script_dir, 'requirements.txt')

requirements = []
f = open(req_path, 'r')
while True:
    v = f.readline()
    if len(v) == 0:
        break
    requirements.append(v)

from setuptools import setup

setup(
        install_requires=requirements,
        )
