# Changelog

## 0.22.0 · Beta

- Add a live non-contact Eddy warm-up chart, signed Z drift and conditional ETA to Home and Lab.
- Gate preparation on measured range, optional absolute drift and bed temperature. Preserve the existing range check for saved profiles.

## 0.21.0 · Beta

- Add opt-in high parking without wiping, after skipped or successful cleaning and on explicit cancel integration. Include a file preview, configurable lift and five destinations.

## 0.20.0 · Beta

- Add Mechanical history to KPM Lab with per-plate references, drive, Tap and heater trends, a 5 × 5 surface difference view and CSV export.
- Record up to 120 successful preparations when preparation history is enabled. No additional moves, heater commands or automatic corrections.

## 0.19.3 · Beta

- Align both help languages and setup guides with plate selection, local Tap map states, purge passes, station heights and end-of-print Z reset. No changes to machine behavior.

## 0.19.2 · Beta

- Show the planned Tap point before contact, actual local coordinates after probing and the last preparation when idle. Label fallback, preview and configuration separately. No changes to motion or probing.

## 0.19.1 · Beta

- Distinguish missing plate IDs, prohibited Tap and excessive bed targets. Report the selected plate, limit and requested temperature before heating.
- Accept an optional BED parameter in KPM_Z_PREVIEW for the same check without moving or heating.

## 0.19.0 · Beta

- Choose a persistent build plate in Print → Material and first layer using the existing KPM Lab catalog.
- A manual selection takes precedence over slicer PLATE, Studio plate and nozzle overrides. Auto restores the previous behavior.
- Show the calculated Z trim, plate limits and Tap settings. Reject unavailable IDs, stale writes and changes during a job.

## 0.18.0 · Beta

- Add a collapsible home map with current job or analysis preview, object polygons, first-layer outer walls and a labelled bounds fallback.
- Add optional bucket priming before hot wiping, one to three parallel bed passes, and console extrusion estimates under Print.
- Include all planned passes in adaptive scanning and route checks. Existing profiles keep one pass, no pre-prime and no extra console output.

## 0.17.0 · Beta

- Add Studio with opt-in print records, QGL and thermal plots, layer feedback, nozzle and service counters.
- Add supervised bed warm-up reminders, validated soak order, material cleaning rules and G-code preflight.
- Add browser camera capture, Mini12864 menu export, settings snapshots and module visibility.
- Review [setup, limitations and rollback](docs/STUDIO.md) before enabling automation.

## 0.16.2 · Beta

- Unify headings, panel spacing, navigation, controls and save actions across Classic and Mainsail. Keep the Eddy stop accessible while scrolling.
- Hide the main profile bar on independent pages when there are no pending edits. Label unsaved main profile changes explicitly.

## 0.16.1 · Beta

- Restore standard KPM switch styling in Sound Manager and add per-event night permissions. Existing error and Tap retry choices are preserved.

## 0.16.0 · Beta

- Add opt-in sound alerts, 21 configurable events, user rules, a note editor and browser preview.
- Mute any event or tone, schedule quiet hours, stop playback or persist master mute during a print.
- See [Sound setup](docs/SOUND.md).

## 0.15.0 · Beta

- Add KPM Lab with health trends, per-plate mesh references, adaptive refinement and optional probe checks.
- Add supervised thermal measurements, interpolated trim, plate limits, preparation hooks and end recipes.
- Add a browser XY simulator, cooling monitor, optional QUIET_SHUTDOWN handoff and a filtered diagnostic export.
- See [setup and test procedure](docs/LAB.md). Extra motion, heat and shutdown are opt-in.

## 0.14.2 · Beta

- Local Eddy Tap accepts up to 0.010 mm of XY rounding from the planned center. All three contacts must agree with the final XY within 0.001 mm. The adaptive mesh uses the verified position.
- Kept the 0.001 mm checks for Z5, coordinate consistency and fixed Tap. Errors now identify the axis and coordinate values.

## 0.14.1 · Beta

- Added native automatic Eddy Tap drift calibration and retained the manual paper method.
- Added optional pre-wipe, live Z change versus coil temperature, sample count and early completion after three points.
- The default target is 70 °C, limited by max_validation_temp. Review coil and heater settings and supervise the entire series.

## 0.14.0 · Beta

- Added an Eddy-only calibration panel in Russian and English, including manual Z steps, drift monitoring, staged Tap calibration and guarded SAVE_CONFIG.
- Added repeatability plots, browser history, CSV export and comparisons across lift heights and temperatures.
- Added a guarded Klipper command, live capability checks, print locks and a separate Moonraker emergency stop request. Read docs/EDDY.md before use.

## 0.13.2 · Beta

- The first end wipe now follows the final nozzle target by default, including upgrades. A fixed target remains selectable. The independent second target inherits the previous second wipe setting.
- Paired KPM_END clears the live Z offset, including manual adjustments, even when wiping is skipped. Saved trims and XY offsets are preserved.
- Check brush temperature limits before enabling end wiping. KPM skips wiping if the heater is off or a higher target would be required.

## 0.13.1 · Beta

- Added a separate 110–260 °C Eddy Tap target with material overrides and warnings above 180 °C. Check surface compatibility and Z trim before using hot contact.
- Kept the end wipe temperature independent. Existing profiles inherit their previous contact target.

## 0.13.0 · Beta

- Added optional native Cartographer Touch and Beacon Contact. Hardware testing is pending.
- Added a separate off-bed transfer height down to printer Z minimum. Older profiles inherit their safe travel height.
- Both pre-print wipes can use 100% of the first layer target. The previous 210 °C ceiling for wipe one was removed. Review existing high-temperature profiles before printing.
- [Sensor setup and checks](docs/SENSORS.md).

## 0.12.1 · Beta

- Added an independent web panel with an optional exact nginx route. [One-time setup](docs/WEB.md) is required to survive Mainsail directory replacement.
- Added manual beta publication from the main branch in GitHub Actions. Existing tag-based publication remains available.
- Allow lighting settings to be saved after completion, cancellation or error even if PRINT_END was skipped. Keep print pairing and movement logic unchanged.
- Explain lighting locks in the panel. Keep LED tests disabled during print errors.

## 0.12.0 · Beta

- Added optional state lighting with a clickable Mini12864 preview, per-zone caps and an idle-only ten-second test.
- Added manual overrides, quiet shutdown priority and separate lighting settings. Existing installations retain control of the lights until explicitly enabled.

## 0.11.0 · Beta

- Added Git-linked deployment and a Moonraker update manager example.
- Added an installation manifest, dry runs, checks for modified files, backup and removal tools.
- Added bilingual installation and uninstall guides, issue templates, automated tests, screenshot generation and prerelease packaging.
- Retained 0.10.1 print logic. No new calibration or active configuration changes are required for an existing KPM installation.

## 0.10.1

- Moved fan assignments to Printer. Speed settings remain under Printing.

## 0.10.0

- Added the setup wizard, help and step-by-step tests.

## 0.9.0

- Added adjustable adaptive grid limits, scan time estimates and experimental local Eddy Tap.

## 0.8.1

- Added Russian and English UI and assignable fan roles.

## 0.8.0

- Added the printer profile, material catalog and interactive geometry preview.
