/* button_binding.c — CircuitPython native module binding for the button C driver.
 *
 * Exposes: _anveil_bsp.Button(pin, pull="up", active="low", debounce_ms=20, name="")
 * Python interface: .on_push(cb), .on_release(cb), .update(), .name
 *
 * Build: compiled into CircuitPython firmware (ports/nrf).
 * Include paths expected:  -I<component_root>/button/driver
 *                          -I<component_root>/shared
 */
#include "py/obj.h"
#include "py/objstr.h"
#include "py/runtime.h"
#include "button.h"
#include <string.h>

#define NAME_MAX 48

typedef struct {
    mp_obj_base_t base;
    button_t      btn;
    char          name[NAME_MAX];
    mp_obj_t      push_cbs[BUTTON_MAX_CBS];
    uint8_t       push_cb_count;
    mp_obj_t      release_cbs[BUTTON_MAX_CBS];
    uint8_t       release_cb_count;
} button_obj_t;

/* C callbacks — called from button_update(), which is called from the Python
 * main loop, so we are in interpreter context and mp_call_function_0 is safe. */
static void push_dispatch(void *ctx) {
    button_obj_t *self = (button_obj_t *)ctx;
    for (uint8_t i = 0; i < self->push_cb_count; i++)
        mp_call_function_0(self->push_cbs[i]);
}

static void release_dispatch(void *ctx) {
    button_obj_t *self = (button_obj_t *)ctx;
    for (uint8_t i = 0; i < self->release_cb_count; i++)
        mp_call_function_0(self->release_cbs[i]);
}

STATIC mp_obj_t button_make_new(const mp_obj_type_t *type,
                                size_t n_args, size_t n_kw,
                                const mp_obj_t *all_args) {
    enum { ARG_pin, ARG_pull, ARG_active, ARG_debounce_ms, ARG_name };
    static const mp_arg_t allowed[] = {
        { MP_QSTR_pin,         MP_ARG_REQUIRED | MP_ARG_INT },
        { MP_QSTR_pull,        MP_ARG_KW_ONLY  | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
        { MP_QSTR_active,      MP_ARG_KW_ONLY  | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
        { MP_QSTR_debounce_ms, MP_ARG_KW_ONLY  | MP_ARG_INT, {.u_int = 20} },
        { MP_QSTR_name,        MP_ARG_KW_ONLY  | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
    };
    mp_arg_val_t args[MP_ARRAY_SIZE(allowed)];
    mp_arg_parse_all_kw_array(n_args, n_kw, all_args,
                              MP_ARRAY_SIZE(allowed), allowed, args);

    button_obj_t *self = mp_obj_malloc(button_obj_t, type);
    self->push_cb_count    = 0;
    self->release_cb_count = 0;

    /* pull */
    pal_pull_t pull = PAL_PULL_UP;
    if (args[ARG_pull].u_obj != MP_OBJ_NULL) {
        const char *s = mp_obj_str_get_str(args[ARG_pull].u_obj);
        if (strcmp(s, "down") == 0) pull = PAL_PULL_DOWN;
        else if (strcmp(s, "none") == 0) pull = PAL_PULL_NONE;
    }

    /* active */
    bool active_high = false;  /* default active="low" */
    if (args[ARG_active].u_obj != MP_OBJ_NULL) {
        const char *s = mp_obj_str_get_str(args[ARG_active].u_obj);
        if (strcmp(s, "high") == 0) active_high = true;
    }

    button_init(&self->btn, (uint32_t)args[ARG_pin].u_int,
                pull, active_high, (uint32_t)args[ARG_debounce_ms].u_int);

    /* Register dispatch callbacks once — they forward to Python callables. */
    button_register_push(&self->btn, push_dispatch, self);
    button_register_release(&self->btn, release_dispatch, self);

    /* name */
    self->name[0] = '\0';
    if (args[ARG_name].u_obj != MP_OBJ_NULL) {
        const char *s = mp_obj_str_get_str(args[ARG_name].u_obj);
        strncpy(self->name, s, NAME_MAX - 1);
        self->name[NAME_MAX - 1] = '\0';
    }

    return MP_OBJ_FROM_PTR(self);
}

/* on_push(callback) — registers a Python callable fired on button press */
STATIC mp_obj_t button_on_push(mp_obj_t self_in, mp_obj_t cb_obj) {
    button_obj_t *self = MP_OBJ_TO_PTR(self_in);
    if (self->push_cb_count < BUTTON_MAX_CBS)
        self->push_cbs[self->push_cb_count++] = cb_obj;
    return mp_const_none;
}
STATIC MP_DEFINE_CONST_FUN_OBJ_2(button_on_push_obj, button_on_push);

/* on_release(callback) */
STATIC mp_obj_t button_on_release(mp_obj_t self_in, mp_obj_t cb_obj) {
    button_obj_t *self = MP_OBJ_TO_PTR(self_in);
    if (self->release_cb_count < BUTTON_MAX_CBS)
        self->release_cbs[self->release_cb_count++] = cb_obj;
    return mp_const_none;
}
STATIC MP_DEFINE_CONST_FUN_OBJ_2(button_on_release_obj, button_on_release);

/* update() — must be called in the main loop to service debounce + callbacks */
STATIC mp_obj_t button_update_fn(mp_obj_t self_in) {
    button_update(&((button_obj_t *)MP_OBJ_TO_PTR(self_in))->btn);
    return mp_const_none;
}
STATIC MP_DEFINE_CONST_FUN_OBJ_1(button_update_fn_obj, button_update_fn);

/* Attribute dispatch: .name (read-only), .on_push / .on_release / .update (methods) */
STATIC void button_attr(mp_obj_t self_in, qstr attr, mp_obj_t *dest) {
    if (dest[0] != MP_OBJ_NULL) return;  /* stores not supported */
    button_obj_t *self = MP_OBJ_TO_PTR(self_in);
    if (attr == MP_QSTR_name) {
        dest[0] = mp_obj_new_str(self->name, strlen(self->name));
    } else if (attr == MP_QSTR_on_push) {
        dest[0] = MP_OBJ_FROM_PTR(&button_on_push_obj);
        dest[1] = self_in;
    } else if (attr == MP_QSTR_on_release) {
        dest[0] = MP_OBJ_FROM_PTR(&button_on_release_obj);
        dest[1] = self_in;
    } else if (attr == MP_QSTR_update) {
        dest[0] = MP_OBJ_FROM_PTR(&button_update_fn_obj);
        dest[1] = self_in;
    }
}

MP_DEFINE_CONST_OBJ_TYPE(
    anveil_button_type,
    MP_QSTR_Button,
    MP_TYPE_FLAG_NONE,
    make_new, button_make_new,
    attr,     button_attr
);
