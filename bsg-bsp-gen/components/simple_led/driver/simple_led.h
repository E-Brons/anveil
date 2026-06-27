#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pal.h"

typedef struct {
    uint32_t pin;
    bool     active_high;
    bool     state;
} simple_led_t;

void simple_led_init(simple_led_t *led, uint32_t pin, bool active_high);
void simple_led_on(simple_led_t *led);
void simple_led_off(simple_led_t *led);
void simple_led_set(simple_led_t *led, bool on);
bool simple_led_get(const simple_led_t *led);
