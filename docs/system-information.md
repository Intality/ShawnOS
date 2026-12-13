# Understanding system information

[Home](../README.md) · [Getting started](getting-started.md) · [Development](development.md)

About gives a quick overview of the system. Terminal's `cpu`, `mem`, and
`uptime` commands provide the same readings and additional memory detail.

## CPU speed

| Reading | Meaning |
|---|---|
| CPU base speed | The processor's reported nominal base frequency |
| CPU boot speed | A startup frequency reported by the firmware |
| Unavailable | The CPU and firmware did not provide a supported frequency reading |

Values below 1 GHz appear in MHz, such as `800 MHz`. Values of 1 GHz and above
appear in GHz, such as `2.60 GHz`. These readings describe the reported specification or
startup speed. Live turbo and overclocking measurements are future work.

For Intel processors, ShawnOS checks CPUID leaf 0x16, then an explicit frequency
suffix in the CPU's reported brand string. A vendor-independent SMBIOS reading
provides the boot-speed fallback. The [CPU compatibility guide](cpu-support.md)
describes the checks and platform limits.

## Memory

ShawnOS uses the familiar 1024-based MB and GB display. For example, assigning
4096 MB in VirtualBox corresponds to 4.00 GB. Values are rounded to two decimal
places. In this display, MB represents 1,048,576 bytes and GB represents
1,073,741,824 bytes.

The `mem` command distinguishes four measurements.

| Reading | Meaning |
|---|---|
| Detected RAM | RAM identified in the bootloader's memory map |
| Usable RAM | RAM that the map makes available for allocation |
| Managed RAM | Whole usable pages tracked by ShawnOS's frame allocator, including its bookkeeping |
| Free RAM | Pages available after bookkeeping and outstanding allocations |

Detected RAM includes usable RAM, kernel and module regions, bootloader memory,
and ACPI memory. Device address ranges and ambiguous reserved ranges are
excluded, so the detected figure can be slightly below the configured capacity.

The allocator manages usable memory above 4 GB as well as below it. Reserved
memory and allocator bookkeeping reduce the amount available for allocation.
The [architecture guide](architecture.md#physical-memory) explains the memory map
and allocation rules.

## Uptime

Uptime measures elapsed time since boot. Leading zero units are omitted.

| Display | Meaning |
|---|---|
| `0s` | Just booted |
| `1m 0s` | One minute |
| `12h 32m 3s` | Twelve hours, thirty-two minutes, three seconds |
| `1d 1h 1m 1s` | One day, one hour, one minute, one second |

A date-and-time clock is planned in the [roadmap](roadmap.md). The current uptime
counter measures how long the session has been running.

## Developer diagnostics

Raw timer readings are written to the serial log. The boot log records the PIT
tick rate. Running `cpu` records the TSC counter rate calibrated at boot, and
running `uptime` records elapsed seconds, timer ticks, and idle wakes.

For a normal QEMU run, read these messages in `build/run-serial.log`.
Tests retain their own logs. See the [developer guide](development.md#tests)
for the test commands and evidence folders.
