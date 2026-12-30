# Звуковая индикация · Sound alerts

[English](#english) · [README](../README_RU.md)

## Первый запуск

1. Если высота звука уже меняется при тесте через SET_PIN, сохраните рабочую секцию. Для пассивного зуммера Mini12864 пример приведён ниже. Используйте вывод своей платы, не дублируйте секцию и не назначайте этот же вывод другим устройствам.
2. После изменения конфигурации перезапустите Klipper в отсутствие печати. Обновите панель и перейдите в «Звуковая индикация». Выберите выход, установите небольшой уровень и включите звуки принтера. Нажмите «Сохранить звук».
3. В «Библиотеке» прослушайте один сигнал на принтере, проверьте кнопку «Стоп». Затем включайте нужные события по одному. По умолчанию общий переключатель выключен. Предварительно назначены только начало печати, завершение, пауза и ошибка.
4. После пробной печати проверьте отключение всех звуков и перезагрузите страницу. При сохранении в режиме file:// меняется только локальная демонстрация.

```ini
[pwm_cycle_time beeper]
pin: EXP1_1
value: 0
shutdown_value: 0
cycle_time: 0.0005
```

Поддерживаются имена beeper, buzzer, piezo и имена с суффиксом через подчёркивание. Нужны начальное и аварийное значения 0 и scale 1. Для [output_pin beeper] с pwm: True доступны ритмические импульсы одной частоты. Модуль использует внутренний интерфейс драйвера Klipper. При несовместимости проверьте список доступных устройств. Уровень изменяет заполнение ШИМ до 50%. Зависимость громкости от уровня может быть нелинейной. Не используйте посторонние выходы.

## Как отключить

- «События» и «Условия» → «Выключено» отключает только выбранное назначение.
- «Библиотека» → «Заглушить» блокирует мелодию во всех назначениях, включая вызов PLAY. Сохраните изменения отдельной кнопкой звука.
- «Тихий режим» исключает все события. Ночное расписание использует местное время сервера Klipper. На вкладке «События» переключатель «Разрешить ночью» управляет только звуком выбранного события. Все 21 разрешение изначально выключены. Сохранённые разрешения для ошибки и повтора Tap сохраняются при обновлении. Ночные разрешения не обходят отключение мелодии, события или общего переключателя.
- «Стоп» прекращает текущий сигнал и очищает очередь. «Отключить всё» сохраняет общий запрет сразу. Несохранённые изменения формы будут сброшены. Предпросмотр ▶ в браузере запускается отдельно и не использует бипер.
- Управление касается только KPM. Сторонние макросы с прямым SET_PIN могут звучать независимо. Кнопки принтера зависят от связи и обработки команды Klipper. При сбое попробуйте штатное отключение `SET_PIN PIN=beeper VALUE=0` с именем фактического бипера.

```gcode
KPM_SOUND PLAY=SUCCESS
KPM_SOUND STOP=1
KPM_SOUND MUTE=1
```

PLAY соблюдает общие ограничения. Для возврата после MUTE включите звук в панели и сохраните. Данные записываются рядом с settings_path в файл с суффиксом .sound, по умолчанию kpm.json.sound. При удалении KPM файл сохраняется.

## Сигналы и условия

21 назначение, 13 встроенных сигналов, до 24 правил и 16 пользовательских мелодий. Для изменения встроенного сигнала создайте копию с уникальным именем латиницей. Доступны перетаскивание нот, стрелки, выбор ноты и октавы, точная частота и обмен JSON. При импорте одноимённой мелодии сначала укажите другое имя. До 32 нот и 15 секунд при обычном темпе. Минимальный интервал на принтере 120 мс. Пример формата

```json
{"name":"MY_BEEP","notes":[[1000,200,100],[1500,300,0]]}
```

Тройка чисел задаёт частоту в герцах, длительность и паузу в миллисекундах. Сигналы воспроизводятся таймером без G4. Уведомления не предназначены для аварийной защиты. При недоступном Klipper или отключении MCU воспроизведение не гарантируется. Если очередь заполнена, очередные обычные сигналы могут пропускаться.

Используйте KPM_START и KPM_END для этапов подготовки и печати. Пауза, отмена и завершение файла определяются из print_stats. Первый слой считается завершённым при сообщении о втором слое через SET_PRINT_STATS_INFO. Процент берётся из virtual_sdcard. Оставшееся время оценивается по прогрессу файла, возможна существенная погрешность. Z опрашивается при увеличении расхода филамента и может учитывать подъёмы. Камера требует temperature_sensor Chamber. После завершения контролируются температура стола и остывание обоих нагревателей до 45 °C. Событие выключения отслеживает mode в QUIET_SHUTDOWN и не задерживает само выключение.

## English

Printer audio starts disabled. Keep a working pwm_cycle_time beeper for variable pitch, or a software PWM output_pin beeper for fixed-pitch pulses. Use a dedicated pin for your board, initial and shutdown values of zero, scale 1 and a beeper, buzzer or piezo name with an optional underscore suffix. Restart Klipper after configuration changes. The driver uses internal Klipper interfaces. Select the device in Sound alerts, enable audio, save and test one short beep. Duty cycle is not a calibrated volume control.

Set any event or rule to Off. Library mute blocks the tone even for direct calls. Quiet mode silences all events. Use Allow at night under Events for each of the 21 signals. Existing error and Tap retry permissions are retained. Host-local night exceptions never override disabled events, muted tones or the master switch. Save changes with Save sound. Stop clears playback and the queue. Mute all persists the master switch immediately and discards unsaved edits. Browser previews are local. Direct third-party SET_PIN commands are independent. Settings use the .sound suffix on settings_path.

Duplicate presets to edit. JSON notes are [Hz, duration ms, gap ms]. Up to 16 custom tones, 32 notes and 15 seconds per tone at normal speed. Minimum printer interval 120 ms. Use KPM_START and KPM_END. First layer completion needs a reported second layer. File progress and time remaining are estimates. Z samples can include lifts. Chamber requires temperature_sensor Chamber. Shutdown alerts observe QUIET_SHUTDOWN mode without delaying power off. Notifications may drop when busy and cannot be relied upon after Klipper shutdown.
