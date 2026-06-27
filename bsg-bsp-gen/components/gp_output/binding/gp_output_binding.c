/* gp_output_binding.c — CircuitPython native module binding for gp_output driver.
 *
 * Exposes: _anveil_bsp.GP_Output(pin, active="high", name="")
 * Python interface: .On(), .Off(), .set(value), .name
 */
#include "py/obj.h"
#include "py/objstr.h"
#include "py/runtime.h"
#include "gp_output.h"
#include <string.h>

#define NAME_MAX 48

typedef struct {
    mp_obj_base_t  base;
    gp_output_t    gpo;
    char           name[NAME_MAX];
} gp_output_obj_t;

STATIC mp_obj_t gp_output_make_new(const mp_obj_type_t *type,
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

    gp_output_obj_t *self = mp_obj_malloc(gp_output_obj_t, type);

    bool active_high = true;
    if (args[ARG_active].u_obj != MP_OBJ_NULL) {
        const char *s = mp_obj_str_get_str(args[ARG_active].u_obj);
        if (strcmp(s, "low") == 0) active_high = false;
    }

    gp_output_init(&self->gpo, (uint32_t)args[ARG_pin].u_int, active_high);

    self->name[0] = '\0';
    if (args[ARG_name].u_obj != MP_OBJ_NULL) {
        const char *s = mp_obj_str_get_str(args[ARG_name].u_obj);
        strncpy(self->name, s, NAME_MAX - 1);
        self->name[NAME_MAX - 1] = '\0';
    }

    return MP_OBJ_FROM_PTR(self);
}

STATIC mp_obj_t gp_output_On(mp_obj_t self_in) {
    gp_output_on(&((gp_output_obj_t *)MP_OBJ_TO_PTR(self_in))->gpo);
    return mp_const_none;
}
STATIC MP_DEFINE_CONST_FUN_OBJ_1(gp_output_On_obj, gp_output_On);

STATIC mp_obj_t gp_output_Off(mp_obj_t self_in) {
    gp_output_off(&((gp_output_obj_t *)MP_OBJ_TO_PTR(self_in))->gpo);
    return mp_const_none;
}
STATIC MP_DEFINE_CONST_FUN_OBJ_1(gp_output_Off_obj, gp_output_Off);

STATIC mp_obj_t gp_output_set_fn(mp_obj_t self_in, mp_obj_t val_obj) {
    gp_output_set(&((gp_output_obj_t *)MP_OBJ_TO_PTR(self_in))->gpo,
                  mp_obj_is_true(val_obj));
    return mp_const_none;
}
STATIC MP_DEFINE_CONST_FUN_OBJ_2(gp_output_set_obj, gp_output_set_fn);

STATIC void gp_output_attr(mp_obj_t self_in, qstr attr, mp_obj_t *dest) {
    if (dest[0] != MP_OBJ_NULL) return;
    gp_output_obj_t *self = MP_OBJ_TO_PTR(self_in);
    if (attr == MP_QSTR_name) {
        dest[0] = mp_obj_new_str(self->name, strlen(self->name));
    } else if (attr == MP_QSTR_On) {
        dest[0] = MP_OBJ_FROM_PTR(&gp_output_On_obj);
        dest[1] = self_in;
    } else if (attr == MP_QSTR_Off) {
        dest[0] = MP_OBJ_FROM_PTR(&gp_output_Off_obj);
        dest[1] = self_in;
    } else if (attr == MP_QSTR_set) {
        dest[0] = MP_OBJ_FROM_PTR(&gp_output_set_obj);
        dest[1] = self_in;
    }
}

MP_DEFINE_CONST_OBJ_TYPE(
    anveil_gp_output_type,
    MP_QSTR_GP_Output,
    MP_TYPE_FLAG_NONE,
    make_new, gp_output_make_new,
    attr,     gp_output_attr
);
