"""Estimate the battery balance from MPPT charging and AC output.

The MPPT only reports charging current. The inverter has no data port, so its
DC draw is estimated from PZEM AC power using two provisional constants:
inverter idle consumption and conversion efficiency. These are estimates,
never measurements of battery current.
"""

import config as cfg


def battery_balance(vbat, charge_a, ac_w):
    """Return estimated inverter draw and net battery current.

    Positive net current means net charging; negative means net discharging.
    Callers must pass measurements from the same sampling cycle.
    """
    if vbat is None or vbat <= 0:
        raise ValueError("battery voltage must be positive")
    if ac_w is None or ac_w < 0:
        raise ValueError("AC power must be zero or positive")
    inverter_a = (ac_w / cfg.INVERSOR_EFICIENCIA + cfg.INVERSOR_REPOSO_W) / vbat
    net_a = charge_a - inverter_a
    if net_a > cfg.BALANCE_DEADBAND_A:
        mode = "charging"
    elif net_a < -cfg.BALANCE_DEADBAND_A:
        mode = "discharging"
    else:
        mode = "idle"
    return {
        "Inverter_draw_est_A": round(inverter_a, 2),
        "Bat_net_est_A": round(net_a, 2),
        "Bat_net_est_W": round(net_a * vbat, 2),
        "Bat_mode_est": mode,
    }
