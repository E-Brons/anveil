/* passive_piezo.c — Passive piezo driver using PAL PWM.
 *
 * duty_pct: 0–100. 50% recommended for maximum acoustic amplitude (square wave).
 */
#include "passive_piezo.h"

void passive_piezo_init(passive_piezo_t *pz, uint32_t pin, bool active_high) {
    (void)active_high;  /* PWM drives tone; polarity is handled by pal_pwm_set */
    pz->pin         = pin;
    pz->active_high = active_high;
    pz->running     = false;
    pal_pwm_init(pin);
}

void passive_piezo_start(passive_piezo_t *pz, uint32_t freq_hz, uint8_t duty_pct) {
    if (duty_pct > 100u) duty_pct = 100u;
    uint16_t duty_0_65535 = (uint16_t)((uint32_t)duty_pct * 65535u / 100u);
    pal_pwm_set(pz->pin, freq_hz, duty_0_65535);
    pz->running = true;
}

void passive_piezo_stop(passive_piezo_t *pz) {
    pal_pwm_stop(pz->pin);
    pz->running = false;
}

bool passive_piezo_is_running(const passive_piezo_t *pz) {
    return pz->running;
}
