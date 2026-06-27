/* button.c — Debounced digital button driver (PAL-only, no platform headers). */
#include "button.h"

void button_init(button_t *btn, uint32_t pin, pal_pull_t pull,
                 bool active_high, uint32_t debounce_ms) {
    btn->pin             = pin;
    btn->active_high     = active_high;
    btn->debounce_ms     = debounce_ms;
    btn->push_cb_count   = 0;
    btn->release_cb_count = 0;
    pal_gpio_input_init(pin, pull);
    btn->last_raw        = pal_gpio_read(pin);
    btn->last_stable     = btn->last_raw;
    btn->last_change_ms  = pal_ticks_ms();
}

void button_register_push(button_t *btn, button_cb_t cb, void *ctx) {
    if (btn->push_cb_count < BUTTON_MAX_CBS) {
        btn->push_cbs[btn->push_cb_count]  = cb;
        btn->push_ctx[btn->push_cb_count]  = ctx;
        btn->push_cb_count++;
    }
}

void button_register_release(button_t *btn, button_cb_t cb, void *ctx) {
    if (btn->release_cb_count < BUTTON_MAX_CBS) {
        btn->release_cbs[btn->release_cb_count] = cb;
        btn->release_ctx[btn->release_cb_count] = ctx;
        btn->release_cb_count++;
    }
}

void button_update(button_t *btn) {
    bool raw = pal_gpio_read(btn->pin);

    if (raw != btn->last_raw) {
        btn->last_raw       = raw;
        btn->last_change_ms = pal_ticks_ms();
        return;  /* restart debounce window */
    }

    if (raw == btn->last_stable) return;  /* no settled change */

    uint32_t elapsed = pal_ticks_ms() - btn->last_change_ms;
    if (elapsed < btn->debounce_ms) return;

    /* Signal has been stable for debounce_ms — commit the transition. */
    btn->last_stable = raw;

    bool pressed = btn->active_high ? raw : !raw;
    if (pressed) {
        for (uint8_t i = 0; i < btn->push_cb_count; i++)
            btn->push_cbs[i](btn->push_ctx[i]);
    } else {
        for (uint8_t i = 0; i < btn->release_cb_count; i++)
            btn->release_cbs[i](btn->release_ctx[i]);
    }
}

bool button_is_pressed(const button_t *btn) {
    return btn->active_high ? btn->last_stable : !btn->last_stable;
}
