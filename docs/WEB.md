# Независимая веб-панель KPM · Independent KPM web panel

## Русский

Страница остаётся по адресу `/kpm.html` на том же сервере и порту. Сохраняются доступ к Moonraker и пункт навигации. Установщик размещает страницу в `~/kpm-web/kpm.html` и оставляет прежнюю копию или ссылку в Mainsail для совместимости. После включения отдельного маршрута Nginx обращается к файлу в `~/kpm-web`, даже если обновление Mainsail очистило его собственную папку.

### Включение

1. Дождитесь окончания печати и охлаждения. Обновите KPM. Одного обновления через Moonraker для перехода недостаточно. В каталоге установленной версии выполните следующие команды от пользователя Klipper. Для установки из архива перейдите в распакованную папку и уберите `--link`.

```bash
cd ~/KPM-git
UPDATE_KPM=1 bash install.sh --link --dry-run
UPDATE_KPM=1 bash install.sh --link
python3 scripts/kpm_web.py
```

2. Проверьте показанные изменения. Скрипт ожидает файл `/etc/nginx/sites-enabled/mainsail`, один блок server и стандартный root. При другом имени проверьте `ls -l /etc/nginx/sites-enabled/` и добавьте `--site ИМЯ_ФАЙЛА` во все вызовы скрипта. Если каталог Mainsail другой, укажите переменную MAINSAIL_ROOT, как при установке. При нестандартной конфигурации используйте ручной способ ниже.
3. Примените изменения. Скрипт сам вызовет sudo для системных команд. Он проверит Nginx, создаст резервную копию в /etc/nginx, внесёт блок, повторит проверку и перечитает конфигурацию. При ошибке проверки или перезагрузки он попытается восстановить прежний файл.

```bash
python3 scripts/kpm_web.py --apply
curl -fsS http://127.0.0.1/kpm.html | cmp - ~/kpm-web/kpm.html
```

4. При необходимости подставьте адрес и порт Mainsail. Если cmp завершился без сообщений и ошибок, содержимое совпадает. После обновления Python-модуля перезапустите Klipper один раз, если этого ещё не сделал Moonraker. Обновите страницу через Ctrl+F5. Последующие обновления Git меняют содержимое по ссылке. Для копий из ZIP повторяйте установку при обновлении. Если конфигурация самого Nginx заменена, проверьте маршрут заново.

### Ручная настройка

Для нескольких серверов или нестандартного пути сохраните копию конфигурации и добавьте в нужный блок server следующие строки. Замените /home/pi на фактический домашний каталог. Если доступны HTTP и HTTPS, проверьте оба варианта. Сохраните действующие ограничения доступа, особенно если они заданы только внутри location /. Подключайте маршрут только в доверенной сети.

```nginx
location = /kpm.html {
    alias /home/pi/kpm-web/kpm.html;
    default_type text/html;
    expires -1;
    etag off;
    if_modified_since off;
}
```

Проверьте `sudo nginx -t && sudo systemctl reload nginx`. Для ошибки 403 проверьте права чтения и прохода через каталоги с помощью `namei -l ~/kpm-web/kpm.html`. Не открывайте весь домашний каталог для записи.

### Отключение

Перед удалением KPM удалите маршрут. Если вы добавили его вручную, удалите только этот блок и повторите проверку и перезагрузку Nginx. Для автоматической установки используйте следующие команды.

```bash
python3 scripts/kpm_web.py --remove
python3 scripts/kpm_web.py --remove --apply
```

Для возврата к обычному режиму без удаления KPM проверьте наличие ~/mainsail/kpm.html. При необходимости повторите установку с прежними параметрами. Скрипт удаления самого KPM удаляет обе проверенные страницы и сохраняет пользовательские настройки.

## English

The installer places a separate page in ~/kpm-web and retains the Mainsail fallback. Moonraker does not run the installer. Once after updating, while idle and cool, run the first command block above as the Klipper user. For ZIP installs use the extracted directory and omit --link. Review the diff, then run the second block. The helper uses sudo for system commands, backs up the site, validates nginx before and after the change, reloads it and attempts rollback on failure. Restart Klipper once for Python changes if needed.

The helper expects one server in /etc/nginx/sites-enabled/mainsail. Use --site FILENAME for a different file and set MAINSAIL_ROOT for custom roots. For multiple servers or custom access controls, back up your config and add the nginx block above manually to the appropriate server, adjusting /home/pi and preserving access restrictions. Use a trusted network. Run `sudo nginx -t && sudo systemctl reload nginx`. Verify /kpm.html using the actual host and port. Git updates follow the symlink. ZIP users must reinstall for each update.

Before uninstalling, run the --remove preview and --remove --apply commands above, or remove your manual block and validate and reload nginx. To keep KPM without the route, reinstall the fallback page if missing.
