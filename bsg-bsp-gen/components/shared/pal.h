/* pal.h — Platform Abstraction Layer
 *
 * Drivers call only these functions; no direct register access.
 * Two implementations exist:
 *   pal/nrf52840/pal.c  — target (nrfx GPIO, PWM, SAADC, supervisor ticks)
 *   pal/host/pal.c      — host unit-test build (fake state, controllable ticks)
 */
#pragma once

#include <stdbool.h>
#include <stdint.h>

typedef enum {
    PAL_PULL_NONE = 0,
    PAL_PULL_UP,
    PAL_PULL_DOWN,
} pal_pull_t;

/* ── GPIO ──────────────────────────────────────────────────────────────── */

void pal_gpio_input_init(uint32_t pin, pal_pull_t pull);
void pal_gpio_output_init(uint32_t pin, bool initial_value);
bool pal_gpio_read(uint32_t pin);
void pal_gpio_write(uint32_t pin, bool value);

/* ── PWM ───────────────────────────────────────────────────────────────── */

/* Init must be called once with the pin before any pal_pwm_set calls. */
void pal_pwm_init(uint32_t pin);
/* Set frequency + duty cycle (duty_0_65535: 0=off, 65535=100%). */
void pal_pwm_set(uint32_t pin, uint32_t freq_hz, uint16_t duty_0_65535);
void pal_pwm_stop(uint32_t pin);
void pal_pwm_deinit(uint32_t pin);

/* ── ADC ───────────────────────────────────────────────────────────────── */

/* pin is the GPIO pin number; nrf52840 PAL derives AIN channel internally. */
void    pal_adc_init(uint32_t pin);
uint16_t pal_adc_read(uint32_t pin);   /* returns 0–65535 */

/* ── Ticks ─────────────────────────────────────────────────────────────── */

uint32_t pal_ticks_ms(void);
