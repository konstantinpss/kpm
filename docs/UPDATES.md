# Обновление через Mainsail · Mainsail updates

[Удаление](../UNINSTALL_RU.md) · [Uninstall](../UNINSTALL.md) · [Moonraker configuration](https://moonraker.readthedocs.io/en/latest/configuration/#update_manager-extension_name)

## Русский

Сначала отправь исходники на GitHub. Для закрытого репозитория процесс Moonraker должен уметь читать Git без интерактивного входа. Не вставляй токены в URL или moonraker.conf. Если доступа нет, используй установку из ZIP. Команды рассчитаны на обычного пользователя Klipper, Python 3.10+, Bash, папки ~/klipper, ~/printer_data и ~/mainsail.

1. Заверши печать и фильтрацию, выключи нагрев и дождись остывания. Сохрани профиль и всю конфигурацию. Оставь старый каталог ~/KPM на месте. Если ~/KPM-git уже существует, проверь его origin и состояние вместо повторного клонирования.

```bash
cp -a ~/printer_data/config "$HOME/config-before-kpm-$(date +%Y%m%d-%H%M%S)"
git clone https://github.com/konstantinpss/kpm.git ~/KPM-git
cd ~/KPM-git
git remote -v
git status --short
UPDATE_KPM=1 bash install.sh --link --dry-run
```

2. Проверь план. Для перехода с прежней установки выполни следующую команду. Если установка первая, используй `bash install.sh --link` и настрой принтер по README_RU.md до перезапуска.

```bash
UPDATE_KPM=1 bash install.sh --link
```

Модуль, точка входа, HTML и пример макросов теперь ссылаются на файлы клона. Не перемещай каталог. Установщик проверяет контрольные суммы прежних копий. Если он сообщает об изменённом файле, сравни его с исходником и сохрани свои изменения. Не удаляй неизвестные файлы вслепую. Если Mainsail расположен в другом месте, задай MAINSAIL_ROOT с абсолютным путём до запуска. KPM_NAV=0 пропускает добавление пункта меню.

3. В moonraker.conf должен быть один общий [update_manager]. Добавь один раз содержимое [moonraker-kpm.conf.example](../moonraker-kpm.conf.example). Для своего форка замени origin, для другого пути измени path. Пример использует ветку main и канал dev. Это обновления из ветки, включая коммиты между релизами. Если нужны только вручную проверенные версии, оставь установку из ZIP.

4. После проверки конфигурации перезапусти службы на остывшем принтере.

```bash
sudo systemctl restart klipper
sudo systemctl restart moonraker
```

Проверь Ready и KPM_CHECK. Открой раздел обновлений Mainsail и обнови список. Кнопка KPM обновляет клон и перезапускает Klipper. Сам установщик при этом не вызывается. Прочитай CHANGELOG перед обновлением. При изменении состава ссылок или потере страницы после обновления Mainsail повтори установку с --link и обнови страницу через Ctrl+F5. Если прежний клон повреждён, сначала восстанови его в том же каталоге. При ручном обновлении чистого клона используй `git pull --ff-only`, затем проверку и перезапуск Klipper.

## English

Use a clean main branch clone in ~/KPM-git. A private remote requires noninteractive read access for the Moonraker user. Never put tokens in configuration or remote URLs. Use the ZIP mode if remote access is unavailable.

Follow the commands above while idle and cool. Use UPDATE_KPM=1 for migration from a previous installation. The dry run only prints changes. Unknown or modified files stop deployment. Set MAINSAIL_ROOT for a nonstandard Mainsail path and KPM_NAV=0 to skip menu registration. The installer backs up changes, creates links and never edits active CFG files.

Keep the checkout in place. Add [the example section](../moonraker-kpm.conf.example) to moonraker.conf once, with an existing [update_manager]. Match the path, origin and primary branch to your clone. The dev channel follows main, including unreleased commits. For manually reviewed releases use standalone ZIPs instead. Restart Klipper and Moonraker when idle, verify Ready and KPM_CHECK, then refresh Mainsail's update list. Moonraker updates the linked checkout and restarts Klipper. It does not execute install.sh. Re-run the linked installation if a Mainsail upgrade removes kpm.html or link targets change.

For a ZIP update use `UPDATE_KPM=1 bash install.sh --dry-run` followed by `UPDATE_KPM=1 bash install.sh` in the new release folder. Remove the KPM update manager section if switching back to copies. Restart Klipper and refresh the browser.
