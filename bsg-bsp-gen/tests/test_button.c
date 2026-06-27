/* test_button.c — Unit tests for the button C driver using the host PAL.
 *
 * Tests debounce state machine: raw signal must be stable for debounce_ms
 * before a push/release callback fires.
 *
 * Build: cc -std=c99 -I../components/shared -I../components/button/driver
 *            test_button.c ../components/button/driver/button.c
 *            ../components/shared/pal/host/pal.c -o test_button && ./test_button
 */
#include <stdio.h>
#include <assert.h>
#include "button.h"

/* pal/host/pal.c test helpers — declared here, implemented there */
extern void pal_host_set_gpio(uint32_t pin, bool value);
extern void pal_host_set_ticks(uint32_t t);

#define PIN 5u

static int push_count    = 0;
static int release_count = 0;

static void on_push(void *ctx)    { (void)ctx; push_count++;    }
static void on_release(void *ctx) { (void)ctx; release_count++; }

static void reset_counts(void) { push_count = 0; release_count = 0; }

/* ── helpers ──────────────────────────────────────────────────────────── */

static button_t make_btn(uint32_t debounce_ms) {
    button_t btn;
    pal_host_set_gpio(PIN, false);  /* pin idle = false (active-low: not pressed) */
    pal_host_set_ticks(0);
    button_init(&btn, PIN, PAL_PULL_UP, /*active_high=*/false, debounce_ms);
    button_register_push(&btn, on_push, NULL);
    button_register_release(&btn, on_release, NULL);
    reset_counts();
    return btn;
}

/* ── test: no callbacks before debounce window expires ────────────────── */
static void test_no_cb_before_debounce(void) {
    button_t btn = make_btn(20);

    pal_host_set_gpio(PIN, true);   /* pin goes high = active-low pressed */
    pal_host_set_ticks(5);
    button_update(&btn);            /* raw changed → restart debounce, no commit */
    pal_host_set_ticks(10);
    button_update(&btn);            /* only 5 ms since change — still bouncing */

    assert(push_count == 0);
    printf("PASS test_no_cb_before_debounce\n");
}

/* ── test: push callback fires after debounce ─────────────────────────── */
static void test_push_after_debounce(void) {
    button_t btn = make_btn(20);

    pal_host_set_gpio(PIN, true);
    pal_host_set_ticks(0);
    button_update(&btn);            /* raw changes, debounce starts */

    pal_host_set_ticks(25);         /* 25 ms > 20 ms threshold */
    button_update(&btn);            /* should commit and fire push */

    assert(push_count == 1);
    assert(release_count == 0);
    printf("PASS test_push_after_debounce\n");
}

/* ── test: release callback fires after push + release debounce ─────── */
static void test_release_after_push(void) {
    button_t btn = make_btn(20);

    /* press */
    pal_host_set_gpio(PIN, true);
    pal_host_set_ticks(0);
    button_update(&btn);
    pal_host_set_ticks(25);
    button_update(&btn);
    assert(push_count == 1);

    /* release */
    pal_host_set_gpio(PIN, false);
    pal_host_set_ticks(25);
    button_update(&btn);            /* raw changes, debounce restarts */
    pal_host_set_ticks(50);
    button_update(&btn);            /* 25 ms after change → commit release */

    assert(push_count == 1);
    assert(release_count == 1);
    printf("PASS test_release_after_push\n");
}

/* ── test: glitch (signal returns before debounce) causes no callback ── */
static void test_glitch_rejected(void) {
    button_t btn = make_btn(20);

    pal_host_set_gpio(PIN, true);   /* glitch start */
    pal_host_set_ticks(0);
    button_update(&btn);

    pal_host_set_gpio(PIN, false);  /* glitch end — raw changes again before timeout */
    pal_host_set_ticks(10);
    button_update(&btn);            /* restarts debounce; last_raw now matches last_stable */

    pal_host_set_ticks(35);
    button_update(&btn);            /* 25 ms since last raw change, but stable=false=raw → no commit */

    assert(push_count == 0);
    assert(release_count == 0);
    printf("PASS test_glitch_rejected\n");
}

/* ── test: button_is_pressed reflects stable state ────────────────────── */
static void test_is_pressed(void) {
    button_t btn = make_btn(20);

    assert(!button_is_pressed(&btn));

    pal_host_set_gpio(PIN, true);
    pal_host_set_ticks(0);
    button_update(&btn);
    pal_host_set_ticks(25);
    button_update(&btn);

    assert(button_is_pressed(&btn));
    printf("PASS test_is_pressed\n");
}

int main(void) {
    test_no_cb_before_debounce();
    test_push_after_debounce();
    test_release_after_push();
    test_glitch_rejected();
    test_is_pressed();
    printf("All button tests passed.\n");
    return 0;
}
