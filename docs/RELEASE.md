# Сборка и релизы · Builds and releases

Базовые команды запускаются в корне проекта на Linux от обычного пользователя.

```bash
bash scripts/check.sh
python3 scripts/package.py
```

Сборка проверяет Python, панель и тестовую установку. Пакет для принтера и файл SHA-256 находятся в dist/. При публикации новой версии согласуйте VERSION, kpm/__init__.py, kpm/manager.py, web/app.js, web/en.json, тесты и CHANGELOG.md. Пересоберите HTML и отправьте изменения в main.

### Публикация через браузер

Откройте [Actions → KPM](https://github.com/konstantinpss/kpm/actions/workflows/kpm.yml). Выберите **Run workflow**, ветку **main**, отметьте **Опубликовать бета-релиз** и нажмите **Run workflow**. Без отметки запускается только проверка и сборка. Версия берётся из VERSION. GitHub создаёт тег на проверенном коммите и публикует предварительный выпуск с архивом и SHA-256. Используется встроенный GITHUB_TOKEN. Личный токен не нужен. Если тег уже указывает на другой коммит, увеличьте версию. Повторный запуск для опубликованной версии на том же коммите пропускает публикацию.

При загрузке через браузер распакуйте архив и перенесите содержимое корня проекта с сохранением каталогов. Проверьте наличие [kpm.yml](https://github.com/konstantinpss/kpm/blob/main/.github/workflows/kpm.yml) в .github/workflows. Обновляйте его, только если он изменился. Если папка не видна, используйте редактор файла на GitHub. Дождитесь успешной проверки main перед публикацией.

### Публикация через Git

В Actions → KPM дождитесь успешной проверки main. Откройте артефакт KPM и проверьте снимки обеих локализаций. Для выпуска бета-версии создайте тег на проверенном коммите. Команды читают номер из файла `VERSION`. Если такой тег уже есть, не перезаписывайте его.

```bash
version=$(cat VERSION)
git tag -a "v$version" -m "KPM $version beta" && git push origin "v$version"
```

Тег вида v* включает публикацию GitHub prerelease после успешных тестов и сверки VERSION. Не создавайте этот же релиз вручную. Для работы нужны разрешённые GitHub Actions и право contents: write для задания release. После публикации проверьте архив и контрольную сумму на [странице релизов KPM](https://github.com/konstantinpss/kpm/releases). Пользователи могут скачать их без входа в GitHub.

## English

Open [Actions → KPM](https://github.com/konstantinpss/kpm/actions/workflows/kpm.yml), select **Run workflow**, choose **main**, enable **Publish beta** and run. Leaving the box unchecked only tests and packages. The built-in token creates a VERSION tag on the tested commit. A conflicting tag stops publication and an existing release is left intact. Extract the archive before uploading. Preserve the directory structure and check that .github/workflows/kpm.yml exists and is current.

CI checks Python 3.10 and 3.12 with Node 22 on pushes to main, pull requests, manual runs and version tags. It checks generated HTML, tests an isolated installation, captures the offline UI in Chromium and builds a ZIP with SHA-256. Inspect the KPM artifact before tagging. Push a matching annotated tag from the tested commit to publish a prerelease. The release job alone requests write permission. Verify the ZIP and checksum on the [KPM releases page](https://github.com/konstantinpss/kpm/releases). Anyone can download these files without signing in to GitHub.

For screenshots on a development machine use a dedicated environment. These dependencies are not needed on the printer.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install playwright==1.51.0
python -m playwright install chromium
python scripts/screenshots.py
```

Find home, geometry and setup screenshots in dist/. Local preview uses demo data only.
