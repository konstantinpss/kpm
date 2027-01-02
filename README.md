# KPM · Klipper Print Manager

[![KPM CI](https://github.com/konstantinpss/kpm/actions/workflows/kpm.yml/badge.svg?branch=main)](https://github.com/konstantinpss/kpm/actions/workflows/kpm.yml)
[![Beta](https://img.shields.io/badge/beta-v0.22.0-cf1642)](CHANGELOG.md)
[![License](https://img.shields.io/badge/license-GPL--3.0--only-44546a)](LICENSE)
[![Downloads](https://img.shields.io/github/downloads/konstantinpss/kpm/total?color=237960)](https://github.com/konstantinpss/kpm/releases)

[KPM Studio · setup and testing](docs/STUDIO.md#english-quick-start)

[Русский](README_RU.md) · [Installation](#install) · [Updates](docs/UPDATES.md) · [Uninstall](UNINSTALL.md) · [Beta builds](https://github.com/konstantinpss/kpm/releases) · [KPM Lab](docs/LAB.md#english) · [Sound](docs/SOUND.md#english)

KPM manages print start and end routines in Klipper. Use the Mainsail companion page to configure nozzle cleaning, Z probing and bed meshing, then check your G-code for clearance along the path to the brush.

[Setup and testing (Russian)](SETUP.md) · [Automation (Russian)](AUTOMATION.md) · [Releases for maintainers](docs/RELEASE.md)

### [Mechanical history](docs/LAB.md#english)

Open Mechanical history in KPM Lab. Enable Preparation history to record data. Choose a plate and a known good run, then select Set selected run as reference. Compare motors, mesh and heating under similar thermal conditions. The report does not tune the printer.

[High parking and optional CANCEL_PRINT integration](docs/PARKING.md#english)

### Installed plate

Open Print → Material and first layer → Plate library. Enter the ID, name, bed limit, Tap permission, Eddy contact temperature and Z trim for each plate. Save KPM Lab. Return to Print, select the installed plate and confirm. Auto restores selection by file, Studio and default profile.

The manual selection persists in kpm.json.lab and overrides file PLATE, Studio selection and nozzle trim. With Tap, plate trim replaces the material, range or base trim. The optional KPM Lab thermal curve still applies. No Z trim is applied without Tap. Return to Auto before deleting or changing the selected plate ID.

Run `KPM_Z_PREVIEW EXTRUDER=240 BED=90 MATERIAL=PETG` with your own targets to check the selected ID and Z trim without heating or motion. Include BED to check the plate limit. In Auto, the first available source wins in this order — PLATE, Studio, Lab default. In Auto only, a Studio nozzle with Replace Z enabled overrides the final trim, including the thermal curve.

### Print map and priming

Open **Home → Show map**. Visibility is saved in this browser. Toggle layers in the legend, zoom with the wheel or buttons and drag to pan. An active print takes priority over a G-code analysis preview. The browser reads up to 4 MiB from the start of the active file via Moonraker. Object polygons may simplify the shape. First-layer outer walls or labelled bounds are shown when available. This display does not control motion.

For local Eddy Tap, enable Tap, adaptive mesh and job center Tap. Start a verified file with the part off center. The job center uses the bounds of all layers, excluding KPM’s purge line. A configured or preview point is only an estimate. During preparation, compare the planned point with the actual local contact reported by `KPM: Tap XY actual`. A standard point fallback means KPM could not use local probing. When idle, the last successful preparation can remain visible until a preview or an edit replaces it.

In **Print**, select a bed line. Optional bucket pre-priming (0–20 mm, 0 disables) follows retract recovery and requires hot wiping. Verify the bucket height and brush route first. Bucket-only mode uses its own extrusion once. Select 1 to disable repeats or 2–3 for parallel passes in alternating directions. KPM skips the set and pre-prime if space is insufficient. Optional console estimates show commanded filament and M221. Check actual filament motion visually.

**Try it offline** · Save [kpm.html](https://raw.githubusercontent.com/konstantinpss/kpm/main/kpm.html) to your computer, open it in a browser and select **Help → Start setup**. You can explore the panel without a Moonraker connection.

![KPM dashboard with nozzle temperatures and print stages](screenshots/home-en.png)

| [Station geometry](screenshots/geometry-en.png) | [Setup wizard](screenshots/help-en.png) |
| --- | --- |
| ![Station geometry](screenshots/geometry-en.png) | ![Setup wizard](screenshots/help-en.png) |

*The diagram uses sample dimensions. Measure your own toolhead and check the route before moving the printer.*

**Beta software for rectangular printers with a bed fixed in XY.** The reference machine is a Voron 2.4 R2 350 with BTT Eddy. A reachable brush and purge bucket are required. The supplied coordinates are examples. Moving beds, deltas and rotary machines are outside the supported geometry.

| Stage | What KPM does |
|---|---|
| Preparation | Warm-up, optional thermal stability check, homing and QGL or Z Tilt, double wipe, optional Eddy Tap, full or adaptive mesh |
| Printing | Material profiles, temperature-based Z trim for Tap, optional purge line and assignable filters |
| End | Retract, lift, check the cleaning path against G-code, optionally wipe at two temperatures and restore fan speeds |
| Inspection | Local G-code analysis, toolhead and beam diagram, setup wizard, measurement history and CSV export |

[Independent web panel and nginx setup](docs/WEB.md)

## Smart warm-up

In KPM Lab → Health, enable Eddy measurements after leveling and save Lab settings. The chart shows local Z relative to the first reading. Sensor drift also affects the result. The estimate assumes Z stays flat. Preparation resumes only after a full window of actual measurements passes.

## Install

1. Confirm standard homing, heaters, probe and leveling already work. Back up the entire printer configuration and slicer profile. Wait for the printer to be idle and cool. Use the normal Klipper account, without sudo.
2. Use a clean Git clone for Mainsail updates.

```bash
git clone https://github.com/konstantinpss/kpm.git ~/KPM-git
cd ~/KPM-git
bash install.sh --link --dry-run
bash install.sh --link
```

For an existing copy installation, use [migration instructions](docs/UPDATES.md). For a standalone ZIP, download the KPM archive from [Releases](https://github.com/konstantinpss/kpm/releases), extract it and run `bash install.sh` inside the extracted folder. Python 3.10+ and Bash are sufficient on the host. See [custom paths and backups](docs/UPDATES.md).

3. Before restarting, add `[print_manager]` above the generated SAVE_CONFIG block in printer.cfg. Replace the old PRINT_START and PRINT_END sections with [kpm_print.cfg](kpm_print.cfg). Keep G32 if needed. Disable competing CLEAN_NOZZLE macros. Do not duplicate sections or keep a second Z correction. Configure the slicer to pass first-layer temperatures. Example for OrcaSlicer:

```gcode
M140 S0
M104 S0
PRINT_START BED={bed_temperature_initial_layer_single} EXTRUDER={first_layer_temperature[initial_extruder]}
```

Call `PRINT_END` before turning off the heaters. A paired KPM end clears the temporary Z offset, including live babystepping, even when cleaning is off. Saved profiles are unchanged. A separate CANCEL_PRINT macro does not automatically invoke KPM_END. The installer does not edit your printer or Moonraker configuration. KPM requires bed_mesh and uses virtual_sdcard for file-based planning. Keep a working native probe configuration. For non-Eddy probes use existing Klipper drivers and leveling commands. Optional contact supports Eddy Tap, Cartographer Touch and Beacon Contact. [Sensor and wipe setup](docs/SENSORS.md). Custom hooks belong in [print_manager] as home_macro, level_macro and mesh_macro.

4. Restart Klipper when idle. Open **KPM → Help → Start setup**, review the actual travel, printable area and station, then save. Follow **Help → Step-by-step tests**. Start with `KPM_CHECK` and `KPM_STATUS`. Use a clear bed and verified homing before any motion. Verify travel height before testing brush contact. Leave end cleaning off until the complete route is verified.

## Eddy calibration

Select Eddy in the printer settings to open the [calibration wizard](docs/EDDY.md#english). Use it to calibrate coil current, height, drift and Tap, or compare repeated measurements. Review plate compatibility and the initial homing procedure before moving.

## End of print

Upgrades keep end wiping enabled or disabled as before. When enabled, the first wipe now follows the final nozzle target by default. Check the brush temperature rating. Disable “First wipe at print temperature” to use the previous fixed value. The independent second target inherits the previous second wipe setting.

Call `PRINT_END` before `M104 S0` or `TURN_OFF_HEATERS`. KPM skips wiping if heating is off or a target would have to increase. A paired end clears the temporary Z offset including manual adjustments even without wiping. Saved trim stays intact. Verify `gcode homing` shows `Z:0.000000` with `GET_POSITION`.

## Lighting

Lighting is disabled by default. Open **Lighting → Devices**. For a three-pixel `btt_mini12864`, the suggested screen, upper-left and lower-right encoder indices are 3, 1 and 2. Verify the order on your hardware and set brightness caps. The nozzle and chamber are initially unassigned. Only assign PWM `lights` if it is wired to chamber lighting.

In **Scenes**, select a state and click the screen or either encoder segment to edit that zone. The temperature slider only changes the preview. Individual steps inherit Heating or Preparation unless you uncheck Inherit. Enable lighting, save and run the ten-second test on an idle printer. Klipper readings show reported colors. The LCD text is illustrative. Opening the HTML file locally saves only to browser storage.

Manual colors last until the next major state. Use `KPM_LIGHTING_SUSPEND` to pause control, `KPM_LIGHTING_OFF` to darken assigned zones and `KPM_LIGHTING_RESUME` to resume automation. A nonzero `QUIET_SHUTDOWN.mode` takes priority. After cancellation the lights remain under manual control until the next major state or explicit lighting resume. An emergency shutdown may prevent error indication.

Lighting settings are stored alongside the main settings file as `kpm.json.lighting` by default. No print macro changes are required.

## Limits and safety

- An empty or unrecognized file cannot authorize end cleaning. The analyzer is conservative and cannot see loose parts, bed clips, wiring, warped prints or missed steps. Never print the ANALYSIS_ONLY fixtures.
- Calibrate Eddy before enabling Tap. Use a clean nozzle and an explicit bed_mesh zero_reference_position matching KPM. Local Tap is experimental and depends on internal Klipper interfaces. Test the fixed reference first.
- Only assign fan_generic devices for filtration or exhaust. Never assign hotend or electronics cooling.
- Main menu, light and dark themes, English and Russian are included. Some firmware messages remain in their original language.

## Development

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · [Testing and screenshots](docs/RELEASE.md) · [GPL-3.0-only](LICENSE)

[GitHub Actions](https://github.com/konstantinpss/kpm/actions) builds both languages from the same UI and captures Home, Geometry and the setup wizard as PNG files. Download them from a successful KPM workflow artifact or a tagged prerelease.
