/* test_simple_led.c — Unit tests for the simple_led driver. */
#include <stdio.h>
#include <assert.h>
#include "simple_led.h"

extern bool pal_host_get_gpio(uint32_t pin);

#define PIN 7u

static void test_on_off(void) {
    simple_led_t led;
    simple_led_init(&led, PIN, /*active_high=*/true);

    assert(!simple_led_get(&led));
    assert(!pal_host_get_gpio(PIN));

    simple_led_on(&led);
    assert(simple_led_get(&led));
    assert(pal_host_get_gpio(PIN));

    simple_led_off(&led);
    assert(!simple_led_get(&led));
    assert(!pal_host_get_gpio(PIN));

    printf("PASS test_on_off\n");
}

static void test_active_low(void) {
    simple_led_t led;
    simple_led_init(&led, PIN, /*active_high=*/false);

    /* active-low: LED starts OFF → pin starts HIGH */
    assert(pal_host_get_gpio(PIN));

    simple_led_on(&led);
    assert(simple_led_get(&led));
    assert(!pal_host_get_gpio(PIN));  /* active-low ON = pin LOW */

    simple_led_off(&led);
    assert(!simple_led_get(&led));
    assert(pal_host_get_gpio(PIN));   /* active-low OFF = pin HIGH */

    printf("PASS test_active_low\n");
}

static void test_set(void) {
    simple_led_t led;
    simple_led_init(&led, PIN, true);
    simple_led_set(&led, true);
    assert(simple_led_get(&led));
    simple_led_set(&led, false);
    assert(!simple_led_get(&led));
    printf("PASS test_set\n");
}

int main(void) {
    test_on_off();
    test_active_low();
    test_set();
    printf("All simple_led tests passed.\n");
    return 0;
}
