# Makefile — Host unit tests for Anveil BSP C drivers
#
# Compiles each driver + host PAL natively on Mac/Linux using the system C compiler.
# No ARM toolchain, no CircuitPython, no hardware required.
#
# Usage:
#   make          — build and run all tests
#   make test_button — build and run button test only
#   make clean    — remove built artifacts

CC      = cc
CFLAGS  = -std=c99 -Wall -Wextra -Werror -g \
          -I../components/shared \
          -I../components/button/driver \
          -I../components/simple_led/driver \
          -I../components/gp_output/driver \
          -I../components/passive_piezo/driver \
          -I../components/adc_in/driver

PAL_HOST = ../components/shared/pal/host/pal.c

TESTS = test_button test_simple_led test_gp_output test_passive_piezo test_adc_in

.PHONY: all clean $(TESTS)

all: $(TESTS)
	@echo "All tests passed."

test_button: test_button.c \
             ../components/button/driver/button.c \
             $(PAL_HOST)
	$(CC) $(CFLAGS) -o $@ $^
	./$@
	@echo "PASS: $@"

test_simple_led: test_simple_led.c \
                 ../components/simple_led/driver/simple_led.c \
                 $(PAL_HOST)
	$(CC) $(CFLAGS) -o $@ $^
	./$@
	@echo "PASS: $@"

test_gp_output: test_gp_output.c \
                ../components/gp_output/driver/gp_output.c \
                $(PAL_HOST)
	$(CC) $(CFLAGS) -o $@ $^
	./$@
	@echo "PASS: $@"

test_passive_piezo: test_passive_piezo.c \
                    ../components/passive_piezo/driver/passive_piezo.c \
                    $(PAL_HOST)
	$(CC) $(CFLAGS) -o $@ $^
	./$@
	@echo "PASS: $@"

test_adc_in: test_adc_in.c \
             ../components/adc_in/driver/adc_in.c \
             $(PAL_HOST)
	$(CC) $(CFLAGS) -o $@ $^
	./$@
	@echo "PASS: $@"

clean:
	rm -f $(TESTS)
