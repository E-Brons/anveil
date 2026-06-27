/* test_gp_output.c — Unit tests for the gp_output driver. */
#include <stdio.h>
#include <assert.h>
#include "gp_output.h"

extern bool pal_host_get_gpio(uint32_t pin);

#define PIN 8u

static void test_on_off(void) {
    gp_output_t gpo;
    gp_output_init(&gpo, PIN, /*active_high=*/true);

    assert(!gp_output_get(&gpo));
    gp_output_on(&gpo);
    assert(gp_output_get(&gpo));
    assert(pal_host_get_gpio(PIN));
    gp_output_off(&gpo);
    assert(!gp_output_get(&gpo));
    assert(!pal_host_get_gpio(PIN));

    printf("PASS test_on_off\n");
}

static void test_set(void) {
    gp_output_t gpo;
    gp_output_init(&gpo, PIN, true);
    gp_output_set(&gpo, true);
    assert(gp_output_get(&gpo));
    gp_output_set(&gpo, false);
    assert(!gp_output_get(&gpo));
    printf("PASS test_set\n");
}

static void test_active_low(void) {
    gp_output_t gpo;
    gp_output_init(&gpo, PIN, /*active_high=*/false);

    /* active-low: output starts OFF → pin starts HIGH */
    assert(pal_host_get_gpio(PIN));

    gp_output_on(&gpo);
    assert(gp_output_get(&gpo));
    assert(!pal_host_get_gpio(PIN));  /* active-low ON = pin LOW */

    gp_output_off(&gpo);
    assert(!gp_output_get(&gpo));
    assert(pal_host_get_gpio(PIN));   /* active-low OFF = pin HIGH */

    printf("PASS test_active_low\n");
}

int main(void) {
    test_on_off();
    test_set();
    test_active_low();
    printf("All gp_output tests passed.\n");
    return 0;
}
