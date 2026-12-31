# Обновление через Mainsail · Mainsail updates

[Независимая панель после обновлений Mainsail · Independent panel](WEB.md)

[Удаление](../UNINSTALL_RU.md) · [Uninstall](../UNINSTALL.md) · [Moonraker configuration](https://moonraker.readthedocs.io/en/latest/configuration/#update_manager-extension_name)

## Русский

[KPM на GitHub](https://github.com/konstantinpss/kpm) доступен всем. Для клонирования по HTTPS и получения обновлений через Moonraker не нужны аккаунт GitHub, токен или SSH-ключ. Хосту принтера нужен доступ к GitHub по HTTPS. Если хост работает без интернета, скачайте [архив релиза](https://github.com/konstantinpss/kpm/releases) на компьютере и перенесите его на принтер.

Команды выполняйте на хосте принтера от пользователя Klipper. Для обновлений через Mainsail нужны Git, Bash и Python 3.10 или новее. В примерах используются каталоги `~/klipper`, `~/printer_data` и `~/mainsail`.

### Перед обновлением

Для принтера используйте полный архив релиза или клон. Архив с пометкой GitHub содержит только изменённые файлы для репозитория. Сохраните каталог конфигурации целиком. Если settings_path переопределён, скопируйте также основной файл и все соседние файлы с тем же именем и суффиксами. Экспорт профиля не заменяет эту копию.

После обновления перезапустите Klipper и обновите панель через Ctrl+F5. Сверьте KPM_STATUS с VERSION и проверьте выбранную пластину через [предпросмотр Z](../SETUP.md#plate-check).

### Переход на обновления через Mainsail

1. Завершите печать и фильтрацию, выключите нагрев и дождитесь остывания. Сохраните профиль и всю конфигурацию. Оставьте старый каталог ~/KPM на месте. Если ~/KPM-git уже существует, проверьте его origin и состояние вместо повторного клонирования.

```bash
cp -a ~/printer_data/config "$HOME/config-before-kpm-$(date +%Y%m%d-%H%M%S)"
git clone https://github.com/konstantinpss/kpm.git ~/KPM-git
cd ~/KPM-git
git remote -v
git status --short
UPDATE_KPM=1 bash install.sh --link --dry-run
```

2. Проверьте план. Для перехода с прежней установки выполните следующую команду. Если установка первая, используйте `bash install.sh --link` и настройте принтер по README_RU.md до перезапуска.

```bash
UPDATE_KPM=1 bash install.sh --link
```

Модуль, точка входа, HTML и пример макросов теперь ссылаются на файлы клона. Не перемещайте каталог. Установщик проверяет контрольные суммы прежних копий. Если он сообщает об изменённом файле, сравните его с исходником и сохраните свои изменения. Не удаляйте неизвестные файлы вслепую. Если Mainsail расположен в другом месте, задайте MAINSAIL_ROOT с абсолютным путём до запуска. KPM_NAV=0 пропускает добавление пункта меню.

3. В moonraker.conf должен быть один общий [update_manager]. Добавьте один раз содержимое [moonraker-kpm.conf.example](../moonraker-kpm.conf.example). Для своего форка замените origin, для другого пути измените path. Пример использует ветку main и канал dev. Это обновления из ветки, включая коммиты между релизами. Если нужны только вручную проверенные версии, оставьте установку из ZIP.

4. После проверки конфигурации перезапустите службы на остывшем принтере.

```bash
sudo systemctl restart klipper
sudo systemctl restart moonraker
```

Проверьте Ready и KPM_CHECK. Откройте раздел обновлений Mainsail и обновите список. Кнопка KPM обновляет клон и перезапускает Klipper. Сам установщик при этом не вызывается. Прочитайте CHANGELOG перед обновлением. При изменении состава ссылок или потере страницы без отдельного маршрута Nginx повторите установку с --link и обновите страницу через Ctrl+F5. Если прежний клон повреждён, сначала восстановите его в том же каталоге. При ручном обновлении чистого клона используйте `git pull --ff-only`, затем проверку и перезапуск Klipper.

### Обновление из ZIP

На остывшем принтере после резервного копирования распакуйте новый архив в отдельный каталог. В этом каталоге выполните `UPDATE_KPM=1 bash install.sh --dry-run`. Проверьте план и выполните `UPDATE_KPM=1 bash install.sh`. При переходе с символьных ссылок на копии уберите секцию `[update_manager kpm]` из `moonraker.conf` и перезапустите Moonraker. Перезапустите Klipper и обновите страницу панели.

## English

Install from a clone or a full release archive. A GitHub-only patch archive is incomplete. Back up the entire configuration, including a custom settings_path and its companion files. After updating, restart Klipper, hard-refresh the panel, compare KPM_STATUS with VERSION and verify the installed plate using KPM_Z_PREVIEW with BED.

[KPM is public on GitHub](https://github.com/konstantinpss/kpm). Cloning over HTTPS and fetching updates through Moonraker require no GitHub account, token or SSH key. The printer host needs HTTPS access to GitHub. For an offline host, download a [release ZIP](https://github.com/konstantinpss/kpm/releases) on another computer and transfer it to the printer.

Run the commands above on the printer host as the Klipper user. Mainsail updates require Git, Bash and Python 3.10 or later. Use a clean clone of the `main` branch in `~/KPM-git`.

Follow the commands above while idle and cool. Use UPDATE_KPM=1 for migration from a previous installation. The dry run only prints changes. Unknown or modified files stop deployment. Set MAINSAIL_ROOT for a nonstandard Mainsail path and KPM_NAV=0 to skip menu registration. The installer backs up changes, creates links and never edits active CFG files.

Keep the checkout in place. Add [the example section](../moonraker-kpm.conf.example) to moonraker.conf once, with an existing [update_manager]. Match the path, origin and primary branch to your clone. The dev channel follows main, including unreleased commits. For manually reviewed releases use standalone ZIPs instead. Restart Klipper and Moonraker when idle, verify Ready and KPM_CHECK, then refresh Mainsail's update list. Moonraker updates the linked checkout and restarts Klipper. It does not execute install.sh. Re-run the linked installation if link targets change or Mainsail removes kpm.html without a separate nginx route.

For a ZIP update use `UPDATE_KPM=1 bash install.sh --dry-run` followed by `UPDATE_KPM=1 bash install.sh` in the new release folder. Remove the KPM update manager section if switching back to copies. Restart Klipper and refresh the browser.
