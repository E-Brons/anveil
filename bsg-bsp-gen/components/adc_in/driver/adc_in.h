#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pal.h"

typedef struct {
    uint32_t pin;
    float    v_ref;
    float    divider;
    float    v_min;
    float    v_max;
} adc_in_t;

void  adc_in_init(adc_in_t *adc, uint32_t pin,
                  float v_ref, float divider,
                  float v_min, float v_max);
float adc_in_measure(adc_in_t *adc);    /* returns voltage (V) */
float adc_in_percent(adc_in_t *adc);    /* returns 0.0–1.0 */
