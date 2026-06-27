/* simple_led_binding.c — CircuitPython native module binding for simple_led driver.
 *
 * Exposes: _anveil_bsp.SimpleLED(pin, active="high", name="")
 * Python interface: .On(), .Off(), .value (get/set bool), .name
 */
#include "py/obj.h"
#include "py/objstr.h"
#include "py/runtime.h"
#include "simple_led.h"
#include <string.h>

#define NAME_MAX 48

typedef struct {
    mp_obj_base_t  base;
    simple_led_t   led;
    char           name[NAME_MAX];
} simple_led_obj_t;

STATIC mp_obj_t simple_led_make_new(const mp_obj_type_t *type,
                                    size_t n_args, size_t n_kw,
                                    const mp_obj_t *all_args) {
    enum { ARG_pin, ARG_active, ARG_name };
    static const mp_arg_t allowed[] = {
        { MP_QSTR_pin,    MP_ARG_REQUIRED | MP_ARG_INT },
        { MP_QSTR_active, MP_ARG_KW_ONLY  | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
        { MP_QSTR_name,   MP_ARG_KW_ONLY  | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
    };
    mp_arg_val_t args[MP_ARRAY_SIZE(allowed)];
    mp_arg_parse_all_kw_array(n_args, n_kw, all_args,
                              MP_ARRAY_SIZE(allowed), allowed, args);

    simple_led_obj_t *self = mp_obj_malloc(simple_led_obj_t, type);

    bool active_high = true;
    if (args[ARG_active].u_obj != MP_OBJ_NULL) {
        const char *s = mp_obj_str_get_str(args[ARG_active].u_obj);
        if (strcmp(s, "low") == 0) active_high = false;
    }

    simple_led_init(&self->led, (uint32_t)args[ARG_pin].u_int, active_high);

    self->name[0] = '\0';
    if (args[ARG_name].u_obj != MP_OBJ_NULL) {
        const char *s = mp_obj_str_get_str(args[ARG_name].u_obj);
        strncpy(self->name, s, NAME_MAX - 1);
        self->name[NAME_MAX - 1] = '\0';
    }

    return MP_OBJ_FROM_PTR(self);
}

STATIC mp_obj_t simple_led_On(mp_obj_t self_in) {
    simple_led_on(&((simple_led_obj_t *)MP_OBJ_TO_PTR(self_in))->led);
    return mp_const_none;
}
STATIC MP_DEFINE_CONST_FUN_OBJ_1(simple_led_On_obj, simple_led_On);

STATIC mp_obj_t simple_led_Off(mp_obj_t self_in) {
    simple_led_off(&((simple_led_obj_t *)MP_OBJ_TO_PTR(self_in))->led);
    return mp_const_none;
}
STATIC MP_DEFINE_CONST_FUN_OBJ_1(simple_led_Off_obj, simple_led_Off);

STATIC void simple_led_attr(mp_obj_t self_in, qstr attr, mp_obj_t *dest) {
    simple_led_obj_t *self = MP_OBJ_TO_PTR(self_in);
    if (dest[0] == MP_OBJ_NULL) {
        /* Load */
        if (attr == MP_QSTR_name) {
            dest[0] = mp_obj_new_str(self->name, strlen(self->name));
        } else if (attr == MP_QSTR_value) {
            dest[0] = mp_obj_new_bool(simple_led_get(&self->led));
        } else if (attr == MP_QSTR_On) {
            dest[0] = MP_OBJ_FROM_PTR(&simple_led_On_obj);
            dest[1] = self_in;
        } else if (attr == MP_QSTR_Off) {
            dest[0] = MP_OBJ_FROM_PTR(&simple_led_Off_obj);
            dest[1] = self_in;
        }
    } else {
        /* Store: .value = <bool> */
        if (attr == MP_QSTR_value) {
            simple_led_set(&self->led, mp_obj_is_true(dest[1]));
            dest[0] = MP_OBJ_NULL;  /* signal that store was handled */
        }
    }
}

MP_DEFINE_CONST_OBJ_TYPE(
    anveil_simple_led_type,
    MP_QSTR_SimpleLED,
    MP_TYPE_FLAG_NONE,
    make_new, simple_led_make_new,
    attr,     simple_led_attr
);
