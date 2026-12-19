#!/usr/bin/env python3
"""Read every value a USB UPS reports, straight from Linux hidraw (no NUT needed).

Parses the UPS's HID report descriptor (Power Device pages 0x84/0x85), asks the UPS for each
feature/input report, and prints one JSON object: {"ok", "time", "devices": [{"name", "values": {...}}]}.
Tested on Arch Linux and on Batocera (plain python3, run as root or with hidraw access).
Usage: ups_read.py [--raw]     (--raw also lists unnamed vendor values)
Part of roku-ai-lab: hub/ups/ups_read.py
"""
import fcntl, glob, json, os, sys, time

POWER = {  # usage page 0x84 (Power Device)
    0x01: "iName", 0x02: "PresentStatus", 0x03: "ChangedStatus", 0x04: "UPS", 0x10: "BatterySystem",
    0x12: "Battery", 0x16: "PowerConverter", 0x1A: "Input", 0x1C: "Output", 0x1E: "Flow", 0x20: "Outlet",
    0x24: "PowerSummary", 0x30: "Voltage", 0x31: "Current", 0x32: "Frequency", 0x33: "ApparentPower",
    0x34: "ActivePower", 0x35: "PercentLoad", 0x36: "Temperature", 0x37: "Humidity", 0x38: "BadCount",
    0x40: "ConfigVoltage", 0x41: "ConfigCurrent", 0x42: "ConfigFrequency", 0x43: "ConfigApparentPower",
    0x44: "ConfigActivePower", 0x45: "ConfigPercentLoad", 0x46: "ConfigTemperature", 0x50: "SwitchOnControl",
    0x51: "SwitchOffControl", 0x52: "ToggleControl", 0x53: "LowVoltageTransfer", 0x54: "HighVoltageTransfer",
    0x55: "DelayBeforeReboot", 0x56: "DelayBeforeStartup", 0x57: "DelayBeforeShutdown", 0x58: "Test",
    0x5A: "AudibleAlarmControl", 0x60: "Present", 0x61: "Good", 0x62: "InternalFailure",
    0x63: "VoltageOutOfRange", 0x64: "FrequencyOutOfRange", 0x65: "Overload", 0x66: "OverCharged",
    0x67: "OverTemperature", 0x68: "ShutdownRequested", 0x69: "ShutdownImminent", 0x6B: "SwitchOnOff",
    0x6C: "Switchable", 0x6D: "Used", 0x6E: "Boost", 0x6F: "Buck", 0x70: "Initialized", 0x71: "Tested",
    0x72: "AwaitingPower", 0x73: "CommunicationLost", 0xFD: "iManufacturer", 0xFE: "iProduct", 0xFF: "iSerialNumber",
}
BATTERY = {  # usage page 0x85 (Battery System)
    0x01: "SMBBatteryMode", 0x02: "SMBBatteryStatus", 0x29: "RemainingCapacityLimit", 0x2A: "RemainingTimeLimit",
    0x2C: "CapacityMode", 0x42: "BelowRemainingCapacityLimit", 0x43: "RemainingTimeLimitExpired",
    0x44: "Charging", 0x45: "Discharging", 0x46: "FullyCharged", 0x47: "FullyDischarged", 0x4B: "NeedReplacement",
    0x64: "RelativeStateOfCharge", 0x65: "AbsoluteStateOfCharge", 0x66: "RemainingCapacity",
    0x67: "FullChargeCapacity", 0x68: "RunTimeToEmpty", 0x69: "AverageTimeToEmpty", 0x6A: "AverageTimeToFull",
    0x6B: "CycleCount", 0x80: "BattPackModelLevel", 0x83: "DesignCapacity", 0x85: "ManufactureDate",
    0x89: "iDeviceChemistry", 0x8B: "Rechargeable", 0x8C: "WarningCapacityLimit",
    0x8D: "CapacityGranularity1", 0x8E: "CapacityGranularity2", 0x8F: "iOEMInformation",
    0xD0: "ACPresent", 0xD1: "BatteryPresent", 0xD2: "PowerFail", 0xD3: "AlarmInhibited",
    0xD4: "ThermistorUnderRange", 0xD5: "ThermistorHot", 0xD6: "ThermistorCold",
    0xD7: "ThermistorOverRange", 0xDB: "VoltageNotRegulated",
}


def usage_name(u):
    page, uid = u >> 16, u & 0xFFFF
    table = POWER if page == 0x84 else BATTERY if page == 0x85 else None
    if table and uid in table:
        return table[uid]
    return f"x{page:04X}.{uid:04X}"


def parse_descriptor(desc):
    """Return a list of fields: (kind, report_id, bit_offset, bit_size, signed, exponent, path)."""
    g = {"page": 0, "lmin": 0, "lmax": 0, "exp": 0, "size": 0, "id": 0, "count": 0}
    stack, local, colls, fields, offsets = [], [], [], [], {}
    umin = None
    i = 0
    while i < len(desc):
        b = desc[i]
        if b == 0xFE:  # long item
            i += 3 + desc[i + 1]
            continue
        n = (0, 1, 2, 4)[b & 3]
        data = int.from_bytes(desc[i + 1:i + 1 + n], "little") if n else 0
        sdata = data - (1 << (8 * n)) if n and data >> (8 * n - 1) else data
        typ, tag = (b >> 2) & 3, b >> 4
        i += 1 + n
        if typ == 1:  # global
            if tag == 0: g["page"] = data
            elif tag == 1: g["lmin"] = sdata
            elif tag == 2: g["lmax"] = sdata if g["lmin"] < 0 else data
            elif tag == 5: g["exp"] = data - 16 if data > 7 else data
            elif tag == 7: g["size"] = data
            elif tag == 8: g["id"] = data
            elif tag == 9: g["count"] = data
            elif tag == 10: stack.append(dict(g))
            elif tag == 11 and stack: g = stack.pop()
        elif typ == 2:  # local
            full = data if n == 4 else (g["page"] << 16) | data
            if tag == 0: local.append(full)
            elif tag == 1: umin = full
            elif tag == 2 and umin is not None:
                local.extend(range(umin, full + 1)); umin = None
        elif typ == 0:  # main
            if tag == 10:
                colls.append(usage_name(local[0]) if local else "Collection")
            elif tag == 12 and colls:
                colls.pop()
            elif tag in (8, 11):  # input, feature
                kind = "input" if tag == 8 else "feature"
                key = (kind, g["id"])
                off = offsets.get(key, 0)
                constant = data & 1
                for k in range(g["count"]):
                    if not constant and local:
                        u = local[min(k, len(local) - 1)]
                        fields.append((kind, g["id"], off, g["size"], g["lmin"] < 0, g["exp"],
                                       ".".join(colls + [usage_name(u)])))
                    off += g["size"]
                offsets[key] = off
            local, umin = [], None
    return fields, offsets


def ioc(nr, size):  # _IOC(_IOC_READ|_IOC_WRITE, 'H', nr, size)
    return (3 << 30) | (size << 16) | (ord("H") << 8) | nr


def get_report(fd, kind, rid, nbytes):
    buf = bytearray(nbytes + 1)
    buf[0] = rid
    nr = 0x07 if kind == "feature" else 0x0A  # HIDIOCGFEATURE / HIDIOCGINPUT
    try:
        got = fcntl.ioctl(fd, ioc(nr, len(buf)), buf, True)
    except OSError:
        return None
    if got <= 0:
        return None
    return bytes(buf[1:got]) if rid else bytes(buf[:got])


def bits(data, off, size, signed):
    v = int.from_bytes(data, "little") >> off & ((1 << size) - 1)
    if signed and size > 1 and v >> (size - 1):
        v -= 1 << size
    return v


def sysfs(path, name):
    try:
        return open(os.path.join(path, name)).read().strip()
    except OSError:
        return ""


def read_device(node, raw=False):
    sys_dev = os.path.realpath(f"/sys/class/hidraw/{os.path.basename(node)}/device")
    desc = open(f"{sys_dev}/report_descriptor", "rb").read()
    fields, offsets = parse_descriptor(desc)
    names = " ".join(f[6] for f in fields)
    if "PowerSummary" not in names and "PresentStatus" not in names and "Battery" not in names:
        return None  # not a power device interface
    usb = sys_dev
    for _ in range(6):  # walk up to the USB device for name/serial
        if os.path.exists(f"{usb}/idVendor"):
            break
        usb = os.path.dirname(usb)
    values = {}
    fd = os.open(node, os.O_RDWR | os.O_NONBLOCK)
    try:
        cache = {}
        for kind, rid, off, size, signed, exp, path in fields:
            if path.split(".")[-1].startswith("x") and not raw:
                continue
            key = (kind, rid)
            if key not in cache:
                cache[key] = get_report(fd, kind, rid, (offsets[key] + 7) // 8)
            data = cache[key]
            if data is None or off + size > len(data) * 8:
                continue
            v = bits(data, off, size, signed)
            if exp:
                v = round(v * 10 ** exp, 6)
            values.setdefault(path, v)
    finally:
        os.close(fd)
    return {"node": node, "usb_port": os.path.basename(usb), "manufacturer": sysfs(usb, "manufacturer"),
            "product": sysfs(usb, "product"), "serial": sysfs(usb, "serial"),
            "devnum": sysfs(usb, "devnum"), "values": values}  # devnum changes on every USB reconnect


def main():
    print(json.dumps(read_all("--raw" in sys.argv)))


def read_all(raw=False):
    devices, seen = [], set()
    for node in sorted(glob.glob("/dev/hidraw*")):
        try:
            d = read_device(node, raw)
        except OSError as e:
            continue
        if not d or not d["values"]:
            continue
        ident = (d["usb_port"], d["serial"])
        if ident in seen:  # second interface of the same UPS: merge
            for dev in devices:
                if (dev["usb_port"], dev["serial"]) == ident:
                    for k, v in d["values"].items():
                        dev["values"].setdefault(k, v)
            continue
        seen.add(ident)
        devices.append(d)
    return {"ok": bool(devices), "time": int(time.time()), "devices": devices}


if __name__ == "__main__":
    main()
