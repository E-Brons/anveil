/* test_passive_piezo.c — Unit tests for the passive_piezo driver. */
#include <stdio.h>
#include <assert.h>
#include "passive_piezo.h"

extern uint32_t pal_host_get_pwm_freq(uint32_t pin);
extern uint16_t pal_host_get_pwm_duty(uint32_t pin);
extern bool     pal_host_get_pwm_on(uint32_t pin);

#define PIN 9u

static void test_start_stop(void) {
    passive_piezo_t pz;
    passive_piezo_init(&pz, PIN, true);

    assert(!passive_piezo_is_running(&pz));
    assert(!pal_host_get_pwm_on(PIN));

    passive_piezo_start(&pz, 440u, 50u);
    assert(passive_piezo_is_running(&pz));
    assert(pal_host_get_pwm_on(PIN));
    assert(pal_host_get_pwm_freq(PIN) == 440u);

    passive_piezo_stop(&pz);
    assert(!passive_piezo_is_running(&pz));
    assert(!pal_host_get_pwm_on(PIN));

    printf("PASS test_start_stop\n");
}

static void test_duty_cycle(void) {
    passive_piezo_t pz;
    passive_piezo_init(&pz, PIN, true);

    passive_piezo_start(&pz, 1000u, 50u);
    /* 50% of 65535 = 32767 */
    uint16_t expected = (uint16_t)((uint32_t)50u * 65535u / 100u);
    assert(pal_host_get_pwm_duty(PIN) == expected);

    passive_piezo_stop(&pz);
    printf("PASS test_duty_cycle\n");
}

int main(void) {
    test_start_stop();
    test_duty_cycle();
    printf("All passive_piezo tests passed.\n");
    return 0;
}
