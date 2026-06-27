/* gp_output.c — General-purpose digital output driver. */
#include "gp_output.h"

void gp_output_init(gp_output_t *gpo, uint32_t pin, bool active_high) {
    gpo->pin         = pin;
    gpo->active_high = active_high;
    gpo->state       = false;
    pal_gpio_output_init(pin, active_high ? false : true);
}

void gp_output_on(gp_output_t *gpo) {
    gpo->state = true;
    pal_gpio_write(gpo->pin, gpo->active_high ? true : false);
}

void gp_output_off(gp_output_t *gpo) {
    gpo->state = false;
    pal_gpio_write(gpo->pin, gpo->active_high ? false : true);
}

void gp_output_set(gp_output_t *gpo, bool on) {
    if (on) gp_output_on(gpo);
    else    gp_output_off(gpo);
}

bool gp_output_get(const gp_output_t *gpo) {
    return gpo->state;
}
