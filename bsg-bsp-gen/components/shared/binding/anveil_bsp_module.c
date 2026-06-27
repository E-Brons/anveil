/* anveil_bsp_module.c — Aggregates all Anveil BSP component types into the
 * `_anveil_bsp` CircuitPython built-in module.
 *
 * Registered via MP_REGISTER_MODULE so it becomes available as:
 *   import _anveil_bsp
 *   led = _anveil_bsp.SimpleLED(pin=2, name="led0")
 *
 * All 5 binding .c files must be compiled into the firmware alongside this file.
 */
#include "py/obj.h"
#include "py/runtime.h"

/* Forward-declare the type objects defined in each binding file. */
extern const mp_obj_type_t anveil_button_type;
extern const mp_obj_type_t anveil_simple_led_type;
extern const mp_obj_type_t anveil_gp_output_type;
extern const mp_obj_type_t anveil_passive_piezo_type;
extern const mp_obj_type_t anveil_adc_in_type;

STATIC const mp_rom_map_elem_t anveil_bsp_module_globals_table[] = {
    { MP_ROM_QSTR(MP_QSTR___name__),    MP_ROM_QSTR(MP_QSTR__anveil_bsp) },
    { MP_ROM_QSTR(MP_QSTR_Button),      MP_ROM_PTR(&anveil_button_type)       },
    { MP_ROM_QSTR(MP_QSTR_SimpleLED),   MP_ROM_PTR(&anveil_simple_led_type)   },
    { MP_ROM_QSTR(MP_QSTR_GP_Output),   MP_ROM_PTR(&anveil_gp_output_type)    },
    { MP_ROM_QSTR(MP_QSTR_PassivePiezo),MP_ROM_PTR(&anveil_passive_piezo_type)},
    { MP_ROM_QSTR(MP_QSTR_ADC_In),      MP_ROM_PTR(&anveil_adc_in_type)       },
};
STATIC MP_DEFINE_CONST_DICT(anveil_bsp_module_globals, anveil_bsp_module_globals_table);

const mp_obj_module_t anveil_bsp_module = {
    .base    = { &mp_type_module },
    .globals = (mp_obj_dict_t *)&anveil_bsp_module_globals,
};

/* CP 8.x: registers the module as a built-in, no runtime import path needed. */
MP_REGISTER_MODULE(MP_QSTR__anveil_bsp, anveil_bsp_module);
