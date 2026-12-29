# KPM · Klipper Print Manager

Управление подготовкой к печати, измерениями, продувкой и очисткой для принтеров с неподвижным по XY столом.

1. [Установка и обновление, пределы хода, датчики, чертёж и материалы](../SETUP.md)
2. [Пример для Voron 2.4 R2 350 с BTT Eddy, настройка и проверка](../VORON.md)
3. [Прогрев, адаптивная карта, история, фильтры и обслуживание](../AUTOMATION.md)

Для ознакомления откройте kpm.html на компьютере. Подключение к контроллеру для этого не требуется. Макросы и настройки из примера Voron нужно сверить со своей машиной до запуска.

## Проверки и сборка

```bash
python3 -B build_web.py
KPM_WEB_TEST=1 python3 -B test_kpm.py
node tests/ui.cjs
node tests/profile.cjs
node tests/appearance.cjs
node tests/fans.cjs
node tests/setup.cjs
```

На принтере установщик запускает автономные тесты Python. Для сборки HTML и дополнительных тестов панели предназначены исходники web и тесты Node.js. Файлы tests/ANALYSIS_ONLY* использовать только в анализаторе, не печатать.

## Язык и вентиляторы

Выберите Русский или English в шапке. Выбор запоминается в этом браузере. Названия пользовательских профилей и сообщения прошивки могут оставаться на исходном языке.

На странице принтера откройте «Принтер» → «Назначение вентиляторов». Выберите для каждой роли отдельный fan_generic или «Не назначен». Проверьте скорости в разделе «Печать» → «Фильтры и вытяжка» и в профилях материалов. Для запуска управления включите «Управлять вентиляторами» и сохраните. Выбор устройства сам по себе не запускает вентилятор. Команда KPM_CHECK выводит текущие назначения и список устройств.

Назначения привязаны к принтеру и хранятся в kpm.json. Экспортируемый профиль не переносит их на другой принтер. До первого изменения назначений сохраняется прежний поиск по именам Nevermore, Evenmore и Exhaust без учёта регистра. Для совместимости ключ роли Evermore в JSON остался evenmore. Если явно назначенное устройство исчезнет, KPM пропустит его без подмены. После переименования проверьте выбор заново.

## Language and fans

Select English in the header. The browser remembers the choice. Open Printer → Fan assignments on the connected printer. Assign a different fan_generic device to each role or choose Unassigned. Check default speeds under Printing and overrides under Materials, enable Control fans and save. Use −1 to leave speed unchanged, 0 to stop or 1–100 for a percentage. Exhaust uses the chamber target when configured. Never assign hotend or electronics cooling. Hardware assignments stay on the printer, separate from exported profiles. Firmware messages and custom names may remain in their original language.

## Справка

В меню «Справка» доступны мастер первоначальной настройки, описание функций и десять проверок. Мастер запускается вручную. Четыре первых шага обязательны. Пять следующих можно пропустить. На последнем шаге проверьте сводку и перенесите параметры в форму. Для записи на принтер нажмите «Сохранить». Закрытие мастера до переноса отменяет его изменения. Нажатие «Пропустить» восстанавливает исходные значения этого шага с учётом зависимостей включённых функций.

В новой установке KPM предлагает распознанный датчик, метод выравнивания и опорную точку. При повторном запуске используются текущие поля. Кнопка подстановки копирует доступные значения Klipper в черновик шага. Ход XY можно скопировать вручную. Проверьте физическое поле, положение станции и зазоры самостоятельно. Пределы движения и температуры самого Klipper остаются только для чтения. При изменении геометрии включайте очистку в конце отдельно после проверки.

Help contains a bilingual setup wizard, feature guide and ten manual tests. Review the draft, apply to the form and save separately. The wizard never runs printer commands.
