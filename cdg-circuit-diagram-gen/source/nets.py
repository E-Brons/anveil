"""CDG nets — net resolution and cn-id map construction.

resolve_nets reads the product.yaml component list and produces a flat list of
nets, each carrying its endpoint set. build_cn_maps assigns each net a unique
integer cn-id and groups endpoints by owner (component or board instance).
"""

from constants_mvp import BOARD_PADS, SINGLE_PIN_TERMINAL


def resolve_nets(components, comp_by_name):
    """Return list of (net_id_str, style, [endpoint, ...]).

    Endpoint forms:
      ("comp",  comp_name, terminal_id)
      ("board", "xiao",    pad_name)
    """
    nets = []

    for comp in components:
        name  = comp["name"]
        ctype = comp["type"]
        if comp.get("dnp"):
            continue

        # Single-pin components
        if "pin" in comp and ctype in SINGLE_PIN_TERMINAL:
            pad_name = str(comp["pin"])
            terminal = SINGLE_PIN_TERMINAL[ctype]
            if pad_name in BOARD_PADS:
                nets.append((
                    f"net_{name}_{terminal}",
                    "solid",
                    [("comp", name, terminal), ("board", "xiao", pad_name)],
                ))

        # Serial-bus components
        if "serial" in comp and "pins" in comp.get("serial", {}):
            for terminal, pad_name in comp["serial"]["pins"].items():
                pad_name = str(pad_name)
                if pad_name in BOARD_PADS:
                    nets.append((
                        f"net_{name}_{terminal}",
                        "solid",
                        [("comp", name, terminal), ("board", "xiao", pad_name)],
                    ))

        # LiPo charger control pins
        if ctype == "lipo_charger":
            for yaml_key, terminal in [("pin_hichg", "hichg"), ("pin_chg", "chg")]:
                if yaml_key in comp:
                    pad_name = str(comp[yaml_key])
                    if pad_name in BOARD_PADS:
                        nets.append((
                            f"net_{name}_{terminal}",
                            "solid",
                            [("comp", name, terminal), ("board", "xiao", pad_name)],
                        ))

        # ADC enable control line (comp-to-comp, dashed)
        if ctype == "adc_in" and "enable" in comp:
            en_name = comp["enable"]
            if en_name in comp_by_name:
                nets.append((
                    f"net_{name}_enable_ctrl",
                    "dashed",
                    [("comp", name, "enable"), ("comp", en_name, "pin")],
                ))

    return nets


def build_cn_maps(nets):
    """Return (comp_cns, board_cns) keyed by owner.

    comp_cns  = {comp_name: [(cn_id, terminal), ...]}
    board_cns = [(cn_id, pad_name), ...]
    """
    comp_cns  = {}
    board_cns = []

    for cn_id, (_, _, endpoints) in enumerate(nets):
        for ep_type, ep_name, ep_terminal in endpoints:
            if ep_type == "board":
                board_cns.append((cn_id, ep_terminal))
            else:
                comp_cns.setdefault(ep_name, []).append((cn_id, ep_terminal))

    return comp_cns, board_cns
