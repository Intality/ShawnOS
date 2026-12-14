# Developing ShawnOS

[Home](../README.md) · [Getting started](getting-started.md) · [Release process](release.md)

Build and test from Ubuntu or another Linux development environment. The current
VM checkout is `/home/shawn/ShawnOS`, opened in Ubuntu's VS Code. Keep edits and
commands visible there while working on that checkout.

## Build

Install the [prerequisites](../README.md#build-in-ubuntu), then run these commands
from the project directory.

```sh
make check-tools
make TOOLCHAIN=llvm
```

The output is `build/myos-x86_64.iso`. To use a GCC cross compiler, run
`make TOOLCHAIN=gnu TOOLCHAIN_PREFIX=x86_64-elf-` instead.

## Run and debug

```sh
make run TOOLCHAIN=llvm
```

The default display is GTK. `QEMU_DISPLAY=sdl make run TOOLCHAIN=llvm` selects
SDL. To start QEMU paused for a debugger on port 1234, use the following command.

```sh
make debug TOOLCHAIN=llvm
```

Real debugging sessions and hardware configurations need their own verification.

## Input diagnostics

Click inside QEMU and use **View → Grab Input** or Ctrl+Alt+G to toggle capture.
The tested Ubuntu Wayland setup delivered mouse movement through GTK. SDL over
X11 delivered clicks with missing motion on that setup.

The X11 SDL fallback is available for investigating host input problems.

```sh
make run-mouse TOOLCHAIN=llvm
```

This needs an X11 or XWayland display and a QEMU build with SDL support.
Normal runs and this fallback save diagnostics in `build/run-serial.log`.

| Serial message | Meaning |
|---|---|
| `mouse ready` | The PS/2 device initialized |
| `mouse movement received` | Movement reached the desktop |
| `mouse click received` | A click reached the desktop |

Automated QEMU input tests send events to the virtual hardware. Physical host
capture needs a separate live check. Select PS/2 input for ShawnOS test VMs.

## Tests

| Command | Coverage |
|---|---|
| `make smoke TOOLCHAIN=llvm` | Boot, allocator self-test, and advancing timer |
| `make test-host` | Native unit tests |
| `make test-host-sanitized` | AddressSanitizer and UndefinedBehaviorSanitizer |
| `make test-evidence` | Failed-rerun report cleanup, using isolated fixtures without VMs |
| `make desktop-test TOOLCHAIN=llvm` | Mouse, keyboard, apps, windows, and visible system readings |
| `make cpu-test TOOLCHAIN=llvm` | CPU-vendor and firmware-reporting matrix |
| `make memory-test TOOLCHAIN=llvm` | Usable-memory allocation and recovery |
| `make panic-test TOOLCHAIN=llvm` | CPU exceptions and panic handling |
| `make timer-test TOOLCHAIN=llvm` | Interrupt routing, repeated boot, and idle progress |
| `make test TOOLCHAIN=llvm` | All suites above |

The desktop checks save framebuffer images, serial output, and `result.json`
under `build/desktop-test/`. GitHub Actions runs the suites and retains evidence.
Inspect the command's exit status and logs when diagnosing a failure.

Desktop and panic tests remove the previous `result.json` before setup. A failed
attempt leaves its diagnostics without a passed summary. A successful run writes
a new summary after cleanup; panic case entries include the tested ISO's SHA-256.
The desktop and panic Makefile targets run the evidence regression checks too.

The smoke test normally allows 60 seconds for boot. A slower host can use
`MYOS_SMOKE_TIMEOUT=120 make smoke TOOLCHAIN=llvm`.

### Smaller display

```sh
make iso TOOLCHAIN=llvm ISO=build/myos-640.iso LIMINE_CONFIG=tests/limine-640.conf
python3 scripts/desktop-test.py build/myos-640.iso --expect-size 640x480 --memory 128M --output-dir build/desktop-test-640
```

### Memory coverage

The low-memory desktop check uses one CPU and 64 MB of assigned guest RAM.
Detected and free RAM account for reservations and system use.

```sh
python3 scripts/desktop-test.py build/myos-640.iso --expect-size 640x480 --memory 64M --output-dir build/memory-test-64
python3 scripts/desktop-test.py build/myos-x86_64.iso --memory 1536M --output-dir build/memory-test-gb
python3 scripts/desktop-test.py build/myos-x86_64.iso --memory 4096M --output-dir build/memory-test-4096
```

For the full capacity matrix, use the following commands.

```sh
python3 scripts/memory-test.py --memory 64 1024 4096 8192 16384
python3 scripts/memory-test.py --memory 64 1023 1024 1025 16384 --resolution 640x480 --output-dir build/memory-tests-640
```

The harness builds an isolated ISO with `selftest=memory`, exhausts available
frames, and checks recovery of the original free count. High-memory boots also
write and read pages above 4 GB and at the top of usable RAM. The harness uses
on-demand host memory backing with a 1.5 GB resident-memory limit. A 16 GB guest
test therefore does not fill 16 GB of host RAM. Reading and writing every RAM
byte would require an additional test.

Results are saved in fresh folders under `build/memory-tests/`. Native tests also
cover simulated 32 GB RAM and sparse high addresses. Physical machines and VM
sizes need their own boot and capacity checks.

### CPU and exception diagnostics

`make cpu-test` runs cache regression tests before booting the CPU matrix. To run
only those quick checks, use `python3 tests/test_cpu_resume.py`.

The matrix uses one CPU, 64 MB, and 1024×768. Its optional `--resume` flag reuses
passed results only when the ISO, CPU, speed, label, firmware settings, and VM
settings match. Missing or invalid per-case reports rerun that case. A malformed
aggregate report or a different ISO stops with a clear error.

The [VirtualBox CPU lab](virtualbox-cpu-tests.md) tests simulated frequency reports
against the same ISO. The [CPU support guide](cpu-support.md) explains the source
labels and tested configurations.

Panic tests create isolated ISOs under `build/panic-tests/`. They verify invalid
opcode, divide error, page fault, and double fault, including exception details,
emergency stack use, panic pixels, and a halted CPU. An expected panic is a test
success. Use the normal ISO when trying the desktop.

Timer tests cover APIC and legacy delivery, uptime and idle-wake progress,
keyboard input, repeated fresh boots, a CPU without a TSC, and spurious interrupt
return. For more repetitions, run
`python3 scripts/timer-test.py --boot-repeats 15`. Add `--trace-interrupts` when
investigating a failure to retain interrupt traces.

## Source-code tour

| File | Responsibility |
|---|---|
| `kernel/src/boot.cpp` | Boot requests, memory validation, and the kernel entry point |
| `kernel/src/desktop.cpp` | Desktop, apps, windows, wallpaper, input loop, and cursor |
| `kernel/src/graphics.cpp` | Bitmap text, clipped drawing, RGB conversion, and framebuffer output |
| `kernel/src/memory.cpp` | Allocation and release of usable 4 KiB physical pages |
| `kernel/src/arch/x86_64/interrupts.cpp` | Descriptor tables, exception stacks, interrupt routing, and timer |
| `kernel/src/arch/x86_64/interrupts.S` | Register preservation and interrupt entry and return |
| `kernel/src/arch/x86_64/ps2.cpp` | PS/2 controller setup and bounded input polling |
| `kernel/src/input_decoder.cpp` | Keyboard scan codes and mouse packet decoding |
| `kernel/src/panic.cpp` | Fatal-error output to serial and the framebuffer |
| `kernel/src/serial.cpp` | COM1 logging |
| `kernel/src/arch/x86_64/cpu.S` | Port I/O and fatal halt routines |
| `kernel/src/lib/memory.cpp` | Memory routines emitted by the compiler |
| `kernel/src/lib/abi.cpp` | C++ runtime hooks needed by the kernel |
| `kernel/linker/x86_64.ld` | Kernel placement and retained boot request sections |

The kernel uses freestanding C++20 with a small amount of assembly. Its own
memory routines support the compiler-generated code. The desktop uses fixed
backing buffers, and the frame allocator supplies physical pages. A kernel heap
and protected user processes are planned work.

For initialization, memory ownership, exception handling, and platform limits,
read the [architecture guide](architecture.md).

## Contributions and releases

Work on a small branch from `main`, keep changes focused, and open a pull request
after testing. Review before merging and keep `main` bootable. The repository
includes a [PR template](../.github/pull_request_template.md),
[CI workflow](../.github/workflows/ci.yml), and [changelog](../CHANGELOG.md).

Follow the [release process](release.md) when publishing a versioned ISO.
