/* adc_in_binding.c — CircuitPython native module binding for adc_in driver.
 *
 * Exposes: _anveil_bsp.ADC_In(pin, v_ref=3.3, divider=1.0, v_min=0.0, v_max=3.3,
 *                              enable=None, name="")
 * Python interface: .Measure() -> float (voltage), .percent -> float 0.0-1.0, .name
 *
 * enable: optional GP_Output object. If provided, Measure() calls enable.On() before
 * and enable.Off() after the sample. This supports the battery load-switch pattern.
 */
#include "py/obj.h"
#include "py/objstr.h"
#include "py/runtime.h"
#include "adc_in.h"
#include <string.h>

#define NAME_MAX 48

typedef struct {
    mp_obj_base_t base;
    adc_in_t      adc;
    char          name[NAME_MAX];
    mp_obj_t      enable_obj;  /* MP_OBJ_NULL when no enable */
} adc_in_obj_t;

STATIC mp_obj_t adc_in_make_new(const mp_obj_type_t *type,
                                size_t n_args, size_t n_kw,
                                const mp_obj_t *all_args) {
    enum { ARG_pin, ARG_v_ref, ARG_divider, ARG_v_min, ARG_v_max, ARG_enable, ARG_name };
    static const mp_arg_t allowed[] = {
        { MP_QSTR_pin,     MP_ARG_REQUIRED | MP_ARG_INT },
        { MP_QSTR_v_ref,   MP_ARG_KW_ONLY  | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
        { MP_QSTR_divider, MP_ARG_KW_ONLY  | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
        { MP_QSTR_v_min,   MP_ARG_KW_ONLY  | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
        { MP_QSTR_v_max,   MP_ARG_KW_ONLY  | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
        { MP_QSTR_enable,  MP_ARG_KW_ONLY  | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
        { MP_QSTR_name,    MP_ARG_KW_ONLY  | MP_ARG_OBJ, {.u_obj = MP_OBJ_NULL} },
    };
    mp_arg_val_t args[MP_ARRAY_SIZE(allowed)];
    mp_arg_parse_all_kw_array(n_args, n_kw, all_args,
                              MP_ARRAY_SIZE(allowed), allowed, args);

    adc_in_obj_t *self = mp_obj_malloc(adc_in_obj_t, type);

    float v_ref   = (args[ARG_v_ref].u_obj   != MP_OBJ_NULL)
                    ? (float)mp_obj_get_float(args[ARG_v_ref].u_obj)   : 3.3f;
    float divider = (args[ARG_divider].u_obj  != MP_OBJ_NULL)
                    ? (float)mp_obj_get_float(args[ARG_divider].u_obj)  : 1.0f;
    float v_min   = (args[ARG_v_min].u_obj   != MP_OBJ_NULL)
                    ? (float)mp_obj_get_float(args[ARG_v_min].u_obj)   : 0.0f;
    float v_max   = (args[ARG_v_max].u_obj   != MP_OBJ_NULL)
                    ? (float)mp_obj_get_float(args[ARG_v_max].u_obj)   : 3.3f;

    adc_in_init(&self->adc, (uint32_t)args[ARG_pin].u_int,
                v_ref, divider, v_min, v_max);

    self->enable_obj = (args[ARG_enable].u_obj != MP_OBJ_NULL &&
                        args[ARG_enable].u_obj != mp_const_none)
                       ? args[ARG_enable].u_obj : MP_OBJ_NULL;

    self->name[0] = '\0';
    if (args[ARG_name].u_obj != MP_OBJ_NULL) {
        const char *s = mp_obj_str_get_str(args[ARG_name].u_obj);
        strncpy(self->name, s, NAME_MAX - 1);
        self->name[NAME_MAX - 1] = '\0';
    }

    return MP_OBJ_FROM_PTR(self);
}

/* Shared helper: enable load switch, sample ADC, disable load switch. */
static void adc_in_enable_on(adc_in_obj_t *self) {
    if (self->enable_obj != MP_OBJ_NULL) {
        mp_obj_t dest[2];
        mp_load_method(self->enable_obj, MP_QSTR_On, dest);
        mp_call_method_n_kw(0, 0, dest);
    }
}

static void adc_in_enable_off(adc_in_obj_t *self) {
    if (self->enable_obj != MP_OBJ_NULL) {
        mp_obj_t dest[2];
        mp_load_method(self->enable_obj, MP_QSTR_Off, dest);
        mp_call_method_n_kw(0, 0, dest);
    }
}

/* Measure() — returns voltage as float, through enable switch if configured */
STATIC mp_obj_t adc_in_Measure(mp_obj_t self_in) {
    adc_in_obj_t *self = MP_OBJ_TO_PTR(self_in);
    adc_in_enable_on(self);
    float v = adc_in_measure(&self->adc);
    adc_in_enable_off(self);
    return mp_obj_new_float((mp_float_t)v);
}
STATIC MP_DEFINE_CONST_FUN_OBJ_1(adc_in_Measure_obj, adc_in_Measure);

STATIC void adc_in_attr(mp_obj_t self_in, qstr attr, mp_obj_t *dest) {
    if (dest[0] != MP_OBJ_NULL) return;
    adc_in_obj_t *self = MP_OBJ_TO_PTR(self_in);
    if (attr == MP_QSTR_name) {
        dest[0] = mp_obj_new_str(self->name, strlen(self->name));
    } else if (attr == MP_QSTR_Measure) {
        dest[0] = MP_OBJ_FROM_PTR(&adc_in_Measure_obj);
        dest[1] = self_in;
    } else if (attr == MP_QSTR_percent) {
        /* percent also goes through the enable switch */
        adc_in_enable_on(self);
        float p = adc_in_percent(&self->adc);
        adc_in_enable_off(self);
        dest[0] = mp_obj_new_float((mp_float_t)p);
    }
}

MP_DEFINE_CONST_OBJ_TYPE(
    anveil_adc_in_type,
    MP_QSTR_ADC_In,
    MP_TYPE_FLAG_NONE,
    make_new, adc_in_make_new,
    attr,     adc_in_attr
);
