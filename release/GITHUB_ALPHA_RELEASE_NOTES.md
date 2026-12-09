# Profligacy 1.0.0 alpha 9

Profligacy is an independent AU, VST3, and standalone software instrument
compatible with user-supplied Korg Prophecy firmware. It is not affiliated with
or endorsed by Korg.

## Changes in alpha 9

- Added a **Multi-core DSP** option on the new **Settings** page. It runs the
  three sound DSPs on a second CPU core, which gives more headroom against
  dropouts; the sound is bit-identical either way. Offline renders took about a
  third less time on an Apple M2 Pro, and an Intel i7 iMac that used to fall
  behind now plays in real time. It is on by default on macOS and off on
  Windows and Linux, can be switched while playing, and is saved per computer
  rather than in projects. `PROPHECY_MULTICORE_DSP=0` or `=1` forces it off or on for
  troubleshooting.
- The editor window can be resized from the grip in its bottom-right corner.
  Before, hosts such as Ableton Live offered no way to resize it. The size is
  remembered; double-click the grip for the default size.
- Added SysEx file import and export for every Prophecy dump type: the edit
  buffer, one program, Bank A or B, all programs, one or all arpeggio patterns,
  global settings, and all data. Use the **SysEx** button, the **SYSEX** menu in
  the program browser, or right-click a program. Import lists what a file
  contains and what it will replace before anything is sent, and a single
  program, bank, or pattern can go into a different slot. Transfers run at real
  MIDI speed (about 13 seconds for a bank) and can be cancelled. Imported global
  data keeps the synth's MIDI channel and program-select settings.
- Fixed the editor's EG and LFO select parameters, such as Filter 1 Cutoff
  Mod.EG and the oscillator LFO selects. Choosing EG1 used to switch the route
  off, and loaded programs showed the wrong EG or LFO. PE Knob 2 Value now shows
  the knob's value instead of the oscillator type. Fix contributed by dfl.
- Fixed rare extra ticks of the emulated H8 controller's interval timer during
  dense MIDI. Separately, the controller emulation is about 5% faster on Apple
  silicon, with bit-identical output.
- Added an experimental Linux x64 download (VST3 and standalone), built on
  Ubuntu 22.04. Profligacy also builds from source on Linux; see the README.

## Supported systems

- Native Apple Silicon (`arm64`)
- macOS 15.0 or later
- AU, VST3, and standalone formats
- Experimental Windows x64 preview: VST3 and standalone
- Experimental Linux x64 preview: VST3 and standalone, for Ubuntu 22.04,
  Debian 12, or newer

The macOS public alpha is ad-hoc signed. It is not Developer ID signed or
notarized by Apple. The Windows preview is unsigned and may trigger SmartScreen.
The Linux preview is unsigned. Verify the release asset's published SHA-256
before installing any package.

## Firmware

Korg firmware is not distributed with Profligacy. On first launch, use the
built-in folder picker to select a directory containing either:

- `korgprop/ic12_v17.bin` and `korgprop/ic22_v17.bin`; or
- `korgprop.zip`.

The persistent default location is
`~/Library/Application Support/Profligacy/roms` on macOS,
`%APPDATA%\Profligacy\roms` on Windows, and `~/.config/Profligacy/roms` on
Linux. These are per-user locations; no `C:\` path is hardcoded. The LCD character table is a license-clean datasheet
reconstruction compiled into the public MAME dependency; no separate LCD ROM
is required.

## Installation

Copy the supplied bundles to the conventional per-user locations:

- AU: `~/Library/Audio/Plug-Ins/Components/Profligacy.component`
- VST3: `~/Library/Audio/Plug-Ins/VST3/Profligacy.vst3`
- Standalone: a location of your choice, such as `/Applications`

If macOS blocks the checksum-verified download because it is unnotarized, remove
quarantine only from the exact extracted bundle you intend to use, for example:

```sh
xattr -dr com.apple.quarantine /path/to/Profligacy.app
xattr -dr com.apple.quarantine /path/to/Profligacy.component
xattr -dr com.apple.quarantine /path/to/Profligacy.vst3
```

Do not apply recursive `xattr` commands to a broad directory such as
`/Applications` or `~/Library`.

On Windows, copy `Profligacy.vst3` to your VST3 directory and place
`Profligacy.exe` wherever you keep standalone instruments. The Windows build is
an experimental preview and does not include an installer or code signature.

On Linux, copy `Profligacy.vst3` to `~/.vst3` and place the `Profligacy`
standalone program wherever you like. On Ubuntu or Debian, install the
libraries it needs with:

```sh
sudo apt install libsdl2-2.0-0 libsdl2-ttf-2.0-0 libgtk-3-dev libwebkit2gtk-4.1-dev
```

The editor loads GTK 3 and WebKitGTK by the library names that the two `-dev`
packages install; without them Profligacy still plays, but its window is blank.
It also uses PulseAudio, ALSA, X11, fontconfig and FreeType, which come with
most desktop installs.

## Known alpha limitations

- Only one synth engine can be active in a host process. Additional Profligacy
  instances stay inert.
- Let editor changes finish applying before saving a DAW project. Pending
  editor gestures are not part of the saved program.
- Host automation covers the performance controls and factory Program Change;
  deep SysEx program fields are not yet exposed as individual parameters.
- Some unknown or packed SysEx fields are intentionally read-only rather than
  guessed.
- DSP output is hardware-corpus-tested, but physical analog output-stage
  coloration is not yet certified.
- Intel Macs and macOS releases older than 15.0 are unsupported by this alpha.
- Windows x64 and Linux x64 are supplied as unsigned experimental previews;
  macOS arm64 is the primary supported alpha target. The Linux download passes
  the automated tests but has not yet been played with real firmware on Linux.
  If you try it, please tell us how it goes in a GitHub issue.
- Multi-core DSP is off by default on Windows, because it hasn't been tried in
  real time on a Windows PC yet. If you use Windows, please turn it on in
  **Settings** and tell us how it goes in a GitHub issue at
  https://github.com/joelanders/profligacy/issues: your CPU, DAW, and buffer
  size, and whether you hear crackles or dropouts with it on and with it off.
- SysEx import reads `.syx` files only; `.mid` files are not supported yet.
- The native TMS57002 JIT is the default on macOS arm64, Windows x64, and
  Linux x64.
  For troubleshooting, set `PROPHECY_DSP_ENGINE=interpreter` before launch.

## Verification scope

The public source includes a 554-case hardware-derived TMS57002 replay corpus,
self-contained focused tests, ARM64 interpreter/dynarec equivalence gates,
Windows native-JIT telemetry gates, deterministic headless editor/DAW stress
tests with exact board-link grading, host validation, editor tests, and
publication/licensing audits. Historical
underdeclared captures and unavailable research diagnostics are preserved
outside the release denominator; they are not represented as current product
failures.

## Licensing and source

Profligacy's owned source is AGPL-3.0-only. The release includes corresponding
source, pinned JUCE source, the public MAME source/patch recipe, third-party
notices, and checksums. Korg firmware and donor NVRAM are never included.
