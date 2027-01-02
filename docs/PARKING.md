# Парковка головы · Toolhead parking

## Обычное завершение

1. Установите модуль и страницу вместе, перезапустите Klipper и обновите панель через Ctrl+F5. Откройте **Завершение печати → Парковка головы**. Изначально парковка выключена. Штатные вызовы PRINT_START и PRINT_END остаются прежними.
2. Выберите точку и включите парковку. Для сценария без очистки оставьте «Очистка после печати» выключенной. После ретракта KPM отключает нагрев, поднимает голову, снимает временный Z и карту и проверяет высоту перед выездом. Для высокой парковки вылеты головы и балки не требуются. К щётке голова не опускается.
3. Проверьте «Геометрия» и порядок подхода. Пример для задней станции Voron с вводом кабеля справа — сначала X0, затем Y355, затем X50. Это поездка по известным координатам без повторного G28. Убедитесь, что кабель, зажимы и крепления не мешают на всех высотах. При автоматическом выборе проверьте все углы.
4. В «Анализ G-кода» откройте реальный послойный файл. На главной карте включите слой парковки. Пунктир показывает план от последней позиции файла. Высота ориентировочная. При парковке после щётки обозначается только цель, точка выхода зависит от рисунка. Сообщение о запрете спуска относится к очистке. При отключённой очистке этот запрет сам по себе не мешает высокой парковке.
5. Сохраните параметры. Проверьте небольшое задание из Mainsail под наблюдением. В конце выполните KPM_STATUS и GET_POSITION. В cycle.parking будут координаты или причина пропуска. Запуск PRINT_END из консоли не подтверждает файл. Не добавляйте движения слайсера после PRINT_END.

| Параметр | Поведение |
|---|---|
| Над корзиной | Использует парковочные X и Y из геометрии, без спуска на высоту продувки |
| Задние углы | Левая или правая граница хода X, максимальный Y, отступ по обеим осям |
| Свои координаты | Абсолютные X и Y в пределах хода |
| Дальний угол | Максимальное расстояние от угла с отступом до общего прямоугольника экструзии |
| Подъём и минимальный Z | Максимум из конечной высоты с подъёмом, минимума парковки и безопасной высоты. KPM учитывает текущую высоту и оставляет 0,1 мм до предела Z |
| При пропуске очистки | Разрешает независимую проверку высокой парковки, если включённая очистка была пропущена |
| После успешной очистки | После щётки голова снова поднимется выше модели перед движением XY. По умолчанию выключено |

Начальные значения — подъём 5 мм, минимум Z30, отступ 5 мм и скорость 100 мм/с. Для первой проверки можно снизить скорость до 30 мм/с. При неизвестной высоте, отсутствии подтверждённого файла, неожиданном смещении координат или недостаточном запасе Z отвод по XY пропускается. Карту и ход сопла KPM проверяет по данным Klipper. Фактическое положение сдвинувшейся модели и посторонние предметы принтер не определяет.

## Отмена печати

Необязательная интеграция для конфигурации с [pause_resume] и переименованной командой CANCEL_PRINT_BASE. Сохраните копию своего макроса. В существующем CANCEL_PRINT замените вызов старой парковки и базовой отмены на последовательность ниже. Не дублируйте секцию. Сохраните прочую логику своего принтера, не добавляйте вторую парковку или G28. В PAUSE оставьте прежний вызов парковки. Пример для Voron приведён также в [отдельном файле](../cancel_kpm.example).

```ini
[gcode_macro CANCEL_PRINT]
rename_existing: CANCEL_PRINT_BASE
gcode:
    TURN_OFF_HEATERS
    M107
    KPM_CANCEL_CAPTURE
    CANCEL_PRINT_BASE
    KPM_CANCEL_PARK
```

Перезапустите Klipper. Включите «Парковать после печати» и «При отмене печати». Без этих флажков пример отменяет задание без движения. Команды вызываются только вместе из макроса. Сначала фиксируется позиция активного файла, затем выполняется штатная отмена. Только после подтверждения cancelled разрешена высокая парковка. При отмене из паузы, до первой экструзии или без подтверждения отмены XY пропускается. Используется консервативная верхняя граница высоты уже пройденных участков с экструзией с округлением вверх до миллиметра. Очистка и дополнительный ретракт при отмене не выполняются. При отрыве детали или заклинивании не полагайтесь на расчёт свободного пути. Перед удалением KPM восстановите свой макрос.

## English

Install matching backend and UI builds. In Print end → Toolhead parking, enable parking and choose the bucket, either rear corner, custom XY or the corner farthest from the extrusion bounds. Parking is off by default. Keep the existing PRINT_START and PRINT_END. Check the approach and cable travel in Geometry. Preview a real layer-by-layer file in Analysis and open the parking layer on Home. A dotted line shows the planned route from the file endpoint. After a wipe only the destination is shown. Test under supervision.

Defaults are 5 mm lift, 30 mm minimum Z, 100 mm/s XY and 5 mm corner inset from travel limits. Travel clearance also applies. KPM never lowers Z for parking. A blocked descent does not prevent high parking if the separate checks pass. Enable fallback for skipped cleaning or parking after successful wiping independently. Unverified files, coordinate offsets or insufficient Z travel prevent horizontal parking. Check cycle.parking in KPM_STATUS.

For optional cancellation, back up your existing CANCEL_PRINT. Use the example above only with CANCEL_PRINT_BASE and pause_resume. Replace the old cancel parking call, keep PAUSE separate and restart Klipper. Enable both parking and On print cancellation. The example cancels without parking if disabled. Capture precedes native cancellation. Parking requires a confirmed cancellation, a verified active file and recorded extrusion. A paused or unverified job skips travel. No extra retraction or cleaning runs during cancellation. Restore the original macro before uninstalling KPM.
