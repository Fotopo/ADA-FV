"""Boot diagnostics for BANCO_2.

Writes one line per boot to /bootlog.txt with the reset cause, so a power
failure can be diagnosed later over USB. Does nothing else: main.py remains
the program that runs the bank.
"""

try:
    import machine

    _names = {}
    for _name in dir(machine):
        if _name.endswith("RESET"):
            try:
                _names[getattr(machine, _name)] = _name
            except Exception:
                pass
    _cause = machine.reset_cause()

    _size = 0
    try:
        _size = len(open("/bootlog.txt").read())
    except Exception:
        _size = 0
    if _size > 2500:
        try:
            open("/bootlog.txt", "w").close()
        except Exception:
            pass

    _count = 0
    try:
        for _line in open("/bootlog.txt"):
            if _line.startswith("boot #"):
                _count += 1
    except Exception:
        pass

    with open("/bootlog.txt", "a") as _log:
        _log.write("boot #%d cause=%s (%d)\n"
                   % (_count + 1, _names.get(_cause, "?"), _cause))
except Exception:
    pass
