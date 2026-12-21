"""Detailed local hardware inventory collector (Windows CIM + cross-platform fallbacks)."""

from __future__ import annotations

import json
import logging
import platform
import socket
import subprocess
import sys
import time
from datetime import UTC, datetime
from typing import Any

import psutil

from pc_dashboard.collectors.disk import collect_disk_metrics
from pc_dashboard.collectors.memory import collect_memory_metrics
from pc_dashboard.collectors.system import collect_battery_metrics
from pc_dashboard.utils.formatting import format_duration

logger = logging.getLogger(__name__)

_MEMORY_TYPES = {
    20: "DDR",
    21: "DDR2",
    24: "DDR3",
    26: "DDR4",
    30: "LPDDR4",
    34: "DDR5",
    35: "LPDDR5",
}

_FORM_FACTORS = {
    8: "DIMM",
    12: "SO-DIMM",
}

_PS_HARDWARE_SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
$data = [ordered]@{
    cs = Get-CimInstance Win32_ComputerSystem | Select-Object -First 1 `
        Manufacturer, Model, SystemType, TotalPhysicalMemory
    os = Get-CimInstance Win32_OperatingSystem | Select-Object -First 1 `
        Caption, Version, BuildNumber, OSArchitecture
    board = Get-CimInstance Win32_BaseBoard | Select-Object -First 1 `
        Manufacturer, Product, Version, SerialNumber
    bios = Get-CimInstance Win32_BIOS | Select-Object -First 1 `
        Manufacturer, SMBIOSBIOSVersion, ReleaseDate
    cpu = Get-CimInstance Win32_Processor | Select-Object -First 1 `
        Name, Manufacturer, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed, `
        CurrentClockSpeed, L2CacheSize, L3CacheSize, SocketDesignation, Caption
    ram = @(Get-CimInstance Win32_PhysicalMemory | Select-Object `
        DeviceLocator, Manufacturer, PartNumber, Capacity, Speed, ConfiguredClockSpeed, `
        SMBIOSMemoryType, FormFactor)
    disks = @(Get-CimInstance Win32_DiskDrive | Select-Object Model, InterfaceType, `
        MediaType, Size, Status)
    gpu = @(Get-CimInstance Win32_VideoController | Select-Object `
        Name, AdapterRAM, DriverVersion, CurrentHorizontalResolution, `
        CurrentVerticalResolution, CurrentRefreshRate, VideoProcessor)
    battery = Get-CimInstance Win32_Battery | Select-Object -First 1 `
        Name, EstimatedChargeRemaining, BatteryStatus, Chemistry, DesignVoltage
}
$data | ConvertTo-Json -Depth 4 -Compress
"""


def _safe_str(value: Any, fallback: str = "Unavailable") -> str:
    if value is None:
        return fallback
    text = str(value).strip()
    return text if text else fallback


def _safe_gb(bytes_val: Any) -> str | None:
    try:
        num = float(bytes_val)
        if num <= 0:
            return None
        return f"{num / (1024 ** 3):.1f} GB".replace(".0 GB", " GB")
    except (TypeError, ValueError):
        return None


def _run_windows_cim() -> dict[str, Any]:
    """Run a single batched CIM query on Windows without flashing a console window."""
    if sys.platform != "win32":
        return {}
    kwargs: dict[str, Any] = {
        "capture_output": True,
        "text": True,
        "timeout": 12,
    }
    if hasattr(subprocess, "CREATE_NO_WINDOW"):
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", _PS_HARDWARE_SCRIPT],
            **kwargs,
        )
        raw = (proc.stdout or "").strip()
        if not raw:
            return {}
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except Exception as exc:
        logger.debug("Windows CIM hardware query failed: %s", exc)
        return {}


def _as_list(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    if isinstance(value, dict):
        return [value]
    return []


def collect_hardware_details() -> dict[str, Any]:
    """Collect a complete structured inventory of local system hardware and OS details."""
    cim = _run_windows_cim()
    cs = cim.get("cs") if isinstance(cim.get("cs"), dict) else {}
    os_cim = cim.get("os") if isinstance(cim.get("os"), dict) else {}
    board = cim.get("board") if isinstance(cim.get("board"), dict) else {}
    bios = cim.get("bios") if isinstance(cim.get("bios"), dict) else {}
    cpu_cim = cim.get("cpu") if isinstance(cim.get("cpu"), dict) else {}
    ram_list = _as_list(cim.get("ram"))
    disk_list = _as_list(cim.get("disks"))
    gpu_list = _as_list(cim.get("gpu"))
    bat_cim = cim.get("battery") if isinstance(cim.get("battery"), dict) else {}

    # Uptime
    uptime_str = "Unavailable"
    boot_str = "Unavailable"
    try:
        bt = psutil.boot_time()
        boot_str = datetime.fromtimestamp(bt, tz=UTC).astimezone().strftime("%Y-%m-%d %H:%M:%S")
        uptime_str = format_duration(max(0.0, time.time() - bt))
    except Exception:
        pass

    # CPU summary
    phys = cpu_cim.get("NumberOfCores") or psutil.cpu_count(logical=False)
    log = cpu_cim.get("NumberOfLogicalProcessors") or psutil.cpu_count(logical=True)
    max_mhz = cpu_cim.get("MaxClockSpeed")
    cur_mhz = cpu_cim.get("CurrentClockSpeed")
    if max_mhz is None or cur_mhz is None:
        try:
            freq = psutil.cpu_freq()
            if freq:
                cur_mhz = cur_mhz or (round(freq.current) if freq.current else None)
                max_mhz = max_mhz or (round(freq.max) if freq.max else None)
        except Exception:
            pass

    l2 = cpu_cim.get("L2CacheSize")
    l3 = cpu_cim.get("L3CacheSize")
    cache_parts = []
    if l2:
        cache_parts.append(f"L2: {int(l2) // 1024} MB" if int(l2) >= 1024 else f"L2: {l2} KB")
    if l3:
        cache_parts.append(f"L3: {int(l3) // 1024} MB" if int(l3) >= 1024 else f"L3: {l3} KB")

    cpu_rows = [
        ("Processor Name", _safe_str(cpu_cim.get("Name") or platform.processor())),
        ("Manufacturer", _safe_str(cpu_cim.get("Manufacturer"))),
        ("Variant / Caption", _safe_str(cpu_cim.get("Caption"))),
        ("Cores / Threads", f"{phys or '—'} Cores / {log or '—'} Threads"),
        ("Base / Max Clock", f"{max_mhz} MHz" if max_mhz else "Unavailable"),
        ("Current Clock", f"{cur_mhz} MHz" if cur_mhz else "Unavailable"),
        ("Cache", ", ".join(cache_parts) if cache_parts else "Unavailable"),
        ("Socket", _safe_str(cpu_cim.get("SocketDesignation"))),
    ]

    # System & OS
    os_caption = _safe_str(os_cim.get("Caption") or f"{platform.system()} {platform.release()}")
    build = os_cim.get("BuildNumber")
    ver = _safe_str(os_cim.get("Version") or platform.version())
    if build:
        ver = f"{ver} (Build {build})"
    system_rows = [
        ("Device Name / Hostname", _safe_str(socket.gethostname())),
        ("Manufacturer", _safe_str(cs.get("Manufacturer"))),
        ("Model / Variant", _safe_str(cs.get("Model"))),
        ("System Type", _safe_str(cs.get("SystemType") or platform.machine())),
        ("Operating System", os_caption),
        ("OS Version", ver),
        ("Architecture", _safe_str(os_cim.get("OSArchitecture") or platform.machine())),
        ("Uptime", uptime_str),
        ("Last Boot", boot_str),
        ("Python Runtime", platform.python_version()),
    ]

    # Motherboard & BIOS
    board_rows = [
        ("Manufacturer", _safe_str(board.get("Manufacturer"))),
        ("Product / Model", _safe_str(board.get("Product"))),
        ("Board Version", _safe_str(board.get("Version"))),
        ("BIOS Vendor", _safe_str(bios.get("Manufacturer"))),
        ("BIOS Version", _safe_str(bios.get("SMBIOSBIOSVersion"))),
    ]
    serial = _safe_str(board.get("SerialNumber"), "")
    if serial and serial.lower() not in {"to be filled by o.e.m.", "default string", "none"}:
        board_rows.insert(3, ("Serial Number", serial))

    # RAM
    mem = collect_memory_metrics()
    used_memory = (
        f"{mem.used_gb:g} GB ({mem.usage_percent:.1f}%)"
        if mem.used_gb is not None and mem.usage_percent is not None
        else "Unavailable"
    )
    swap = (
        f"{mem.swap_used_gb:g} / {mem.swap_total_gb:g} GB"
        if mem.swap_total_gb is not None and mem.swap_used_gb is not None
        else "Unavailable"
    )
    ram_rows: list[tuple[str, str]] = [
        ("Total Installed", f"{mem.total_gb:g} GB" if mem.total_gb is not None else "Unavailable"),
        ("Currently Used", used_memory),
        (
            "Available",
            f"{mem.available_gb:g} GB" if mem.available_gb is not None else "Unavailable",
        ),
        ("Swap / Pagefile", swap),
    ]
    for idx, stick in enumerate(ram_list, 1):
        cap = _safe_gb(stick.get("Capacity")) or "?"
        speed = stick.get("ConfiguredClockSpeed") or stick.get("Speed")
        mem_type = _MEMORY_TYPES.get(stick.get("SMBIOSMemoryType"), "")
        form = _FORM_FACTORS.get(stick.get("FormFactor"), "")
        slot = _safe_str(stick.get("DeviceLocator"), f"Slot {idx}")
        parts = [cap]
        if mem_type:
            parts.append(mem_type)
        if speed:
            parts.append(f"{speed} MHz")
        if form:
            parts.append(form)
        mfg = _safe_str(stick.get("Manufacturer"), "")
        if mfg and mfg.lower() not in {"unknown", "none"}:
            parts.append(mfg)
        part_no = _safe_str(stick.get("PartNumber"), "")
        if part_no and part_no.lower() not in {"unknown", "none"}:
            parts.append(f"({part_no})")
        ram_rows.append((f"Module {idx} — {slot}", " · ".join(parts)))

    # Storage
    disk_metrics = collect_disk_metrics()
    storage_rows: list[tuple[str, str]] = []
    for idx, drv in enumerate(disk_list, 1):
        model = _safe_str(drv.get("Model"), f"Drive {idx}")
        cap = _safe_gb(drv.get("Size")) or "Unknown size"
        iface = _safe_str(drv.get("InterfaceType"), "")
        media = _safe_str(drv.get("MediaType"), "")
        status = _safe_str(drv.get("Status"), "")
        details = [cap]
        if iface:
            details.append(iface)
        if media:
            details.append(media)
        if status:
            details.append(status)
        storage_rows.append((f"Physical Drive {idx} — {model}", " · ".join(details)))
    for part in disk_metrics.partitions:
        if part.status == "available" and part.total_gb is not None and part.used_gb is not None:
            pct = f"{part.usage_percent:.1f}%" if part.usage_percent is not None else "—"
            fs = f" ({part.filesystem})" if part.filesystem else ""
            description = (
                f"{part.used_gb:g} GB / {part.total_gb:g} GB used ({pct})"
            )
            storage_rows.append((f"Volume {part.mountpoint}{fs}", description))

    # Display & Graphics
    display_rows: list[tuple[str, str]] = []
    for idx, gpu in enumerate(gpu_list, 1):
        name = _safe_str(gpu.get("Name"), f"Adapter {idx}")
        vram = _safe_gb(gpu.get("AdapterRAM"))
        driver = _safe_str(gpu.get("DriverVersion"), "")
        hres = gpu.get("CurrentHorizontalResolution")
        vres = gpu.get("CurrentVerticalResolution")
        hz = gpu.get("CurrentRefreshRate")
        parts = []
        if vram:
            parts.append(f"VRAM: {vram}")
        if hres and vres:
            res = f"{hres}×{vres}"
            if hz:
                res += f" @ {hz} Hz"
            parts.append(res)
        if driver:
            parts.append(f"Driver {driver}")
        display_rows.append((f"GPU {idx} — {name}", " · ".join(parts) if parts else "Installed"))

    # Battery
    bat = collect_battery_metrics()
    if bat.status == "available":
        state = "Charging / Plugged in" if bat.power_plugged else "On Battery"
        rem = (
            format_duration(bat.seconds_left)
            if bat.seconds_left is not None
            else "Calculating / AC"
        )
        battery_rows = [
            ("Status", state),
            ("Charge Level", f"{bat.percent:.0f}%" if bat.percent is not None else "Unavailable"),
            ("Time Remaining", rem),
        ]
        if bat_cim.get("Name"):
            battery_rows.insert(0, ("Battery Name", _safe_str(bat_cim.get("Name"))))
        if bat_cim.get("DesignVoltage"):
            try:
                volts = float(bat_cim["DesignVoltage"]) / 1000.0
                battery_rows.append(("Design Voltage", f"{volts:.2f} V"))
            except (TypeError, ValueError):
                pass
    else:
        battery_rows = [
            ("Status", "No battery detected (Desktop / AC power)"),
        ]

    return {
        "system": system_rows,
        "cpu": cpu_rows,
        "ram": ram_rows,
        "storage": storage_rows,
        "motherboard": board_rows,
        "display": display_rows,
        "battery": battery_rows,
    }
