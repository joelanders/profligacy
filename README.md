# Profligacy

This is a low-level emulation of the hardware in the Korg Prophecy.
* I'm not affiliated with or endorsed by Korg or anyone else.

You bring your own ROM dumps of the original firmware (2 chips), and this thing runs it.

Link to a demo on Youtube:

<a href="https://www.youtube.com/watch?v=TnSvMZZmUsw"><img width="800" alt="youtube" src="https://i3.ytimg.com/vi/TnSvMZZmUsw/maxresdefault.jpg" /></a>

Probing the signals between chips:
<img width="800" alt="in-situ" src="https://github.com/user-attachments/assets/7412f9e5-cb1f-4e83-b6c1-228d2ad26698" />

Custom PCBs for driving the DSP chip:
<img width="800" alt="standalone" src="https://github.com/user-attachments/assets/ebbb2abe-6e05-4805-b692-a29e6d012b30" />


I spent some months probing the NEC V55PI, Hitachi H8/3003, and (3x) TI TMS57002 chips. I got all the inter-chip UART and DSP host interface signals (that I observed) matching in time and content exactly.

For example, the end-to-end signals are like: MIDI -> UART -> DSP host interface -> digital audio.

Demonstrating accuracy of the digital audio is a more complicated story because of the free-running oscillators. I had to do things piece by piece: render some long sustaining oscillator waveforms through the emulator and hardware, line them up by a phase offset. They still won't be sample exact, but the hardware-to-hardware error is consistent with the hardware-to-emulator error.

DSP2 and DSP3 were easier: I could record the inputs and outputs of the hardware chips (4 channels in and 4 channels out), play back the inputs through my emulated chips, and ensure that the outputs matched.

Additionally I could run the original firmware's DSP programs on a standalone DSP board, which let me control the phase of the oscillators. I don't know if this is an easier claim to believe than the in situ logic probing. In reality, I was coming at this from a lot of directions, and eventually I fixed all the discrepancies.

I'm not modelling the post-DAC analog parts at all because the service manual says the frequency response is supposed to be flat to within 1 dB across the audible band. (Annoyingly, I found my hardware unit *isn't* flat, so I might have to replace some 30-y.o. capacitors or something. I'll let you know if it turns out to be the magic analog warmth.)


## Downloads, Firmware, and Installation

First rule of emulation development is that I can't help you get the firmware. This project is for people who own the original hardware and firmware already.

On first launch a folder picker opens. Point it at a directory containing `korgprop/ic12_v17.bin` and `korgprop/ic22_v17.bin` *or* `korgprop.zip` containing those two bin files.

### SysEx files

The **SysEx** button (top right), the **SYSEX** menu in the program browser, or a right-click on a program exports or imports `.syx` files in the Prophecy's own dump formats: the edit buffer, one program, Bank A or B, all programs, one or all arpeggio patterns, the global settings, or all data. Files from a real Prophecy load the same way. A single program, bank or pattern can be loaded into a different slot, and an imported global dump keeps the synth's MIDI channel and SysEx settings.

Transfers run at real MIDI speed, so a bank takes about 13 seconds and all data about 26. Imported programs, patterns and globals go into the synth's memory, which the standalone app and every project share; a DAW project itself only stores the current edit buffer.


## Technical stuff

The main chips are an NEC V55PI, a Hitachi H8/3003, and three TI TMS57002s. The H8 was already in MAME. The V55 was not (though the related V20 and V30 were), and even finding a TRM was a bit difficult. I could only find some copies in Japanese at first ([here](https://www.renesas.com/ja/document/mah/v55pitm) and [here](https://www.renesas.com/ja/document/mah/v55pitm-0)), which I couldn't read at all, but which was no problem for my LLM agents. Some months in, a fellow dev told me they had found [an English copy](https://archive.org/details/v55pi_manual) (thanks, Giulio).

I paid someone to trace the schematics into KiCad (thanks, Houston).

### V55PI
The V55 handles key/switch presses, the LCD, MIDI, etc. It was fun getting things printed to the emulated LCD for the first time. It talks to the H8 over a bidirectional UART (weirdly 31.25 kbit/s there and 32 kbit/s back).

### H8/3003
The H8 reads things like program/parameter changes and note events over the UART from the V55PI and turns them into control messages for the DSP host interface.
* For example, if you switch the oscillator or effects type, it will toggle the PLOAD pin and send a new Program over the host interface to dsp1 or dsp3 (there is only 1 program for the filter section, so dsp2 only gets PLOADed at boot).
* If you play notes or change parameters, the H8 sends CLOAD messages corresponding to Coefficients that control triggers, pitches, amplitudes, filter settings, EG + LFO timings/shapes, etc.

### TMS57002
The meat of the project was the DSP chip: the TI TMS57002. There was a stub implementation in MAME, and the author of that helpfully sent me the User's Guide (thanks, Olivier), which I have uploaded [here](https://archive.org/details/tms57002).

That PDF is an optical scan and sometimes the OCR was not 100% reliable. In order to verify the accuracy of my emulation, I bought a couple samples of the chip off eBay. And I made a few PCB assemblies to peek and poke at it with a Raspberry Pi Pico through some level shifting chips.

The first DSP programs I poked into this 30+ year-old chip were simple. Exercising all the instructions. Confirming edge cases (sign extension, overflow, rounding, clamping, etc.) Lots of little details like that in a DSP chip since arithmetic is the main job. A lot of that behavior is dependent on mode/status bits.

Eventually it was accurate enough to run the full programs from the original firmware. A program is up to 256 24-bit instructions long. I observed 12 programs going to DSP1 for all the oscillator sets. Just 1 going to DSP2 for the filters. And 2 going to DSP3 for the effects sets. And 1 other program that runs in between programs that zeroes out DMEM and other state as much as possible (not all the registers, annoyingly). I wish I had found that sooner because I had to cobble something less reliable myself during my standalone DSP testing.

The scariest type of problem I ran into was: the observable outputs are bit-exact for a while, but then diverge. Easy to see how this happens: you might do some 24-bit * 32-bit math with a 52-bit accumulator, but then only output the 24 MSBs. If you have some error only in the LSBs of the accumulator, it might only become visible after millions of frames. (If the chip had a debugging interface, you could read back all the internal state after each step and life would be easy.) I wrote a bunch of adversarial programs designed to probe scary behavior like this. Verified they would be sensitive to small errors only after a million or so frames. And then I ran them for longer than that on hardware and the emulator and made sure they stayed in sync past that point.

## Making it fast

Once I had an accurate emulation, I had to make it faster. The original interpreter ran at about realtime on my M2 chip. Basically no headroom, so there were audio dropouts depending on your buffer size. The 3 DSP chips were taking the bulk of the time, so I added a dynamic recompilation / JIT mode to the DSP core.

It uses about half a core on my Apple M2 chip, and 80% on my intel iMac last time I checked. Probably room to improve.

The DSPs can also run on a second core. One worker thread owns all three DSPs and the sound mixing, while the V55 and H8 keep running on the main emulation thread. Commands to the DSPs are queued in their original order, and anything that reads DSP state waits for the queue to drain, so the output is bit-identical either way. That renders about a third faster, which was enough for my Intel iMac to go from falling behind in real time to playing cleanly. It's on by default on macOS. On Windows and Linux it starts off, because it hasn't been tried in real time there yet; you can turn it on under Settings → Multi-core DSP. `PROPHECY_MULTICORE_DSP=0` or `1` overrides the setting for troubleshooting.

## Making it pretty

The original panel is quite button-driven. It's a bit nicer in the real hardware when you can use two hands at once, but pecking around with a mouse isn't fun. I started out with a very auto-generated sysex editor kind of UI with hundreds of sliders for all of the exposed parameters. I got sucked into improving this somewhat.

## Supported systems

I can test macOS on ARM and Intel processors (currently not building a release for macOS/x64; let me know if you want it). A couple alpha testers have it running on Windows/x64.

Linux/x64 has an experimental download (VST3 and Standalone, built on Ubuntu 22.04) and builds from source. Tested on Ubuntu 25.10 with gcc 15, and by [@eufex](https://github.com/joelanders/profligacy/issues/23) on Debian 12 with gcc 12 (VST3 in Ardour, REAPER, Bespoke Synth and Carla):

```sh
sudo apt install build-essential cmake git python3 python3-numpy pkg-config \
  libsdl2-dev libsdl2-ttf-dev libpulse-dev libx11-dev libxext-dev libxi-dev \
  libxinerama-dev libxrandr-dev libxcursor-dev libxcomposite-dev \
  libfontconfig1-dev libfreetype-dev libasound2-dev libgl-dev \
  libgtk-3-dev libwebkit2gtk-4.1-dev
git clone --recursive https://github.com/joelanders/profligacy && cd profligacy
scripts/build_mame_core.sh --regen
cmake -S . -B build && cmake --build build -j"$(nproc)"
```

The VST3 is copied to `~/.vst3` after the build (pass `-DPROPHECY_COPY_PLUGIN_AFTER_BUILD=OFF` to skip that).

Linux build notes:

- The MAME build needs about 2 GB of RAM per job, so `build_mame_core.sh` picks one job per 2 GB on Linux; override with `JOBS=n`. If a compile was killed for running out of memory (`Killed signal terminated program cc1plus`), it can leave an empty `.o` that `make` considers up to date and the link fails later with undefined references. Delete `extern/mame/build/linux_gcc` and rerun with `--regen`.
- With gcc 12 (e.g. Debian 12), some MAME warnings are errors; build with `NOWERROR=1 scripts/build_mame_core.sh --regen`.
- The binary links the system's SDL2, SDL2_ttf, PulseAudio, ALSA, X11, fontconfig and FreeType, so run it on the distribution it was built on, or a newer one. GTK 3 and WebKitGTK are not linked: JUCE loads them at runtime for the editor, by the unversioned library names that `libgtk-3-dev` and `libwebkit2gtk-4.1-dev` install. Without them the plugin still loads, but its editor is blank.

## License

Profligacy's own source is distributed under the GNU Affero General Public License, version 3 only. See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the full license and dependency notices.
