"""Shared visual theme for the BMS client."""

BG = [0.043, 0.043, 0.055, 1]
SURFACE = [0.09, 0.09, 0.11, 1]
SURFACE_ALT = [0.13, 0.13, 0.16, 1]
BORDER = [0.20, 0.20, 0.24, 1]
TEXT = [0.92, 0.93, 0.95, 1]
MUTED = [0.55, 0.57, 0.63, 1]
PRIMARY = [0.16, 0.71, 0.96, 1]
OK = [0.30, 0.79, 0.44, 1]
WARN = [1.0, 0.70, 0.20, 1]
DANGER = [0.94, 0.33, 0.32, 1]
CHARGING = [0.30, 0.79, 0.44, 1]
DISCHARGING = [0.16, 0.71, 0.96, 1]
IDLE = [0.55, 0.57, 0.63, 1]

PALETTE_HEX = {
    "bg": "0B0B0E",
    "surface": "17171C",
    "surface_alt": "212128",
    "primary": "29B5F5",
    "ok": "4DCA71",
    "warn": "FFB333",
    "danger": "F05452",
}


def soc_color(soc):
    if soc >= 60:
        return OK
    if soc >= 25:
        return WARN
    return DANGER


def temperature_color(value):
    if value >= 50:
        return DANGER
    if value >= 42 or value <= 0:
        return WARN
    return OK


def cell_color(voltage, chemistry="lifepo4", nom_min=2.9, nom_max=3.5):
    if voltage <= 0:
        return MUTED
    if voltage >= nom_max:
        return OK
    if voltage <= nom_min:
        return DANGER
    return WARN


def current_color(current):
    if current > 0.05:
        return CHARGING
    if current < -0.05:
        return DISCHARGING
    return IDLE
