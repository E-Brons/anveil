/* pal/host/pal.c — Host unit-test PAL (plain C99, no system dependencies).
 *
 * All state lives in arrays indexed by GPIO pin number (0–47 covers nRF52840).
 * Tests control the environment via the pal_host_* helpers declared below.
 */
#include "pal.h"
#include <stdint.h>
#include <stdbool.h>

/* ── Test-control helpers (declare in test source or a test header) ─────── */

static bool     g_gpio[48]    = {false};
static uint32_t g_ticks_ms    = 0;
static uint16_t g_adc_val[48] = {0};      /* raw 0–65535 per pin */
static uint32_t g_pwm_freq[48] = {0};
static uint16_t g_pwm_duty[48] = {0};
static bool     g_pwm_on[48]   = {false};

void pal_host_set_gpio(uint32_t pin, bool value)    { g_gpio[pin] = value; }
void pal_host_set_ticks(uint32_t t)                 { g_ticks_ms = t; }
void pal_host_set_adc(uint32_t pin, uint16_t val)   { g_adc_val[pin] = val; }
bool pal_host_get_gpio(uint32_t pin)                { return g_gpio[pin]; }
uint32_t pal_host_get_pwm_freq(uint32_t pin)        { return g_pwm_freq[pin]; }
uint16_t pal_host_get_pwm_duty(uint32_t pin)        { return g_pwm_duty[pin]; }
bool pal_host_get_pwm_on(uint32_t pin)              { return g_pwm_on[pin]; }

/* ── GPIO ──────────────────────────────────────────────────────────────── */

void pal_gpio_input_init(uint32_t pin, pal_pull_t pull) {
    (void)pull;
    g_gpio[pin] = false;
}

void pal_gpio_output_init(uint32_t pin, bool initial_value) {
    g_gpio[pin] = initial_value;
}

bool pal_gpio_read(uint32_t pin) {
    return g_gpio[pin];
}

void pal_gpio_write(uint32_t pin, bool value) {
    g_gpio[pin] = value;
}

/* ── PWM ───────────────────────────────────────────────────────────────── */

void pal_pwm_init(uint32_t pin)  { (void)pin; }

void pal_pwm_set(uint32_t pin, uint32_t freq_hz, uint16_t duty_0_65535) {
    g_pwm_freq[pin] = freq_hz;
    g_pwm_duty[pin] = duty_0_65535;
    g_pwm_on[pin]   = true;
}

void pal_pwm_stop(uint32_t pin) {
    g_pwm_on[pin]   = false;
    g_pwm_freq[pin] = 0;
    g_pwm_duty[pin] = 0;
}

void pal_pwm_deinit(uint32_t pin) { pal_pwm_stop(pin); }

/* ── ADC ───────────────────────────────────────────────────────────────── */

void     pal_adc_init(uint32_t pin)  { (void)pin; }
uint16_t pal_adc_read(uint32_t pin)  { return g_adc_val[pin]; }

/* ── Ticks ─────────────────────────────────────────────────────────────── */

uint32_t pal_ticks_ms(void) { return g_ticks_ms; }
