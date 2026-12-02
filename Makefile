all:
	python setup.py build sdist

docs:
	doxygen svdte.doxygen


test:
	python -m unittest discover -s tests
