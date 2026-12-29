# Contributing · Участие в проекте

Use a feature branch and a pull request against main. Describe your printer, Klipper version, expected behavior, test results and any hardware risks. Keep changes small. Add regression tests for geometry, probing, settings migration or installation changes.

Вносите правки в web/ и kpm/. Не редактируйте собранный kpm.html вручную. Обновляйте обе локализации и добавляйте тесты. Для изменения маршрута, нагрева или нуля Z укажите, что проверено на оборудовании, а что только программно. Не отправляйте личные конфиги, ключи, сетевые адреса, дампы или чужие модели.

Use Python 3.10+ and Node.js 22 on Linux as a non-root user. Run from the repository root:

```bash
bash scripts/check.sh
git diff --stat
```

Commit regenerated kpm.html with its sources. Never run ANALYSIS_ONLY fixtures on hardware. Do not send API keys or unredacted logs. Contributions are licensed under GPL-3.0-only.
