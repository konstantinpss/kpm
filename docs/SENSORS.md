# Контактное определение Z · Nozzle contact

## Настройка

Используйте уже установленный и откалиброванный драйвер. Сначала проверьте его штатное измерение на чистой пластине. Сохраните резервную копию настроек. В панели выберите датчик в разделе «Принтер», сверьте опорную точку с `[bed_mesh] zero_reference_position`. В «Подготовке» включите «Касание соплом». Сохраните настройки и выполните `KPM_CHECK`. Проверьте нагрев, очистку и первый слой под наблюдением.

- **Eddy** сохраняет штатный G28, выравнивание, три измерения Tap и привязку по медиане. Только этот путь использует SET_KINEMATIC_POSITION, отдельный KPM_TAP_TEST и локальный Tap. Смещение из проверенного профиля сохраняется.
- **Cartographer** требует текущий модуль [cartographer] с обычным бесконтактным хоумингом, откалиброванными Scan и Touch и доступной командой CARTOGRAPHER_TOUCH_HOME. KPM запрашивает нулевой радиус случайного смещения. Драйвер выбирает опорную точку. Установите для измерения 145 °C или ниже, если это допускают оборудование и материал. Ограничение KPM в 147 °C оставляет запас при допуске ±2 °C до 150 °C. Проверьте также активный профиль материала.
- **Beacon** требует [beacon] с home_xy_position в точке привязки и рабочей моделью Proximity для данной пластины. Сначала KPM выполняет бесконтактный хоуминг и выравнивание. После очистки используется G28 Z METHOD=CONTACT CALIBRATE=0 с сохранением существующей модели. Температура измерения с запасом 2 °C должна быть ниже contact_max_hotend_temperature.
- Старый [scanner], переопределённый G28 и homing_override не поддерживаются в этих двух новых контактных режимах. При отключённом касании сторонние датчики используют ранее настроенные G28 и BED_MESH_CALIBRATE. Проверьте, какой метод G28 задан самим драйвером.

Для Cartographer и Beacon число проб и алгоритм установки нуля определяет драйвер. KPM не применяет его результат вторично. Пользовательская поправка Z добавляется отдельно после построения карты. При смене датчика начните с нулевой поправки, проверьте также диапазоны и профиль материала. На физических Cartographer и Beacon эти сценарии ещё не проверены.

## Температура Eddy Tap

В разделе «Подготовка» откройте «Определение нуля Z» и задайте от 110 до 260 °C. По умолчанию используется 150 °C. При обновлении берётся сохранённая температура второго прохода. При печати выбранный профиль материала имеет приоритет. KPM_TAP_TEST использует общую настройку. Параметр KPM_SET называется EDDY_TEMP. Он должен быть строго ниже max_temp экструдера.

Выше 180 °C панель предупреждает о риске повреждения покрытия и запрашивает подтверждение при сохранении. При настройке через консоль KPM выводит предупреждение без диалога. 180 °C — порог предупреждения, а не гарантия безопасности. При изменении температуры проверьте чистоту сопла, повторяемость касания и поправку Z. Допустимая температура зависит от пластины. См. [рекомендации Klipper](https://www.klipper3d.org/Eddy_Probe.html#tap-probing-method).

Горячая уставка Eddy не повышает температуру преднагрева и завершения. Прежние профили с уставками до 160 °C сохраняют связь со второй предочисткой. Более высокие значения применяются только к касанию Eddy. KPM ждёт достижения температуры над корзиной, если после второго прохода требуется дополнительный нагрев или охлаждение. Уставка касания может превышать температуру первого слоя.

## Очистка

В «Подготовке» задайте проценты температуры первого слоя. Первая очистка допускает 40–100 %, нижняя граница уставки равна базовой температуре второго прохода (second) плюс 10 °C. Для второй 0 % сохраняет базовую температуру второго прохода. При 1–100 % это нижняя граница. Уставка Eddy Tap задаётся отдельно. Выбранная пластина определяет температуру касания поверх профиля материала. Ни один проход не превышает температуру печати. Ограничение первого прохода в 210 °C снято. До первой печати проверьте старые профили и термостойкость щётки. Например, для 320 °C при 70 % теперь получается 224 °C.

При 100 % для обоих проходов и EXTRUDER=262 оба выполняются при 262 °C. Затем KPM ждёт охлаждения над корзиной до температуры измерения. Убедитесь, что после охлаждения на сопле нет капли. Для касания нужна чистая поверхность. Преднагрев до G28 и очистка при завершении имеют отдельные настройки.

В «Геометрии» высота перехода Z задаёт путь от корзины до начала щётки. При снижении относительно безопасной высоты сопло опускается только после прибытия к корзине, пересекает промежуток со скоростью до 20 мм/с и в начале щётки переходит на рабочую Z. После прохода сопло поднимается. Обратный путь к корзине и поездки над столом остаются высокими. Старые профили получают высоту перехода из прежней настройки. Высота продувки задаётся отдельно.

Нижняя граница берётся из оси Z. Значения ниже безопасной высоты над столом разрешены только на вынесенной за край станции. Проверьте бортик, крепёж, зажимы и зазор по всему пути. Карта может изменить физическую высоту и привести к выходу за пределы хода. KPM не отключает ограничения Klipper. KPM_DRY_RUN остаётся высоким. CLEAN_NOZZLE TEST_Z опускается только в начале щётки. Обе проверки пропускают низкий переход от корзины. На пустом столе начните с прежней безопасной высоты и снижайте постепенно после измерений. Для проверки реального пути без подачи используйте CLEAN_NOZZLE WIPE=1 SPEED=5 только после проверки зазоров и хоуминга.

## English

Eddy Tap accepts 110–260 °C below extruder max_temp. The default is 150 °C. Existing settings inherit the previous second wipe target. Material profiles override the general setting during printing. Above 180 °C the panel warns and requests confirmation on save. Console commands issue a warning without a dialog. Hot contact can damage PEI or cause ooze. Check plate compatibility and Z trim. The warning threshold does not guarantee safety.

Use a calibrated native driver and a clean nozzle. In Printer select the sensor and match the bed mesh zero reference. Enable nozzle contact in Preparation, save and run KPM_CHECK. Eddy keeps the three-sample median, local Tap and KPM_TAP_TEST. Native Cartographer and Beacon set their own Z zero. Start with zero KPM trim when changing sensors and check material overrides. Both new paths need physical verification.

Cartographer needs the current [cartographer] plugin with scan homing and calibrated Touch. Set probing and material targets to 147 °C or less to stay below 150 °C within tolerance. Beacon needs a valid proximity model, its own home_xy_position matching the mesh reference, and a probing target plus 2 °C below its contact limit. KPM uses contact homing without replacing the model. Legacy [scanner] and G28 overrides are unsupported for native contact.

Both wipe targets allow 100% of the first layer temperature. Wipe two defaults to 0% and uses the second wipe base temperature. This base also caps preheat and sets the first wipe minimum 10 °C higher. The selected plate overrides the material’s Eddy contact temperature. Verify brush ratings and old profiles because the 210 °C cap was removed. Cooldown before probing takes place over the bucket. Verify that no ooze remains. End temperatures and preheat remain separate.

Bucket-to-brush Z and purge Z can reach the machine Z minimum off the bed. The return and bed travel retain safe clearance. Inspect the rim, mounts and mesh effects. Neither KPM_DRY_RUN nor CLEAN_NOZZLE TEST_Z verifies the low crossing. TEST_Z lowers at the brush. Start high with an empty bed and lower only after checking the entire path.

## Документация драйверов · Driver references

- [Klipper Eddy](https://www.klipper3d.org/Eddy_Probe.html)
- [Cartographer Touch](https://docs.cartographer3d.com/cartographer-probe/features/touch/)
- [Cartographer Klipper setup](https://docs.cartographer3d.com/cartographer-probe/installation-and-setup/software-configuration/klipper-setup/)
- [Beacon Contact](https://docs.beacon3d.com/contact/)
- [Beacon commands](https://docs.beacon3d.com/commands/)
