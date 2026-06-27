#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pal.h"

#define BUTTON_MAX_CBS  4

typedef void (*button_cb_t)(void *ctx);

typedef struct {
    uint32_t     pin;
    bool         active_high;
    uint32_t     debounce_ms;
    bool         last_raw;
    bool         last_stable;
    uint32_t     last_change_ms;
    button_cb_t  push_cbs[BUTTON_MAX_CBS];
    void        *push_ctx[BUTTON_MAX_CBS];
    uint8_t      push_cb_count;
    button_cb_t  release_cbs[BUTTON_MAX_CBS];
    void        *release_ctx[BUTTON_MAX_CBS];
    uint8_t      release_cb_count;
} button_t;

void button_init(button_t *btn, uint32_t pin, pal_pull_t pull,
                 bool active_high, uint32_t debounce_ms);
void button_register_push(button_t *btn, button_cb_t cb, void *ctx);
void button_register_release(button_t *btn, button_cb_t cb, void *ctx);
void button_update(button_t *btn);
bool button_is_pressed(const button_t *btn);
