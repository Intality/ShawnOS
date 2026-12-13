# ShawnOS

ShawnOS is an independent 64-bit x86-64 operating system built in C++. It has its
own kernel and boots into a desktop with built-in apps. Ubuntu is the development
environment used to build and test it.

The latest release is **v0.4.0, Experimental Beta**.

[Download the latest release](https://github.com/Intality/ShawnOS/releases/latest)
or follow the [setup guide](docs/getting-started.md).

## What is included

- A desktop with an Applications menu, taskbar, and movable windows.
- Terminal, Notes, About, and Appearance apps.
- Mouse and keyboard input, including Shift and Caps Lock.
- CPU speed, memory, and readable uptime in About.
- A Notes editor that keeps text when you close and reopen its window.
- Two wallpaper choices, Alpine and Dusk.

**Notes are stored in RAM. Restarting or shutting down clears them.**

## Try ShawnOS in VirtualBox

1. Download `ShawnOS-v0.4.0.iso` from the release page.
2. Create a separate VM for ShawnOS. The tested baseline uses one CPU, 64 MB RAM,
   BIOS, I/O APIC enabled, VBoxVGA, and PS/2 keyboard and mouse.
3. Mount the ISO as the VM's optical disc and start the VM from a powered-off state.
4. Use the desktop icons or Applications menu to open an app.

Right Ctrl releases VirtualBox's captured keyboard and mouse. The
[setup guide](docs/getting-started.md) includes checksum verification and help
with input and boot problems.

## Build in Ubuntu

Install the build tools once in Ubuntu.

```sh
sudo apt-get update
sudo apt-get install -y git build-essential clang lld curl xorriso qemu-system-x86 python3
```

For a new checkout, get the source and build it.

```sh
git clone https://github.com/Intality/ShawnOS.git
cd ShawnOS
make TOOLCHAIN=llvm
```

The bootable ISO is `build/myos-x86_64.iso`. The `myos` filenames come from the
project's original temporary name.

To run it in QEMU from the project directory, use the following command.

```sh
make run TOOLCHAIN=llvm
```

For an existing checkout, open its project directory first. The development VM
uses `/home/shawn/ShawnOS`. See the [developer guide](docs/development.md) for
tests, debugging, and the source-code tour.

## Desktop controls

| Action | Control |
|---|---|
| Open an app | Click its desktop or taskbar icon |
| Open Applications | Click the four-square taskbar button |
| Move a window | Drag its title bar |
| Minimize and restore | Click minus, then its taskbar icon |
| Close a window | Click the cross |
| Open Terminal / Notes / About / Appearance | F1 / F2 / F3 / F4 |
| Switch windows | Tab |
| Dismiss the menu or close the active window | Escape |

Terminal's `help` command lists its built-in commands. `cpu`, `mem`, and `uptime`
show system information. Notes supports typing, Enter, and Backspace, up to
2,047 characters.

## Current limits

Apps run together inside the kernel. Files and settings live in RAM. External
program installation, disk storage, networking, sound, and USB input are future
work. Keyboard input uses a US-QWERTY layout.

The normal ISO requests 1024×768. The desktop accepts RGB32 framebuffers from
640×480 through 1920×1200. The automated desktop checks cover 1024×768 and
640×480. Real hardware and UEFI input still need separate verification.

## More guides

| Guide | What you will find |
|---|---|
| [Getting started](docs/getting-started.md) | Run the ISO and troubleshoot boot or input |
| [System information](docs/system-information.md) | What CPU speed, memory, and uptime mean |
| [Development](docs/development.md) | Build, test, debug, and find the relevant code |
| [Roadmap](docs/roadmap.md) | Completed releases and future plans |
| [Release process](docs/release.md) | Prepare, verify, and publish a release |
| [Kernel architecture](docs/architecture.md) | Memory, interrupts, and boot internals |

## License

The source currently uses the [MIT license](LICENSE). Dependencies have their own
license terms, listed in the [third-party notes](docs/third_party.md).
