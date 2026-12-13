# Getting started

[Home](../README.md) · [System information](system-information.md) · [Development](development.md)

Use the release ISO to try ShawnOS without compiling it. Use the Ubuntu build
steps when you want to work on the source.

## Download and check the ISO

Download the ISO and `SHA256SUMS` from the
[latest release](https://github.com/Intality/ShawnOS/releases/latest).
Keep both files in the same folder.

On Ubuntu, open that folder in a terminal and run the checksum check.

```sh
sha256sum --check SHA256SUMS
```

An `OK` result means the ISO matches the checksum supplied with the release.

## Set up VirtualBox

Create a VM for ShawnOS and use these settings for the tested baseline.

| Setting | Value |
|---|---|
| OS type | Other, 64-bit |
| CPUs | 1 |
| RAM | 64 MB |
| Firmware | BIOS |
| I/O APIC | Enabled |
| Graphics controller | VBoxVGA |
| Keyboard | PS/2 |
| Pointing device | PS/2 mouse |
| Optical drive | The downloaded ShawnOS ISO |

Boot the VM from its optical drive. Current apps store their data in RAM, so a
virtual hard disk is optional for trying the desktop.

When testing a new ISO, start from a powered-off VM. A saved state resumes the
kernel that was already in memory.

Click inside the VM to use the mouse and keyboard. Right Ctrl releases capture.
ShawnOS uses its own PS/2 drivers. Guest Additions and USB tablet input are
currently unsupported.

## Try the desktop

Click an icon to open Terminal, Notes, About, or Appearance. F1 through F4 open
the same apps in that order.

Try `help`, `cpu`, `mem`, and `uptime` in Terminal. About shows the same readable
CPU speed, memory, and uptime. Appearance changes the wallpaper.

Notes supports typing, line breaks, and Backspace. Closing and reopening Notes
keeps its text for that session. Rebooting clears it.

The full [desktop controls](../README.md#desktop-controls) are on the home page.

## Run a source build in Ubuntu

Install prerequisites and build using the [home-page commands](../README.md#build-in-ubuntu).
Then run this from the project directory.

```sh
make run TOOLCHAIN=llvm
```

QEMU uses its GTK display by default. Click inside the window, or use
**View → Grab Input**. Ctrl+Alt+G toggles mouse and keyboard capture. F1 opens
Terminal and provides a quick keyboard check.

QEMU uses software emulation by default. This setup runs inside an Ubuntu
VirtualBox VM without requiring nested virtualization.

## If input or boot appears stuck

**Uptime advances, but the pointer stays still.** Check input capture first.
In VirtualBox, confirm PS/2 mouse and keyboard are selected. In QEMU, try
Ctrl+Alt+G. The alternate QEMU display options are in the
[developer guide](development.md#input-diagnostics).

**Uptime and input both stop.** Start the latest release ISO from a powered-off
VM and check the tested VirtualBox settings above. Record the ISO version, VM
settings, and what appears on screen when reporting the problem.

**CPU speed says `Unavailable`.** Some CPUs and VM configurations omit the
frequency information. The [system-information guide](system-information.md#cpu-speed)
explains the available readings.

**About's uptime changes a menu or tooltip.** This known v0.4.0 drawing problem
is tracked in [issue #9](https://github.com/Intality/ShawnOS/issues/9).

For a QEMU source build, boot and input messages are recorded in
`build/run-serial.log`. The developer guide explains the messages and test tools.
