/* adc_in.c — Analog input driver with voltage conversion and percent scaling. */
#include "adc_in.h"

void adc_in_init(adc_in_t *adc, uint32_t pin,
                 float v_ref, float divider,
                 float v_min, float v_max) {
    adc->pin     = pin;
    adc->v_ref   = v_ref;
    adc->divider = divider;
    adc->v_min   = v_min;
    adc->v_max   = v_max;
    pal_adc_init(pin);
}

float adc_in_measure(adc_in_t *adc) {
    uint16_t raw   = pal_adc_read(adc->pin);  /* 0–65535 */
    float    ratio = (float)raw / 65535.0f;
    /* Convert ADC fraction → actual voltage at the node before the divider. */
    return ratio * adc->v_ref * adc->divider;
}

float adc_in_percent(adc_in_t *adc) {
    float v     = adc_in_measure(adc);
    float range = adc->v_max - adc->v_min;
    if (range <= 0.0f) return 0.0f;
    float p = (v - adc->v_min) / range;
    if (p < 0.0f) p = 0.0f;
    if (p > 1.0f) p = 1.0f;
    return p;
}
