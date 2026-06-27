/* pal/nrf52840/pal.c — nRF52840 PAL using nrfx 1.x and supervisor ticks.
 *
 * Build context: compiled as part of CircuitPython ports/nrf firmware.
 * Include paths provided by the CP build system:
 *   nrfx/hal/         — nrf_gpio.h, nrf_pwm.h, nrf_saadc.h
 *   nrfx/drivers/include/   — nrfx_pwm.h, nrfx_saadc.h
 *   supervisor/shared/ — tick.h
 */
#include "hal/nrf_gpio.h"
#include "nrfx_pwm.h"
#include "nrfx_saadc.h"
#include "supervisor/shared/tick.h"
#include "pal.h"

/* ── GPIO ──────────────────────────────────────────────────────────────── */

void pal_gpio_input_init(uint32_t pin, pal_pull_t pull) {
    nrf_gpio_pin_pull_t p;
    switch (pull) {
        case PAL_PULL_UP:   p = NRF_GPIO_PIN_PULLUP;   break;
        case PAL_PULL_DOWN: p = NRF_GPIO_PIN_PULLDOWN; break;
        default:            p = NRF_GPIO_PIN_NOPULL;   break;
    }
    nrf_gpio_cfg_input(pin, p);
}

void pal_gpio_output_init(uint32_t pin, bool initial_value) {
    nrf_gpio_cfg_output(pin);
    nrf_gpio_pin_write(pin, initial_value ? 1u : 0u);
}

bool pal_gpio_read(uint32_t pin) {
    return nrf_gpio_pin_read(pin) != 0u;
}

void pal_gpio_write(uint32_t pin, bool value) {
    nrf_gpio_pin_write(pin, value ? 1u : 0u);
}

/* ── PWM — single instance, single channel ─────────────────────────────── */
/* Multi-instance support: allocate additional nrfx_pwm_t instances as needed. */

static nrfx_pwm_t  m_pwm          = NRFX_PWM_INSTANCE(0);
static bool        m_pwm_running  = false;
static uint16_t    m_pwm_seq[4]   = {0, 0, 0, 0};

void pal_pwm_init(uint32_t pin) {
    (void)pin;  /* pin stored at pal_pwm_set time */
}

void pal_pwm_set(uint32_t pin, uint32_t freq_hz, uint16_t duty_0_65535) {
    if (m_pwm_running) {
        nrfx_pwm_stop(&m_pwm, true);
        nrfx_pwm_uninit(&m_pwm);
        m_pwm_running = false;
    }

    /* Choose base clock to keep top_value in [2, 32767]. */
    nrf_pwm_clk_t clk;
    uint32_t      top;
    if (freq_hz <= 2000u) {
        clk = NRF_PWM_CLK_125kHz;
        top = 125000u / freq_hz;
    } else if (freq_hz <= 16000u) {
        clk = NRF_PWM_CLK_1MHz;
        top = 1000000u / freq_hz;
    } else {
        clk = NRF_PWM_CLK_16MHz;
        top = 16000000u / freq_hz;
    }
    if (top > 32767u) top = 32767u;
    if (top < 2u)     top = 2u;

    nrfx_pwm_config_t cfg = {
        .output_pins  = { (uint8_t)pin, NRFX_PWM_PIN_NOT_USED,
                          NRFX_PWM_PIN_NOT_USED, NRFX_PWM_PIN_NOT_USED },
        .irq_priority = 7,
        .base_clock   = clk,
        .count_mode   = NRF_PWM_MODE_UP,
        .top_value    = (uint16_t)top,
        .load_mode    = NRF_PWM_LOAD_COMMON,
        .step_mode    = NRF_PWM_STEP_AUTO,
    };
    nrfx_pwm_init(&m_pwm, &cfg, NULL);  /* nrfx 1.x: 3-arg form */

    uint16_t dc = (uint16_t)((uint32_t)duty_0_65535 * top / 65535u);
    m_pwm_seq[0] = dc;  /* bit15=0: non-inverted polarity */

    nrf_pwm_sequence_t seq = {
        .values.p_common = m_pwm_seq,
        .length          = NRF_PWM_VALUES_LENGTH(m_pwm_seq),
        .repeats         = 0,
        .end_delay       = 0,
    };
    nrfx_pwm_simple_playback(&m_pwm, &seq, 0, NRFX_PWM_FLAG_LOOP);
    m_pwm_running = true;
}

void pal_pwm_stop(uint32_t pin) {
    (void)pin;
    if (m_pwm_running) {
        nrfx_pwm_stop(&m_pwm, true);
        m_pwm_running = false;
    }
}

void pal_pwm_deinit(uint32_t pin) {
    pal_pwm_stop(pin);
    nrfx_pwm_uninit(&m_pwm);
}

/* ── ADC — blocking single-shot via nrfx_saadc 1.x ───────────────────── */

/* Maps nRF52840 GPIO pin number to SAADC AIN input. */
static nrf_saadc_input_t pin_to_ain(uint32_t pin) {
    switch (pin) {
        case  2: return NRF_SAADC_INPUT_AIN0;
        case  3: return NRF_SAADC_INPUT_AIN1;
        case  4: return NRF_SAADC_INPUT_AIN2;
        case  5: return NRF_SAADC_INPUT_AIN3;
        case 28: return NRF_SAADC_INPUT_AIN4;
        case 29: return NRF_SAADC_INPUT_AIN5;
        case 30: return NRF_SAADC_INPUT_AIN6;
        case 31: return NRF_SAADC_INPUT_AIN7;  /* BATTERY net */
        default: return NRF_SAADC_INPUT_DISABLED;
    }
}

void pal_adc_init(uint32_t pin) {
    nrfx_saadc_config_t cfg = NRFX_SAADC_DEFAULT_CONFIG;
    nrfx_saadc_init(&cfg, NULL);

    nrf_saadc_channel_config_t ch = NRF_SAADC_CHANNEL_CONFIG_SE(pin_to_ain(pin));
    nrfx_saadc_channel_init(0, &ch);
}

uint16_t pal_adc_read(uint32_t pin) {
    (void)pin;
    nrf_saadc_value_t raw;
    nrfx_saadc_sample_convert(0, &raw);
    if (raw < 0) raw = 0;
    /* 12-bit (0–4095) → 16-bit (0–65535) */
    return (uint16_t)((uint32_t)(uint16_t)raw * 65535u / 4095u);
}

/* ── Ticks ─────────────────────────────────────────────────────────────── */

uint32_t pal_ticks_ms(void) {
    return supervisor_ticks_ms32();
}
