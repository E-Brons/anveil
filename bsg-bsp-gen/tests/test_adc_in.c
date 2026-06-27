/* test_adc_in.c — Unit tests for the adc_in driver. */
#include <stdio.h>
#include <assert.h>
#include <math.h>
#include "adc_in.h"

extern void pal_host_set_adc(uint32_t pin, uint16_t val);

#define PIN    31u
#define VREF   3.3f
#define DIV    2.0f
#define VMIN   3.0f
#define VMAX   4.2f

#define FLOAT_EQ(a, b, tol) (fabsf((a) - (b)) < (tol))

static void test_measure_full_scale(void) {
    adc_in_t adc;
    adc_in_init(&adc, PIN, VREF, DIV, VMIN, VMAX);

    /* Max ADC reading: raw=65535 → ratio=1.0 → v = 1.0 * 3.3 * 2.0 = 6.6 V */
    pal_host_set_adc(PIN, 65535u);
    float v = adc_in_measure(&adc);
    assert(FLOAT_EQ(v, 6.6f, 0.01f));

    printf("PASS test_measure_full_scale\n");
}

static void test_measure_half_scale(void) {
    adc_in_t adc;
    adc_in_init(&adc, PIN, VREF, DIV, VMIN, VMAX);

    /* Half scale: raw≈32767 → ratio≈0.5 → v ≈ 0.5 * 3.3 * 2.0 = 3.3 V */
    pal_host_set_adc(PIN, 32767u);
    float v = adc_in_measure(&adc);
    assert(FLOAT_EQ(v, 3.3f, 0.05f));

    printf("PASS test_measure_half_scale\n");
}

static void test_percent_clamping(void) {
    adc_in_t adc;
    adc_in_init(&adc, PIN, VREF, DIV, VMIN, VMAX);

    /* Zero reading → v=0.0 → below v_min=3.0 → percent=0.0 */
    pal_host_set_adc(PIN, 0u);
    assert(FLOAT_EQ(adc_in_percent(&adc), 0.0f, 1e-4f));

    /* Max reading → v=6.6 → above v_max=4.2 → percent=1.0 */
    pal_host_set_adc(PIN, 65535u);
    assert(FLOAT_EQ(adc_in_percent(&adc), 1.0f, 1e-4f));

    printf("PASS test_percent_clamping\n");
}

static void test_percent_midpoint(void) {
    adc_in_t adc;
    adc_in_init(&adc, PIN, VREF, DIV, VMIN, VMAX);

    /* v_mid = (v_min + v_max) / 2 = (3.0 + 4.2) / 2 = 3.6 V
     * raw for 3.6V: ratio = 3.6 / (3.3 * 2.0) = 3.6 / 6.6 ≈ 0.5454
     * raw = 0.5454 * 65535 ≈ 35743 */
    pal_host_set_adc(PIN, 35743u);
    float p = adc_in_percent(&adc);
    assert(FLOAT_EQ(p, 0.5f, 0.02f));

    printf("PASS test_percent_midpoint\n");
}

int main(void) {
    test_measure_full_scale();
    test_measure_half_scale();
    test_percent_clamping();
    test_percent_midpoint();
    printf("All adc_in tests passed.\n");
    return 0;
}
