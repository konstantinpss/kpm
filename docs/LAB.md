# KPM Lab

[English](#english) · [README](../README_RU.md)

## Первое включение

1. Установите Python-модуль и панель одной версии по [инструкции](UPDATES.md). Обновите страницу. При работе через Git проверьте, что загружена версия из обновлённого каталога. Рабочие макросы принтера установщик автоматически не заменяет.
2. Выполните `KPM_CHECK` и `KPM_STATUS`. Сверьте пределы осей, координаты стола, корзины, щётки и габариты головы. Сохраните основную форму отдельно. Новые автоматические операции отключены. Запись карт следует основной настройке истории.
3. Откройте «Анализ», выберите файл, выполните проверку, затем откройте «KPM Lab → Симуляция». Кнопка воспроизведения и ползунок показывают маршрут XY. Цветные зоны показывают деталь, голову и включённую в расчёт балку. Схема иллюстрирует этапы, не воспроизводит каждую команду принтера. Она не доказывает отсутствие столкновений. Для проверки хода на пустом столе используйте предусмотренный в KPM сухой проход.
4. Выполните обычную пробную печать без новых опций. Проверьте разделы «Здоровье», «Карты» и «Диагностика». Первый запуск может не дать всех графиков. Добавляйте по одной функции и проверяйте повторную печать, отмену и отказ датчика на симуляторе.
5. Сохранение лаборатории использует файлы `kpm.json.lab` и `kpm.json.lab.history` рядом с основными настройками. При нестандартном settings_path суффиксы добавляются к нему. Экспорт основной формы эти файлы не включает. В режиме file:// настройки лаборатории хранятся в этом браузере, команды принтеру недоступны.

<a id="mechanics"></a>

## Паспорт механики

1. В настройках включите «Журнал подготовки». Учёт заданий Studio не требуется. После успешного PRINT_START откройте «KPM Lab → Паспорт механики». Старая история без условий замера не переносится. Паспорт использует обычную подготовку без дополнительных движений.
2. Укажите пластину. Для двух покрытий заведите разные ID. Если ID отсутствует, записи разных покрытий могут смешаться. Сначала используется самый ранний сохранённый запуск пластины. После проверки первого слоя выберите удачный запуск и на свободном принтере нажмите «Сделать выбранный запуск эталоном». Подтвердите дату. Это отдельный эталон, независимый от эталона раздела «Карты».
3. Выберите период и запуск. Таблица показывает разницу «выбор минус база». Прочерк означает отсутствие данных или разные условия. Графики строятся по сопоставимым запускам в хронологическом порядке до выбранного включительно. CSV выгружает все записи выбранного периода для пластины, время в UTC.
4. Для сравнения за месяц периодически используйте одну полную карту и штатную точку Tap. Сверяйте температуру камеры и датчика, прогрев, установленное сопло и крепления. Эти факторы могут менять показания даже без износа.

| Показатель | Как читать |
|---|---|
| Z0…Z3 | Первая поправка каждого привода из сообщений выравнивания. Номера соответствуют stepper_z, stepper_z1 и далее. Сверьте разводку перед поиском конкретного угла. Без сообщений значений нет. |
| Tap | Медиана и размах серии при одной температуре касания и совпадении XY с допуском 0,01 мм. Медиана не является поправкой первого слоя. |
| Стол | Перепад и локальный пик по исходной сетке. Цветовая таблица сравнивает 25 отсчётов при совпадении границ, размера сетки и метода. Из разностей вычитается медиана, поэтому общий сдвиг Z убирается. |
| Нагрев | Время от начала ожидания до подтверждения уставки в секундах. Сопло измеряется только при финальном нагреве после карты. Нужен подъём минимум на 10 °C, разница начальных температур не более 5 °C и одинаковые цели соответствующего нагревателя. |

Всегда должны совпадать ID пластины и уставка стола. Для механических измерений также сверяются тип датчика и способ выравнивания. Если три последовательных сопоставимых замера одного привода после назначения эталонного запуска отличаются от него более чем на 0,10 мм в одну сторону, паспорт предлагает проверить прогрев и крепления. Это ориентир для осмотра. Печать продолжается без изменения параметров.

Последние 120 успешных подготовок суммарно по всем пластинам и до 13 отдельных эталонов хранятся в kpm.json.lab.history. Сохранённый эталон остаётся при вытеснении запуска из списка. Отключение журнала останавливает запись, сохраняя данные. Для резервного копирования сохраните файл истории вместе с настройками.

## Здоровье и карта

- На графике приводов видна первая поправка каждого мотора за цикл по сообщениям QGL или Z Tilt. Отклонение свыше 0,1 мм от медианы минимум трёх успешных запусков из последних 20 служит поводом проверить механику. Сравнивайте одинаковые условия выравнивания. Без ожидаемого формата сообщения график останется пустым.
- Разброс Tap, наклоны X и Y, ресурс щётки и фильтров помогают сопоставлять запуски. Наклон зависит от области сетки. Тест подхода делает восемь бесконтактных измерений Eddy. Четыре из них получены в центре после подхода с разных сторон. Разность высот не даёт прямой оценки люфта XY.
- **Интеллектуальный прогрев.** В KPM Lab → Здоровье включите измерения Eddy после выравнивания и сохраните настройки Lab. График показывает изменение Z в одной точке относительно первого замера. На показания влияет и сам датчик. Прогноз предполагает, что Z перестанет меняться. Для продолжения подготовки нужны реальные замеры за полное окно. После обычной выдержки и выравнивания, до очистки и Tap, KPM измеряет обычным Eddy опорную точку с учётом смещения катушки. Пауза между замерами равна пятой части окна, максимум 30 с. На главной странице и в Lab выделено последнее окно. Время указано в минутах и секундах.
- По умолчанию функция выключена. Начните с окна 300 с, размаха 0,005 мм, допуска дрейфа 1 мкм/мин и таймаута 30 мин. При обновлении сохранённого профиля допуск скорости равен 0, проверяется только размах и температура. Скорость рассчитывается линейной регрессией по времени начиная с третьего измерения. Знак показывает направление изменения показаний. При проверке используется модуль скорости. В окно включён замер на левой границе или ближайший перед ней.
- При принятии решения стол должен быть в пределах ±2 °C от цели. Прогноз относится только к этапу проверки Z. Прочерк означает, что оценка недоступна. При таймауте или отключении нагрева запуск прерывается. KPM_SKIP_SOAK пропускает и эту проверку. График хранится до следующей подготовки или перезапуска. Для первого теста используйте пустую пластину и наблюдайте за принтером.
- Хранятся 20 последних карт и отдельные эталоны по ID пластины. Сравнение использует билинейную интерполяцию на пересечении карт. Серые или пустые области не измерены. На графике разности виден и возможный сдвиг нуля. Для предупреждения о локальном возвышении вычитается медиана разностей. Это повод осмотреть поверхность. Загрязнение автоматически не подтверждается.
- При повышенном перепаде последней карты пластины шаг адаптивной сетки сокращается на 35% с ограничениями числа узлов. Проверка выброса обычным Eddy выполняет три замера, затем один повторный скан. Нестабильная точка или повторный выброс прерывают старт. Данные не подменяются. Уплотнение, сигнал об отличии от эталона и проверка выброса используют общий настраиваемый порог.

## Пластины и температурная поправка

Откройте «Печать → Материал и первый слой → База пластин». Для каждой пластины задайте ID, название, предел температуры стола, разрешение Tap, температуру касания Eddy и поправку Z. Сохраните KPM Lab. Вернитесь в «Печать», выберите установленную пластину и подтвердите выбор. В режиме «Авто» выбор снова зависит от файла, Studio и профиля по умолчанию.

Ручной выбор остаётся в kpm.json.lab после перезапуска и имеет приоритет над PLATE из файла, выбором Studio и поправкой сопла. При включённом Tap поправка пластины заменяет поправку материала, диапазона или общую. Температурная кривая KPM Lab применяется дополнительно, если включена. Без Tap поправка Z не применяется. Перед сменой ID или удалением выбранной пластины вернитесь в «Авто».

Можно завести до 12 пластин. Сначала задайте уникальный ID латиницей и предел уставки стола, затем выберите профиль. Отсутствие профиля сохраняет обычное поведение. При запрете Tap отключите его и в основных настройках, иначе запуск будет остановлен. Ограничения относятся к циклу KPM. Прямые команды Klipper и отдельный нагрев ими не ограничиваются.

Для выбора из слайсера перенесите строку вызова из [kpm_print.cfg](../kpm_print.cfg) в существующий PRINT_START. Не дублируйте секцию. Пример с созданным ID PEI

```gcode
PRINT_START BED=90 EXTRUDER=240 PLATE=PEI
```

Проверить расчёт без нагрева можно командой `KPM_Z_PREVIEW EXTRUDER=240 BED=90 PLATE=PEI`. При включённом Tap поправка пластины заменяет поправку материала или диапазона. Без Tap она равна нулю. Параметр BED включает проверку предела стола. [Приоритеты пластины, кривой и сопла Studio](../SETUP.md#plate-check).

1. Для измерений Eddy используйте пустую тестовую пластину, чистое сопло без филамента, проверенную геометрию станции и откалиброванный датчик. Прогрейте стол и дождитесь стабильности. Выполните G28, выравнивание, повторный G28 Z и BED_MESH_CLEAR. Проверьте нулевые смещения. Между точками сохраняйте ту же базу Z.
2. В «Поправке Z» введите через запятую температуры 110–260 °C ниже max_temp хотэнда. Запускайте по одной под наблюдением. Нагрев идёт над корзиной. Выше 180 °C возможно повреждение покрытия. При подтекании, ошибках касания или деформации прервите опыт. Сопло после замера отключается, стол остаётся нагретым.
3. Переносите медианы только одной сопоставимой серии. Это суммарное смещение системы, включая датчик и стол. График показывает точки в порядке строк. Отсортируйте таблицу по температуре. Проверьте знак и первый слой до включения. Таблица общая для всех пластин.
4. KPM добавляет к базовой поправке разность Z при печати и Z при Tap по линейной интерполяции. Итог ограничен ±0,15 мм. Обе температуры должны находиться внутри диапазона. Для печати при 262 °C оставьте кривую выключенной. Сохраните проверенную постоянную поправку или температурные диапазоны.

## Конструктор и завершение

Обязательные стадии идут в фиксированном порядке. Переключатели стадий изменяют основную форму. Выбор вставок сохраняется кнопкой лаборатории. Пять мест принимают существующие макросы KPM_HOOK_* из конфигурации. Используйте только проверенные короткие сообщения или индикацию. Содержимое макросов не изолировано. Проверка положения и уставок после выполнения не предотвращает опасную команду внутри макроса.

Пустые списки оставляют штатный ретракт и очистку. Возможны до пяти шагов в каждом списке. Суммарный ретракт до 3 мм, задержка в миллисекундах. Первая температура 0 означает текущую уставку. Далее разрешено только снижение или удержание до 110 °C включительно. Убедитесь, что слайсер не выключает нагрев перед PRINT_END. Для очистки нужны включённый основной переключатель и успешная проверка маршрута.

Контроль охлаждения запускается только после парного завершения печати файла. Уставки нагрева должны быть нулевыми. При заданной вытяжке назначьте Exhaust и длительность. Этот режим заменяет штатную постфильтрацию. Отмена, активный нагрев или новый запуск прекращают ожидание. Жёсткий таймаут 150 минут. При превышении заданных температур по истечении времени выключения не будет.

Сначала проверьте режим без выключения. Для отмены ожидания используйте `KPM_LAB ACTION=STOP`. Опция выключения вызывает установленный пользователем QUIET_SHUTDOWN после подтверждения завершения, времени, температуры и простоя. Проверьте свой макрос отдельно. После вызова управление передано ему. Команда остановки лаборатории уже не отменяет макрос. Сам KPM не коммутирует питание.

## Диагностика

Отчёт JSON содержит версии, пределы, выбранные измерения, проверяемые имена стандартных макросов, длительности и разрешённые названия операций. Исходный журнал, пути, имена файлов и аргументы команд исключены. Перед передачей проверьте файл. Время операций включает ожидания команд и не всегда равно длительности физического перемещения.

## English

### Mechanical history

Enable Preparation history and complete a normal KPM start. No Studio tracking is required. Choose a plate and a period. The earliest retained run for that plate is the initial baseline. Select a verified run and set it as reference while idle. The reference is independent of Meshes. Use a distinct ID for each surface. Separate references survive rotation of the last 120 successful preparations in kpm.json.lab.history. Disabling history pauses recording. Older runs without context are excluded.

The table reports selected minus reference. A dash means unavailable or incompatible data. Compare the same plate and bed setpoint. Mechanical comparisons require matching sensor and leveling modes. Tap requires matching XY within 0.01 mm and the same contact target. The mesh view compares 25 samples with the median difference removed for matching bounds, dimensions and scan method. Use full scans for monthly comparisons. Check actual soak, chamber and probe temperatures. Heating times cover bed wait and final nozzle heat including stabilization, with at least 10 °C rise, matching targets and starting temperatures within 5 °C.

Drive labels refer to stepper IDs. Three comparable first adjustments over 0.10 mm from the saved reference in one direction prompt an inspection. This is advisory only. Charts include comparable runs through the selected run. CSV includes the entire filtered period in UTC.

Install matching backend and UI builds. Run KPM_CHECK and verify geometry on an empty machine before enabling new actions. Analyze a G-code file and open Simulation for an approximate XY route. This preview omits Z, print moves and custom macros. Never rely on it as collision clearance. Save main stage switches in the main form. Save Lab options separately. Back up the .lab and .lab.history files beside settings_path. Offline mode uses browser storage only.

**Smart warm-up.** In KPM Lab → Health, enable Eddy measurements after leveling and save Lab settings. The chart shows local Z relative to the first reading. Sensor drift also affects the result. The estimate assumes Z stays flat. Preparation resumes only after a full window of actual measurements passes. The check runs after leveling and regular soak, before wiping and Tap. Eddy uses the configured reference with coil offset compensation. The pause is one fifth of the window, capped at 30 s. Home and Lab highlight the current window. Time is shown as minutes and seconds. Start with 300 s, 0.005 mm range, 1 µm/min and a 30 min timeout. The feature defaults off. Migrated profiles use zero to disable the slope gate. Signed least-squares slope uses actual timestamps from three readings onward. The gate uses absolute slope and includes the reading at or immediately before the window boundary. The ETA covers the Z check only. A dash means unavailable. Timeout or interrupted heating aborts startup. The graph resets on next preparation or restart. Supervise the first run on an empty plate.

Health shows initial QGL or Z Tilt adjustments, Tap spread, brush and filter counters. Directional probing compares four Z readings after opposite approaches, not XY backlash. Optional non-contact Eddy soak requires a stable full window and bed temperature within 2 °C. Skipping soak also skips this check. Compare the last 20 meshes by overlap, or set a per-plate reference. The plot includes any datum shift. Inspect local rises. Optional adaptive refinement reduces pitch by 35% after a high span. Optional Eddy spike verification probes three times and rescans once. Unstable or persistent anomalies stop startup.

Open Print → Material and first layer → Plate library. Enter the ID, name, bed limit, Tap permission, Eddy contact temperature and Z trim for each plate. Save KPM Lab. Return to Print, select the installed plate and confirm. Auto restores selection by file, Studio and default profile.

The manual selection persists in kpm.json.lab and overrides file PLATE, Studio selection and nozzle trim. With Tap, plate trim replaces the material, range or base trim. The optional KPM Lab thermal curve still applies. No Z trim is applied without Tap. Return to Auto before deleting or changing the selected plate ID.

Create a plate ID, bed setpoint limit, Tap permission, Tap temperature and trim. Disable Tap in main settings if prohibited. Use the updated PRINT_START line in kpm_print.cfg for optional PLATE=PEI. Verify the plate and bed limit without heating using `KPM_Z_PREVIEW EXTRUDER=240 BED=90 PLATE=PEI`. Trim replaces material trim when Tap is active. In Auto, Studio nozzle trim can replace the result after the thermal curve. Direct Klipper commands remain outside the profile.

For supervised tests, unload filament, clean the nozzle and use a spare plate. Confirm bucket travel and Eddy calibration, stabilize the bed, home, level, rehome Z, clear the mesh and check zero offsets. Measure one temperature at a time without changing the datum. Above 180 °C the nozzle can damage PEI. Nozzle heating stops after each measurement. Bed heat stays on. Use medians from one session in increasing temperature order. Results include machine and sensor drift. Verify the first layer before enabling the global curve. It adds interpolated Z(print) minus Z(Tap) to trim. Both temperatures must be covered within 110–260 °C. Absolute final trim must be at most 0.15 mm. Leave the curve off at 262 °C.

Use trusted signal-only KPM_HOOK_* macros in the five fixed slots. Macros are not sandboxed. Empty end recipes keep existing behavior. Use up to five retract steps totaling at most 3 mm and five wipes with non-increasing targets. First target 0 uses the current target. Main cleaning and route checks still apply.

Test cooling without shutdown first. A nonzero exhaust replaces normal post-filtering until both time and temperatures qualify. Cancel with KPM_LAB ACTION=STOP. Only a paired completed file can trigger the optional user-supplied QUIET_SHUTDOWN macro. Once invoked it owns cancellation. Lab times out after 150 minutes. Inspect the local JSON report before sharing. It excludes raw logs, paths, filenames and command arguments.
