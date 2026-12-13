# ShawnOS roadmap

[Home](../README.md) · [Changelog](../CHANGELOG.md) · [Published releases](https://github.com/Intality/ShawnOS/releases)

ShawnOS is growing toward a dependable desktop with useful built-in apps.
Future version numbers below are tentative planning targets.

## Completed milestones

| Version | What arrived |
|---|---|
| 0.1 | A C++ kernel, welcome screen, and bootable ISO |
| 0.2 | The desktop, windows, launcher, Terminal, Notes, About, and Appearance |
| 0.3 / 0.3.1 | Memory allocation, timer and idle handling, exception diagnostics, and the VirtualBox compatibility fix |
| 0.4.0 | Readable CPU speed, MB/GB memory display, usable RAM above 4 GB, readable uptime, and simpler About |

The [changelog](../CHANGELOG.md) describes what each release includes.

## Next patch release

The v0.4.1 plan contains three fixes found during code review.

- Keep About uptime from drawing through menus and tooltips. [Issue #9](https://github.com/Intality/ShawnOS/issues/9)
- Check firmware metadata before reusing CPU test results. [Issue #8](https://github.com/Intality/ShawnOS/issues/8)
- Clear old success reports when desktop or panic tests rerun. [Issue #10](https://github.com/Intality/ShawnOS/issues/10)

The linked issues and pull requests show their current status.

## Toward version 1

| Version | Planned work |
|---|---|
| 0.5 | Cleaner fonts, sizing, spacing, and contrast; kernel heap and storage groundwork |
| 0.6 | Disk access, filesystem, persistent Notes and settings, and a basic file browser |
| 0.7 | Window resizing and maximizing, selection, clipboard, undo, and shortcuts |
| 0.8 | Date and time, shutdown and restart, calculator, display and keyboard settings, and a basic System Monitor |
| 0.9 | Recovery boot, diagnostics, compatibility checks, a VM disk image, and release documentation |
| 1.0 | A tested desktop baseline with built-in C++ apps, readable text, and saved documents |

Keep the one-CPU, 64 MB configuration as a regression target as features grow.
Each release will document which configurations were actually tested.

## Longer-term direction

| Version | Proposed focus |
|---|---|
| 1.x | Desktop polish, Windows 7-style window snapping, and the first bundled app running in a protected process |
| 2 | Installable apps, app updates and removal, and Task Manager with per-app readings and End Task |
| 3 | Installation and drivers for supported x86-64 PCs, including USB input, local disks, and basic audio |
| 4 | Networking, clock synchronization, verified system updates, and recovery |
| 5 | A documented app SDK, C++ and Rust examples, and a separate C# runtime project |
| 6 | User accounts, personal settings, Wi-Fi, laptop support, and better display support |
| 7 | A cohesive desktop with refined typography, accessibility, and window interactions |

Protected processes, a program loader, and an app interface provide the foundation
for installable apps. C# needs runtime support, which will be scoped as its own
project when those foundations are ready.
