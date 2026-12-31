# Калибровка Eddy / Eddy calibration

## Русский

Откройте **Принтер → Датчик / режим → Eddy · Tap опционально** и сохраните профиль. Вкладка **Калибровка Eddy** доступна и при отключённом касании перед печатью. Для работы нужны обновлённые модуль KPM и веб-панель, один [probe_eddy_current] с именем из букв, цифр или подчёркиваний и доступ к командам Moonraker. В локальном HTML движения отключены.

### Перед началом

Освободите стол, установите подходящую пластину и проверьте крепление датчика. Проверьте ход осей, габариты стола, смещение датчика и точку измерения. До протирки испытайте маршрут к щётке. Проверьте наличие свободного места для подъёма и перемещения всей головы. Рядом с принтером должен быть доступен физический способ остановки. Кнопка аварийного останова отправляет отдельный запрос Moonraker и зависит от связи.

Установленные датчики с действующей калибровкой можно сразу проверять на шаге 5. Для полного хоуминга с выравниванием нажмите «Хоуминг и выравнивание». Эта команда сама вызывает G28 и настроенное выравнивание. Сетка сбрасывается. После перезапуска проверьте текущие значения и снова выполните хоуминг. Окно мастера запоминает выбранный шаг, движения после перезапуска автоматически не повторяются.

При первом запуске с виртуальным концевиком Z следуйте [порядку Klipper](https://www.klipper3d.org/Eddy_Probe.html#performing-initial-calibration-when-homing-with-probe). Вручную расположите датчик примерно в 20 мм над центром стола до калибровки тока. После сохранения самостоятельно подготовьте XY и временную координату Z по документации. Обычный G28 до первичной калибровки высоты через Eddy заблокирован. KPM не назначает временный ноль. Первый бумажный замер запускается на текущей позиции.

**Калибровка и печать.** Температурная компенсация датчика, определение порога Tap и [кривая поправки Z в Lab](LAB.md) сохраняются отдельно. Для проверки конкретной пластины перед печатью используйте [предпросмотр с BED](../SETUP.md#plate-check). Для проверки центра задания нужен запуск из файла. Отдельный KPM_TAP_TEST проверяет штатную точку.

### Пять этапов

1. **Ток.** Запустите измерение. Для уже откалиброванного датчика KPM сначала переместит сопло в настроенную точку на Z20. После успешного измерения проверьте предложенное значение и сохраните его.
2. **Высота.** Для бумажного метода выключите нагрев и остудите сопло ниже 50 °C. Приближайтесь к пластине малыми шагами. Нажмите «Принять замер» после проверки зазора. Убедитесь в успешном сканировании. Через Tap повторная калибровка высоты возможна после сохранения порога. Контролируйте контакт, пока Klipper выполняет автоматическое измерение.
3. **Дрейф.** Необязательный этап для соответствующей секции temperature_probe. Начните на холодном принтере с выключенными нагревателями. Задайте цель и шаг так, чтобы осталось минимум три полных шага. Проверьте действующие значения нагрева и координат в панели. Редактор CFG подготавливает текст для существующей секции. Перенос в конфигурацию и перезапуск выполняет пользователь. При сохранённом положительном пороге и наличии команды Tap мастер предлагает Eddy Tap. Можно выбрать «Вручную» и подтверждать бумажные замеры по очереди. Для Tap сначала выполните выравнивание на холодном принтере. После одного подтверждения Klipper автоматически повторяет касания при нагреве катушки. Не оставляйте принтер без наблюдения. При подтекании прекратите калибровку и проверьте сопло.

   Цель по умолчанию составляет 70 °C с ограничением по max_validation_temp, шаг составляет 2 °C. Это температура катушки. Если цель недостижима, завершите серию досрочно между замерами после минимум трёх точек. Для отмены используйте «Прервать калибровку». При успешном завершении проверьте результат перед SAVE_CONFIG.

   Необязательная протирка выключена по умолчанию. При её выборе KPM нагревает сопло над корзиной до calibration_extruder_temp, один раз очищает и повторно проверяет температурный запас катушки. Не используйте эту опцию до проверки маршрута. График показывает оценку изменения Z из Klipper относительно первой точки в зависимости от температуры катушки. Последняя точка при достижении цели берётся из доступной телеметрии до сброса оценки Klipper и может отсутствовать. При перезапуске график очищается. Поправка Z профиля не изменяется.
4. **Tap.** Выполните выравнивание. При необходимости задайте нагрев и дождитесь стабильных температур. Очистите сопло. Убедитесь в совместимости покрытия с температурой и давлением сопла. Для каждого этапа отдельно подтвердите Guess, Refine и Verify. Перед каждым этапом KPM устанавливает Z5. Verify выполняет пять касаний. При ошибке выясните причину до новой попытки. Сохраняйте только проверенные результаты.
5. **Точность.** Выберите Eddy или Eddy Tap. Укажите число замеров от 2 до 30 и подъём 3–10 мм. Режим сравнения запускает три серии с подъёмами 3, 4 и 5 мм. При включённой протирке она выполняется перед каждой серией. Кнопка остановки сравнения отменяет оставшиеся серии после текущей. Не используйте её для аварийной остановки. Для оценки дрейфа повторите одинаковый тест после прогрева и отметьте две серии. Разница средних включает изменение механики принтера и условий измерения. Она не применяется к Z-offset.

### Сохранение и диагностика

- SAVE_CONFIG сохраняет ожидающие изменения Klipper и перезапускает его. Если есть изменения других секций, проверьте их отдельно. Сохранение профиля KPM и экспорт CSV не сохраняют калибровку в Klipper.
- История последних 80 записей привязана к адресу панели и имени датчика в этом браузере. Строка с именем параметра означает результат, предложенный к сохранению. После перезапуска сверяйте значения с панелью. CSV содержит отдельные измерения Z. График температуры показывает последние отсчёты за время нахождения на вкладке.
- Нагрев, включённый кнопкой, сохраняется при закрытии страницы. После испытаний выключите его. Если связь оборвалась, проверьте состояние принтера до любых повторных команд. Не оставляйте работающий принтер без наблюдения.
- Если команда недоступна, проверьте сохранённый режим, состояние печати, координаты, версию Klipper, ожидающие изменения и журнал. При использовании нестандартных макросов G28 заранее проверьте их поведение. Для температуры MCU панель ищет temperature_sensor с именем датчика и суффиксом _mcu.

## English

Probe drift calibration, Tap threshold and the optional Lab trim curve are separate. Check plate selection with KPM_Z_PREVIEW including BED. KPM_TAP_TEST uses the configured reference. Test local Tap with a verified print file.

Select **Printer → Sensor / mode → Eddy** and save. Open **Eddy calibration**. Print-time Tap can remain disabled. Update both the module and panel. Use a single named Eddy and an authorized Moonraker connection. Local HTML is a read-only motion preview.

Clear the bed, secure the plate, check offsets and travel, verify the brush route and monitor the printer. Keep a physical stop available. The emergency button requires a working connection to Moonraker. Closing the page does not turn off heaters. Turn them off after testing.

For first setup with a virtual Z endstop, follow [Klipper’s initial procedure](https://www.klipper3d.org/Eddy_Probe.html#performing-initial-calibration-when-homing-with-probe). Manually position the coil about 20 mm above the bed center before drive calibration. Prepare XY and provisional Z separately after saving. KPM does not assign fictitious coordinates. For an already calibrated sensor, home and level, then go directly to accuracy testing if desired.

1. **Current.** Inspect the drive result before saving. For a calibrated machine the nozzle moves to the reference point at Z20 first.
2. **Height.** Cool the nozzle below 50 °C, switch heating off and use small paper-test steps. Accept to scan. An existing Tap threshold is required for automatic contact.
3. **Drift.** Start cold with heaters off. Allow at least three full temperature steps. Check active temperature_probe heater and position settings. The CFG editor generates options to copy into the existing section manually before restarting. With a saved positive threshold and Tap support the wizard defaults to Eddy Tap. Level first. One confirmation starts automatic repeated contacts. Monitor the nozzle and abort if it oozes. Manual mode prompts for each paper sample. The coil target defaults to 70 °C capped by max_validation_temp, with 2 °C steps. Optional wiping heats over the bucket to calibration_extruder_temp and wipes once before sampling. Verify the path first. Early completion is available between samples after three points. Review the result before saving. The live chart plots estimated Z change since the first sample against coil temperature. At target the last point uses available telemetry before Klipper resets the estimate and may be absent. Restarting clears the chart. Profile Z trim is unchanged.
4. **Tap.** Level the gantry, stabilize temperatures, clean the nozzle and check plate compatibility. Confirm Guess, Refine and Verify separately. Each starts at Z5. Verify makes five contacts. Inspect the result before saving.
5. **Accuracy.** Run Eddy or Tap with 2–30 samples and a lift of 3–10 mm. Compare 3, 4 and 5 mm runs. Optional wiping runs before each series. Stopping the comparison only cancels subsequent runs. Compare two matching cold and warm runs to see the change in mean Z, including mechanical drift. No Z correction is applied.

SAVE_CONFIG restarts Klipper. Check the persisted values and rehome. The browser restores the selected step without replaying commands. The last 80 records are kept in this browser per site and sensor. Pending calibration records are proposals. Export CSV to retain individual samples. Temperature history is sampled while the tab is open.
