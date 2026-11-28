all:
	python setup.py build sdist

docs:
	doxygen svdte.doxygen
