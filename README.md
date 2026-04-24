# Yandex Music Controller

Локальное Windows-приложение для управления Яндекс Музыкой через глобальные горячие клавиши.

## Возможности

- 6 настраиваемых глобальных биндов
- управление окном Яндекс Музыки, громкостью, треками и play/pause
- сохранение биндов в `binds.json`
- сохранение настроек в `settings.json`
- светлая, темная и пользовательская темы
- автозапуск с Windows
- запуск в трее и работа хоткеев в фоне
- сборка portable-релиза и setup-файла

## Действия по умолчанию

| Действие | Бинд |
| --- | --- |
| Открыть / свернуть / развернуть окно | `Numpad*` |
| Громкость +1% | `Numpad+` |
| Громкость -1% | `Numpad-` |
| Следующий трек | `PgUp` |
| Предыдущий трек | `PgDn` |
| Пауза / воспроизведение | `End` |

## Требования

- Windows 10/11
- установленная Яндекс Музыка
- Python 3.11+ для запуска из исходников

По умолчанию приложение ищет Яндекс Музыку в:

`%LOCALAPPDATA%\Programs\YandexMusic`

## Быстрый запуск из исходников

```powershell
pip install -r requirements.txt
python main.py
```

## Сборка portable-релиза

```powershell
pip install -r requirements-dev.txt
.\tools\build_release.cmd
```

Готовый релиз появится в:

`release\Yandex Music Controller\`

## Сборка setup-файла

```powershell
.\tools\build_installer.cmd
```

Готовый установщик появится в:

`release\Yandex Music Controller Setup.exe`

## Структура проекта

- `main.py` — запуск приложения, работа с настройками, автозапуск Windows
- `hotkeys.py` — глобальные хоткеи и управление Яндекс Музыкой
- `tray.py` — системный трей
- `web\` — интерфейс приложения
- `tools\build_release.ps1` — сборка portable-релиза
- `tools\build_installer.ps1` — сборка установщика

## Файлы конфигурации

Во время работы приложение создает:

- `binds.json`
- `settings.json`

Для репозитория подготовлены шаблоны:

- `binds.example.json`
- `settings.example.json`

## Публикация на GitHub

Для релиза удобно загрузить:

- исходники проекта
- `release\Yandex Music Controller Setup.exe`
- при желании portable-папку `release\Yandex Music Controller\`

## Лицензия

MIT, см. `LICENSE`.
