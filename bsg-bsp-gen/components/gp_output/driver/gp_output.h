#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "pal.h"

typedef struct {
    uint32_t pin;
    bool     active_high;
    bool     state;
} gp_output_t;

void gp_output_init(gp_output_t *gpo, uint32_t pin, bool active_high);
void gp_output_on(gp_output_t *gpo);
void gp_output_off(gp_output_t *gpo);
void gp_output_set(gp_output_t *gpo, bool on);
bool gp_output_get(const gp_output_t *gpo);
