# Removing KPM

Restore the original CANCEL_PRINT without KPM_CANCEL_CAPTURE and KPM_CANCEL_PARK before removing KPM.

Remove [include kpm_menu.cfg] before uninstalling the optional Studio menu. The installer preserves kpm.json.studio* files. Clearing site data also deletes local camera frames and may reset other interfaces on this origin. Export local settings first.

Before removing files, [remove the optional nginx route](docs/WEB.md).

[Русский](UNINSTALL_RU.md) · [Home](README.md)

1. Finish printing and post-filtration. Turn off heaters, let the printer cool and export your profile. Record pending retraction from KPM_STATUS before changing the filament workflow. Removal does not move the extruder.
2. Back up the whole configuration **before editing**. Use the extracted project directory instead of ~/KPM-git for a ZIP install. Set MAINSAIL_ROOT as during installation if customized.

```bash
cp -a ~/printer_data/config "$HOME/config-before-kpm-removal-$(date +%Y%m%d-%H%M%S)"
cd ~/KPM-git
bash uninstall.sh
```

The default command only previews changes. Stop on unknown files or links. Compare them with backups before proceeding.

3. Remove [print_manager] and its options, KPM includes and commands from the active configuration. Restore working PRINT_START and PRINT_END macros, the previous cleaner if required, homing, bed mesh, Z correction, cancel/display macros and slicer settings. Avoid duplicate definitions. Preserve Eddy calibration and the generated SAVE_CONFIG block. Re-slice files calling KPM directly. Do not proceed without working replacements.
4. Remove only [update_manager kpm] or its include from Moonraker. Keep the shared update manager and other integrations. Inspect matches in active files, including macro references.

```bash
grep -rniE 'print_manager|KPM_|update_manager[[:space:]]+kpm|kpm_print|kpm_menu|CLEAN_NOZZLE' \
  --include='*.cfg' --include='*.conf' ~/printer_data/config
```

5. From the project directory confirm removal. Restart Klipper after success. Restart Moonraker only if its configuration changed.

```bash
bash uninstall.sh --apply && sudo systemctl restart klipper
# If moonraker.conf changed:
sudo systemctl restart moonraker
```

The tool backs up changes under ~/kpm-backup-… and removes verified KPM modules or links, kpm.html, the macro example, its installation record and the standard KPM menu item. Check custom navigation entries manually. Printer configs, unrelated menu items, kpm.json, kpm.json.stats, kpm.json.lab, kpm.json.lab.history, kpm.json.sound, print files, source checkout and backups remain. Do not delete the checkout while links are active.

6. Hard-refresh Mainsail. Verify Ready, inspect HELP and test your restored homing, leveling and first layer under supervision. Archive the checkout and retained settings only afterwards. If startup fails, check klippy.log and active includes. To roll back, reinstall the same version in the same mode, restore the saved config and restart services. See changes.json in the backup directory.
