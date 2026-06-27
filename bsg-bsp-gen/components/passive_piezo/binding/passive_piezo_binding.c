/* passive_piezo_binding.c — CircuitPython native module binding for passive_piezo driver.
 *
 * Exposes: _anveil_bsp.PassivePiezo(pin, active="high", name="")
 * Python interface: .Start(freq_hz, duty_on=50), .Stop(), .name
 */
#include "py/obj.h"
#include "py/objstr.h"
#include "py/runtime.h"
#include "passive_piezo.h"
#include <string.h>

#define NAME_MAX 48

typedef struct {
    mp_obj_base_t   base;
    passive_piezo_t pz;
    char            name[NAME_MAX];
} passive_piezo_obj_t;

STATIC mp_obj_t passive_piezo_make_new(const mp_obj_type_t *type,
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

    passive_piezo_obj_t *self = mp_obj_malloc(passive_piezo_obj_t, type);

    bool active_high = true;
    if (args[ARG_active].u_obj != MP_OBJ_NULL) {
        const char *s = mp_obj_str_get_str(args[ARG_active].u_obj);
        if (strcmp(s, "low") == 0) active_high = false;
    }

    passive_piezo_init(&self->pz, (uint32_t)args[ARG_pin].u_int, active_high);

    self->name[0] = '\0';
    if (args[ARG_name].u_obj != MP_OBJ_NULL) {
        const char *s = mp_obj_str_get_str(args[ARG_name].u_obj);
        strncpy(self->name, s, NAME_MAX - 1);
        self->name[NAME_MAX - 1] = '\0';
    }

    return MP_OBJ_FROM_PTR(self);
}

/* Start(freq_hz, duty_on=50) */
STATIC mp_obj_t passive_piezo_Start(size_t n_args, const mp_obj_t *pos_args,
                                    mp_map_t *kw_args) {
    enum { ARG_freq_hz, ARG_duty_on };
    static const mp_arg_t allowed[] = {
        { MP_QSTR_freq_hz, MP_ARG_REQUIRED | MP_ARG_INT },
        { MP_QSTR_duty_on, MP_ARG_KW_ONLY  | MP_ARG_INT, {.u_int = 50} },
    };
    mp_arg_val_t args[MP_ARRAY_SIZE(allowed)];
    mp_arg_parse_all(n_args - 1, pos_args + 1, kw_args,
                     MP_ARRAY_SIZE(allowed), allowed, args);

    passive_piezo_obj_t *self = MP_OBJ_TO_PTR(pos_args[0]);
    passive_piezo_start(&self->pz,
                        (uint32_t)args[ARG_freq_hz].u_int,
                        (uint8_t)args[ARG_duty_on].u_int);
    return mp_const_none;
}
STATIC MP_DEFINE_CONST_FUN_OBJ_KW(passive_piezo_Start_obj, 2, passive_piezo_Start);

STATIC mp_obj_t passive_piezo_Stop(mp_obj_t self_in) {
    passive_piezo_stop(&((passive_piezo_obj_t *)MP_OBJ_TO_PTR(self_in))->pz);
    return mp_const_none;
}
STATIC MP_DEFINE_CONST_FUN_OBJ_1(passive_piezo_Stop_obj, passive_piezo_Stop);

STATIC void passive_piezo_attr(mp_obj_t self_in, qstr attr, mp_obj_t *dest) {
    if (dest[0] != MP_OBJ_NULL) return;
    passive_piezo_obj_t *self = MP_OBJ_TO_PTR(self_in);
    if (attr == MP_QSTR_name) {
        dest[0] = mp_obj_new_str(self->name, strlen(self->name));
    } else if (attr == MP_QSTR_Start) {
        dest[0] = MP_OBJ_FROM_PTR(&passive_piezo_Start_obj);
        dest[1] = self_in;
    } else if (attr == MP_QSTR_Stop) {
        dest[0] = MP_OBJ_FROM_PTR(&passive_piezo_Stop_obj);
        dest[1] = self_in;
    }
}

MP_DEFINE_CONST_OBJ_TYPE(
    anveil_passive_piezo_type,
    MP_QSTR_PassivePiezo,
    MP_TYPE_FLAG_NONE,
    make_new, passive_piezo_make_new,
    attr,     passive_piezo_attr
);
