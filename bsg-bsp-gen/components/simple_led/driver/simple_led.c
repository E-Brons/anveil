/* simple_led.c — Single GPIO LED driver. */
#include "simple_led.h"

void simple_led_init(simple_led_t *led, uint32_t pin, bool active_high) {
    led->pin         = pin;
    led->active_high = active_high;
    led->state       = false;
    pal_gpio_output_init(pin, active_high ? false : true);
}

void simple_led_on(simple_led_t *led) {
    led->state = true;
    pal_gpio_write(led->pin, led->active_high ? true : false);
}

void simple_led_off(simple_led_t *led) {
    led->state = false;
    pal_gpio_write(led->pin, led->active_high ? false : true);
}

void simple_led_set(simple_led_t *led, bool on) {
    if (on) simple_led_on(led);
    else    simple_led_off(led);
}

bool simple_led_get(const simple_led_t *led) {
    return led->state;
}
