#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pal.h"

typedef struct {
    uint32_t pin;
    bool     active_high;
    bool     running;
} passive_piezo_t;

void passive_piezo_init(passive_piezo_t *pz, uint32_t pin, bool active_high);
void passive_piezo_start(passive_piezo_t *pz, uint32_t freq_hz, uint8_t duty_pct);
void passive_piezo_stop(passive_piezo_t *pz);
bool passive_piezo_is_running(const passive_piezo_t *pz);
