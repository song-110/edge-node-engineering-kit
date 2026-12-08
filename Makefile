.PHONY: check check-python check-c clean

PYTHON ?= python
CC ?= cc
CFLAGS ?= -std=c11 -Wall -Wextra -Werror -Iinclude

check: check-python check-c

check-python:
	PYTHONPATH=src $(PYTHON) -m edgekit.cli validate examples
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests -v
	$(PYTHON) tools/release_audit.py .

check-c:
	mkdir -p build
	$(CC) $(CFLAGS) \
		examples/c/sensor_adapter_example.c \
		src/edgekit/sensor.c \
		tests/c/sensor_api_test.c \
		-o build/sensor_api_test
	./build/sensor_api_test

clean:
	rm -rf build
