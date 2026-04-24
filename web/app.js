const DEFAULT_SETTINGS = {
    theme: "light",
    custom_theme_mode: "light",
    custom_colors: {
        primary: "#ff8a5b",
        secondary: "#6693ff",
    },
    resolution: "1000x700",
    ui_scale: 100,
    compact_mode: false,
    show_descriptions: true,
    animations: true,
    highlight_duplicates: true,
    remember_settings_section: true,
    open_settings_on_start: false,
    launch_on_startup: false,
    start_in_tray: true,
    allow_combinations: true,
    show_bind_hints: true,
    last_section: "general",
};

const DEFAULT_CUSTOM_THEME_MODE_OPTIONS = [
    {
        id: "light",
        title: "Светлая база",
        description: "Пользовательские цвета на светлой основе.",
    },
    {
        id: "dark",
        title: "Темная база",
        description: "Пользовательские цвета на темной основе.",
    },
];

const state = {
    actions: [],
    bindings: {},
    runtimeStatus: { hotkeys: { active: {}, errors: {} }, paths: {} },
    settings: structuredCloneSafe(DEFAULT_SETTINGS),
    sections: [],
    themeOptions: [],
    customThemeModeOptions: [],
    resolutionOptions: [],
    capturingId: null,
    settingsOpen: false,
    activeSection: "general",
};

const actionsList = document.getElementById("actionsList");
const statusCard = document.getElementById("statusCard");
const statusText = document.getElementById("statusText");
const resetDefaultsButton = document.getElementById("resetDefaultsButton");
const openSettingsButton = document.getElementById("openSettingsButton");
const closeSettingsButton = document.getElementById("closeSettingsButton");
const settingsOverlay = document.getElementById("settingsOverlay");
const settingsDrawer = document.getElementById("settingsDrawer");
const settingsNav = document.getElementById("settingsNav");
const settingsBody = document.getElementById("settingsBody");
const settingsTitle = document.getElementById("settingsTitle");
const settingsDescription = document.getElementById("settingsDescription");
const themeBadge = document.getElementById("themeBadge");
const resolutionBadge = document.getElementById("resolutionBadge");
const themeColorMeta = document.getElementById("themeColorMeta");

let sectionPersistTimer = null;

document.addEventListener("DOMContentLoaded", initializeApp);

async function initializeApp() {
    bindStaticEvents();
    setStatus("Загружаем интерфейс...", "pending");

    try {
        await Promise.all([loadBindings(), loadSettings(), loadRuntimeStatus()]);
        renderAll();
        refreshRuntimeStatusMessage();

        if (state.settings.open_settings_on_start) {
            openSettings();
        }
    } catch (error) {
        console.error(error);
        setStatus("Не удалось загрузить конфигурацию", "error");
    }
}

function bindStaticEvents() {
    resetDefaultsButton.addEventListener("click", resetToDefaults);
    openSettingsButton.addEventListener("click", () => openSettings());
    closeSettingsButton.addEventListener("click", closeSettings);
    settingsOverlay.addEventListener("click", closeSettings);
    settingsNav.addEventListener("click", handleSettingsNavClick);
    settingsBody.addEventListener("click", handleSettingsBodyClick);
    settingsBody.addEventListener("change", handleSettingsBodyChange);
    settingsBody.addEventListener("input", handleSettingsBodyInput);
    window.addEventListener("keydown", handleGlobalKeydown, true);
}

async function loadBindings() {
    const payload = await eel.get_bindings()();
    state.actions = payload.actions || [];
    state.bindings = Object.fromEntries(
        state.actions.map((action) => [action.id, action.bind])
    );
}

async function loadSettings() {
    const payload = await eel.get_settings()();
    syncSettings(payload);
}

async function loadRuntimeStatus() {
    if (!eel.get_runtime_status) {
        return;
    }

    state.runtimeStatus = await eel.get_runtime_status()();
}

function syncSettings(payload) {
    state.settings = {
        ...structuredCloneSafe(DEFAULT_SETTINGS),
        ...(payload.settings || {}),
        custom_colors: {
            ...structuredCloneSafe(DEFAULT_SETTINGS).custom_colors,
            ...((payload.settings || {}).custom_colors || {}),
        },
    };
    state.sections = payload.sections || [];
    state.themeOptions = payload.theme_options || [];
    state.customThemeModeOptions = payload.custom_theme_mode_options || DEFAULT_CUSTOM_THEME_MODE_OPTIONS;
    state.resolutionOptions = payload.resolution_options || [];
    state.activeSection = state.settings.remember_settings_section
        ? state.settings.last_section
        : "general";
}

function renderAll() {
    applySettingsToView();
    renderActions();
    renderSettingsNav();
    renderSettingsSection();
    updateHeroBadges();
}

function renderActions() {
    const duplicateBindings = getDuplicateBindings();
    const showDescriptions = state.settings.show_descriptions;
    const showHints = state.settings.show_bind_hints;
    const highlightDuplicates = state.settings.highlight_duplicates;

    actionsList.innerHTML = state.actions
        .map((action) => {
            const currentBind = state.bindings[action.id] || action.default_bind;
            const isCapturing = state.capturingId === action.id;
            const isDuplicate = highlightDuplicates && duplicateBindings.has(currentBind);
            const hint = isCapturing
                ? "Нажмите клавишу или комбинацию. Esc отменит выбор."
                : showHints
                    ? `По умолчанию: ${action.default_bind}`
                    : "Нажмите, чтобы назначить бинд";

            return `
                <article class="action-row ${isDuplicate ? "is-duplicate" : ""}" style="--row: ${action.index}; --accent: ${action.accent};">
                    <div class="action-info">
                        <div class="action-index">${String(action.index).padStart(2, "0")}</div>
                        <div class="action-copy">
                            <h2 class="action-title">${escapeHtml(action.title)}</h2>
                            ${showDescriptions ? `<p class="action-description">${escapeHtml(action.description)}</p>` : ""}
                        </div>
                    </div>
                    <div class="bind-block">
                        <button
                            class="bind-button ${isCapturing ? "is-capturing" : ""} ${isDuplicate ? "is-warning" : ""}"
                            type="button"
                            data-action-id="${action.id}"
                        >
                            <span class="bind-label">${escapeHtml(currentBind)}</span>
                            <span class="bind-hint">${escapeHtml(hint)}</span>
                            ${isDuplicate ? '<span class="bind-warning">Этот бинд уже используется в другом действии.</span>' : ""}
                        </button>
                    </div>
                </article>
            `;
        })
        .join("");

    actionsList
        .querySelectorAll(".bind-button")
        .forEach((button) => button.addEventListener("click", () => beginCapture(button.dataset.actionId)));
}

function renderSettingsNav() {
    settingsNav.innerHTML = state.sections
        .map((section) => `
            <button
                class="settings-nav-button ${state.activeSection === section.id ? "is-active" : ""}"
                type="button"
                data-settings-section="${section.id}"
            >
                <span class="settings-nav-title">${escapeHtml(section.title)}</span>
                <span class="settings-nav-text">${escapeHtml(section.description)}</span>
            </button>
        `)
        .join("");
}

function renderSettingsSection() {
    const section = state.sections.find((item) => item.id === state.activeSection) || state.sections[0];
    if (!section) {
        settingsBody.innerHTML = "";
        return;
    }

    settingsTitle.textContent = section.title;
    settingsDescription.textContent = section.description;

    const markupBySection = {
        general: renderGeneralSection,
        appearance: renderAppearanceSection,
        behavior: renderBehaviorSection,
        shortcuts: renderShortcutsSection,
    };

    settingsBody.innerHTML = (markupBySection[section.id] || renderGeneralSection)();
}

function renderGeneralSection() {
    return `
        <div class="settings-grid two-columns">
            <section class="settings-card">
                <p class="settings-card-eyebrow">Окно</p>
                <h3>Разрешение приложения</h3>
                <p class="settings-card-text">Выберите удобный размер. Новый размер сохраняется и сразу применяется к окну, если среда это поддерживает.</p>
                <div class="choice-grid">
                    ${state.resolutionOptions.map((option) => choiceButton({
                        type: "resolution",
                        value: option.id,
                        title: option.title,
                        text: `${option.width} x ${option.height} · ${option.description}`,
                        active: state.settings.resolution === option.id,
                    })).join("")}
                </div>
            </section>

            <section class="settings-card">
                <p class="settings-card-eyebrow">Масштаб</p>
                <h3>Размер интерфейса</h3>
                <p class="settings-card-text">Помогает сделать элементы компактнее или крупнее без смены самого окна.</p>
                <div class="range-block">
                    <input class="range-input" type="range" min="85" max="120" step="5" value="${state.settings.ui_scale}" data-setting-range="ui_scale">
                    <div class="range-meta">
                        <span>Компактно</span>
                        <strong id="uiScaleValue">${state.settings.ui_scale}%</strong>
                        <span>Крупнее</span>
                    </div>
                </div>
            </section>

            <section class="settings-card">
                <p class="settings-card-eyebrow">Запуск</p>
                <h3>Поведение при открытии</h3>
                <div class="toggle-list">
                    ${toggleCard("open_settings_on_start", "Открывать настройки сразу", "Полезно, если часто меняете тему, размер окна или поведение.")}
                    ${toggleCard("remember_settings_section", "Запоминать последний раздел", "При следующем открытии настроек возвращаться в ту же категорию.")}
                </div>
            </section>

            <section class="settings-card">
                <p class="settings-card-eyebrow">Windows</p>
                <h3>Автозапуск и трей</h3>
                <div class="toggle-list">
                    ${toggleCard("launch_on_startup", "Запускать вместе с Windows", "Создает или убирает ярлык из папки автозагрузки текущего пользователя.")}
                    ${toggleCard("start_in_tray", "Запускать сразу в трее", "Полезно для фоновой работы хоткеев без всплывающего окна после входа в систему.")}
                </div>
            </section>

            <section class="settings-card">
                <p class="settings-card-eyebrow">Сводка</p>
                <h3>Быстрый обзор</h3>
                <div class="summary-stats">
                    <div class="stat-box">
                        <span class="stat-label">Тема</span>
                        <span class="stat-value">${escapeHtml(getThemeDisplayName(state.settings))}</span>
                    </div>
                    <div class="stat-box">
                        <span class="stat-label">Окно</span>
                        <span class="stat-value">${escapeHtml(getResolutionLabel(state.settings.resolution))}</span>
                    </div>
                </div>
                <div class="section-actions">
                    <button class="secondary-button" type="button" data-action="restore-window-defaults">Вернуть размер и масштаб по умолчанию</button>
                </div>
            </section>
        </div>
    `;
}

function renderAppearanceSection() {
    const customEnabled = state.settings.theme === "custom";

    return `
        <div class="settings-grid two-columns">
            <section class="settings-card">
                <p class="settings-card-eyebrow">Тема</p>
                <h3>Визуальный режим</h3>
                <p class="settings-card-text">Светлая и темная темы готовы сразу, а пользовательская строится вокруг двух выбранных цветов.</p>
                <div class="choice-grid">
                    ${state.themeOptions.map((option) => choiceButton({
                        type: "theme",
                        value: option.id,
                        title: option.title,
                        text: option.description,
                        active: state.settings.theme === option.id,
                    })).join("")}
                </div>
            </section>

            <section class="settings-card">
                <p class="settings-card-eyebrow">Основа пользовательской темы</p>
                <h3>Светлая или темная база</h3>
                <p class="settings-card-text">${customEnabled ? "Теперь пользовательская тема может быть не только светлой: выберите основу, а сверху уже работают ваши цвета." : "Этот параметр будет применен, когда вы включите пользовательскую тему."}</p>
                <div class="choice-grid">
                    ${state.customThemeModeOptions.map((option) => choiceButton({
                        type: "custom-mode",
                        value: option.id,
                        title: option.title,
                        text: option.description,
                        active: state.settings.custom_theme_mode === option.id,
                    })).join("")}
                </div>
            </section>

            <section class="settings-card" style="grid-column: 1 / -1;">
                <p class="settings-card-eyebrow">Пользовательская палитра</p>
                <h3>Два основных цвета</h3>
                <p class="settings-card-text">${customEnabled ? "Выбранные цвета сразу влияют на фон, карточки и акценты интерфейса." : "Чтобы редактировать свои цвета, сначала выберите пользовательскую тему."}</p>
                <div class="color-grid">
                    ${colorCard("primary", "Основной цвет", state.settings.custom_colors.primary, !customEnabled)}
                    ${colorCard("secondary", "Дополнительный цвет", state.settings.custom_colors.secondary, !customEnabled)}
                </div>
                <div class="section-actions">
                    <button class="secondary-button" type="button" data-action="reset-appearance">Сбросить оформление</button>
                </div>
            </section>

            <section class="settings-card" style="grid-column: 1 / -1;">
                <p class="settings-card-eyebrow">Предпросмотр</p>
                <h3>Как тема выглядит в интерфейсе</h3>
                <div class="preview-card">
                    <div class="preview-strip"></div>
                    <div class="preview-inner">
                        <div class="preview-panel">
                            <span class="preview-swatch primary"></span>
                            <strong>${escapeHtml(getThemeDisplayName(state.settings))}</strong>
                        </div>
                        <div class="preview-panel">
                            <span class="preview-swatch secondary"></span>
                            <span>${escapeHtml(state.settings.custom_colors.primary)} · ${escapeHtml(state.settings.custom_colors.secondary)}</span>
                        </div>
                    </div>
                </div>
            </section>
        </div>
    `;
}

function renderBehaviorSection() {
    return `
        <div class="settings-grid two-columns">
            <section class="settings-card">
                <p class="settings-card-eyebrow">Плотность</p>
                <h3>Как ведет себя интерфейс</h3>
                <div class="toggle-list">
                    ${toggleCard("compact_mode", "Компактный режим", "Меньше воздуха между блоками и более плотная компоновка.")}
                    ${toggleCard("show_descriptions", "Показывать описания действий", "Можно скрыть пояснения и оставить только названия команд.")}
                    ${toggleCard("animations", "Анимации интерфейса", "Плавные появления карточек и переходы между состояниями.")}
                </div>
            </section>

            <section class="settings-card">
                <p class="settings-card-eyebrow">Тонкая настройка</p>
                <h3>Что улучшено прямо сейчас</h3>
                <div class="summary-stats">
                    <div class="stat-box">
                        <span class="stat-label">Карточки</span>
                        <span class="stat-value">${state.settings.compact_mode ? "Компактные" : "Просторные"}</span>
                    </div>
                    <div class="stat-box">
                        <span class="stat-label">Анимации</span>
                        <span class="stat-value">${state.settings.animations ? "Включены" : "Отключены"}</span>
                    </div>
                    <div class="stat-box">
                        <span class="stat-label">Описания</span>
                        <span class="stat-value">${state.settings.show_descriptions ? "Видны" : "Скрыты"}</span>
                    </div>
                    <div class="stat-box">
                        <span class="stat-label">Масштаб</span>
                        <span class="stat-value">${state.settings.ui_scale}%</span>
                    </div>
                </div>
            </section>
        </div>
    `;
}

function renderShortcutsSection() {
    const duplicatesCount = getDuplicateBindings().size;

    return `
        <div class="settings-grid two-columns">
            <section class="settings-card">
                <p class="settings-card-eyebrow">Захват клавиш</p>
                <h3>Как назначаются бинды</h3>
                <div class="toggle-list">
                    ${toggleCard("allow_combinations", "Разрешить комбинации", "Если выключить, будет сохраняться только основная клавиша без Ctrl, Alt и Shift.")}
                    ${toggleCard("show_bind_hints", "Показывать подсказки под биндом", "Оставляет пояснение и значение по умолчанию под каждой кнопкой.")}
                    ${toggleCard("highlight_duplicates", "Подсвечивать совпадающие бинды", "Помогает быстрее заметить, что одна клавиша назначена сразу на несколько действий.")}
                </div>
            </section>

            <section class="settings-card">
                <p class="settings-card-eyebrow">Сервис</p>
                <h3>Быстрые действия</h3>
                <div class="summary-stats">
                    <div class="stat-box">
                        <span class="stat-label">Файл биндов</span>
                        <span class="stat-value">binds.json</span>
                    </div>
                    <div class="stat-box">
                        <span class="stat-label">Совпадений</span>
                        <span class="stat-value">${duplicatesCount}</span>
                    </div>
                </div>
                <div class="inline-note">
                    Все изменения сохраняются автоматически. Если нужно быстро начать заново, можно одним кликом вернуть стандартные клавиши.
                </div>
                <div class="section-actions">
                    <button class="secondary-button" type="button" data-action="reset-binds">Сбросить все бинды</button>
                </div>
            </section>
        </div>
    `;
}

function choiceButton({ type, value, title, text, active }) {
    return `
        <button
            class="choice-button ${active ? "is-active" : ""}"
            type="button"
            data-setting-${type}="${escapeHtml(value)}"
        >
            <span class="choice-title">${escapeHtml(title)}</span>
            <span class="choice-text">${escapeHtml(text)}</span>
        </button>
    `;
}

function toggleCard(key, title, text) {
    return `
        <label class="toggle-card">
            <span class="toggle-copy">
                <span class="toggle-title">${escapeHtml(title)}</span>
                <span class="toggle-text">${escapeHtml(text)}</span>
            </span>
            <span class="toggle-switch">
                <input type="checkbox" data-setting-bool="${escapeHtml(key)}" ${state.settings[key] ? "checked" : ""}>
                <span class="toggle-slider"></span>
            </span>
        </label>
    `;
}

function colorCard(colorKey, label, value, disabled) {
    return `
        <label class="color-card">
            <span class="color-label">${escapeHtml(label)}</span>
            <span class="color-value" data-color-value="${escapeHtml(colorKey)}">${escapeHtml(value.toUpperCase())}</span>
            <input
                type="color"
                value="${escapeHtml(value)}"
                data-setting-color="${escapeHtml(colorKey)}"
                ${disabled ? "disabled" : ""}
            >
        </label>
    `;
}

function beginCapture(actionId) {
    state.capturingId = actionId;
    renderActions();
    setStatus("Ожидаю новую клавишу для выбранного действия...", "pending");
}

function cancelCapture() {
    state.capturingId = null;
    renderActions();
    setStatus("Выбор клавиши отменен", "saved");
}

async function handleGlobalKeydown(event) {
    if (state.capturingId) {
        await handleCapture(event);
        return;
    }

    if (event.key === "Escape" && state.settingsOpen) {
        closeSettings();
    }
}

async function handleCapture(event) {
    event.preventDefault();
    event.stopPropagation();

    if (event.key === "Escape") {
        cancelCapture();
        return;
    }

    const binding = formatBinding(event);
    if (!binding) {
        setStatus("Нужна основная клавиша, а не только модификатор", "error");
        return;
    }

    state.bindings[state.capturingId] = binding;
    state.capturingId = null;
    renderActions();
    await saveBindings("Бинд сохранен в binds.json");
}

async function saveBindings(message) {
    try {
        setStatus("Сохраняем изменения в binds.json...", "pending");
        const payload = await eel.save_bindings(state.bindings)();
        state.actions = payload.actions || state.actions;
        state.bindings = Object.fromEntries(
            (payload.actions || state.actions).map((action) => [action.id, action.bind])
        );
        await loadRuntimeStatus();
        renderActions();
        refreshRuntimeStatusMessage(message);
    } catch (error) {
        console.error(error);
        setStatus("Не удалось сохранить бинды", "error");
    }
}

async function resetToDefaults() {
    state.capturingId = null;

    try {
        setStatus("Возвращаем значения по умолчанию...", "pending");
        const payload = await eel.reset_bindings()();
        state.actions = payload.actions || state.actions;
        state.bindings = Object.fromEntries(
            (payload.actions || state.actions).map((action) => [action.id, action.bind])
        );
        await loadRuntimeStatus();
        renderActions();
        refreshRuntimeStatusMessage("Все бинды возвращены к значениям по умолчанию");
    } catch (error) {
        console.error(error);
        setStatus("Не удалось сбросить бинды", "error");
    }
}


function openSettings(sectionId = null) {
    if (sectionId) {
        state.activeSection = sectionId;
    }

    state.settingsOpen = true;
    document.body.classList.add("is-settings-open");
    settingsOverlay.hidden = false;
    settingsOverlay.classList.add("is-visible");
    settingsDrawer.classList.add("is-open");
    settingsDrawer.setAttribute("aria-hidden", "false");
    renderSettingsNav();
    renderSettingsSection();
}

function closeSettings() {
    state.settingsOpen = false;
    document.body.classList.remove("is-settings-open");
    settingsOverlay.classList.remove("is-visible");
    settingsDrawer.classList.remove("is-open");
    settingsDrawer.setAttribute("aria-hidden", "true");

    window.setTimeout(() => {
        if (!state.settingsOpen) {
            settingsOverlay.hidden = true;
        }
    }, 220);
}

function handleSettingsNavClick(event) {
    const button = event.target.closest("[data-settings-section]");
    if (!button) {
        return;
    }

    setActiveSection(button.dataset.settingsSection);
}

function setActiveSection(sectionId) {
    state.activeSection = sectionId;
    renderSettingsNav();
    renderSettingsSection();

    if (state.settings.remember_settings_section) {
        scheduleSectionPersistence();
    }
}

function scheduleSectionPersistence() {
    window.clearTimeout(sectionPersistTimer);
    sectionPersistTimer = window.setTimeout(() => {
        persistSettings({ last_section: state.activeSection }, { silent: true, rerender: false });
    }, 180);
}

function handleSettingsBodyClick(event) {
    const themeButton = event.target.closest("[data-setting-theme]");
    if (themeButton) {
        persistSettings({ theme: themeButton.dataset.settingTheme }, { message: "Тема сохранена" });
        return;
    }

    const customModeButton = event.target.closest("[data-setting-custom-mode]");
    if (customModeButton) {
        persistSettings(
            {
                theme: "custom",
                custom_theme_mode: customModeButton.dataset.settingCustomMode,
            },
            { message: "Основа пользовательской темы сохранена" }
        );
        return;
    }

    const resolutionButton = event.target.closest("[data-setting-resolution]");
    if (resolutionButton) {
        persistSettings(
            { resolution: resolutionButton.dataset.settingResolution },
            { message: "Разрешение сохранено", applyWindow: true }
        );
        return;
    }

    const actionButton = event.target.closest("[data-action]");
    if (!actionButton) {
        return;
    }

    const action = actionButton.dataset.action;
    if (action === "reset-binds") {
        resetToDefaults();
    } else if (action === "reset-appearance") {
        persistSettings(
            {
                theme: "light",
                custom_theme_mode: DEFAULT_SETTINGS.custom_theme_mode,
                custom_colors: structuredCloneSafe(DEFAULT_SETTINGS.custom_colors),
                compact_mode: DEFAULT_SETTINGS.compact_mode,
                animations: DEFAULT_SETTINGS.animations,
                show_descriptions: DEFAULT_SETTINGS.show_descriptions,
            },
            { message: "Оформление возвращено к значениям по умолчанию" }
        );
    } else if (action === "restore-window-defaults") {
        persistSettings(
            {
                resolution: DEFAULT_SETTINGS.resolution,
                ui_scale: DEFAULT_SETTINGS.ui_scale,
            },
            { message: "Размер и масштаб возвращены к стандартным значениям", applyWindow: true }
        );
    }
}

function handleSettingsBodyChange(event) {
    const checkbox = event.target.closest("[data-setting-bool]");
    if (checkbox) {
        animateToggleCard(checkbox);
        const key = checkbox.dataset.settingBool;
        persistSettings({ [key]: checkbox.checked }, { message: "Настройка сохранена" });
        return;
    }

    const colorInput = event.target.closest("[data-setting-color]");
    if (colorInput) {
        persistSettings(
            {
                custom_colors: {
                    [colorInput.dataset.settingColor]: colorInput.value,
                },
            },
            { message: "Пользовательские цвета сохранены" }
        );
        return;
    }

    const rangeInput = event.target.closest("[data-setting-range]");
    if (rangeInput) {
        persistSettings(
            { [rangeInput.dataset.settingRange]: Number(rangeInput.value) },
            { message: "Масштаб сохранен" }
        );
    }
}

function handleSettingsBodyInput(event) {
    const rangeInput = event.target.closest("[data-setting-range]");
    if (rangeInput) {
        const nextScale = Number(rangeInput.value);
        state.settings = mergeSettings({ ui_scale: nextScale });
        applySettingsToView();
        updateHeroBadges();

        const valueNode = document.getElementById("uiScaleValue");
        if (valueNode) {
            valueNode.textContent = `${nextScale}%`;
        }
    }

    const colorInput = event.target.closest("[data-setting-color]");
    if (colorInput) {
        state.settings = mergeSettings({
            custom_colors: {
                [colorInput.dataset.settingColor]: colorInput.value,
            },
        });
        applySettingsToView();
        updateHeroBadges();

        const valueNode = settingsBody.querySelector(`[data-color-value="${colorInput.dataset.settingColor}"]`);
        if (valueNode) {
            valueNode.textContent = colorInput.value.toUpperCase();
        }
    }
}

async function persistSettings(patch, options = {}) {
    const {
        message = "Настройки сохранены",
        silent = false,
        applyWindow = false,
        rerender = true,
    } = options;

    state.settings = mergeSettings(patch);
    if (rerender) {
        refreshForSettingsChange();
    } else {
        applySettingsToView();
        updateHeroBadges();
        renderActions();
    }

    if (!silent) {
        setStatus("Сохраняем settings.json...", "pending");
    }

    try {
        const payload = await eel.save_settings(state.settings)();
        syncSettings(payload);
        await loadRuntimeStatus();
        refreshForSettingsChange();
        if (state.settingsOpen) {
            renderSettingsNav();
        }

        if (applyWindow) {
            applyWindowResolution();
        }

        if (!silent) {
            refreshRuntimeStatusMessage(message);
        }
    } catch (error) {
        console.error(error);
        if (!silent) {
            setStatus("Не удалось сохранить settings.json", "error");
        }
    }
}

function refreshForSettingsChange() {
    applySettingsToView();
    updateHeroBadges();
    renderActions();
    if (state.settingsOpen) {
        renderSettingsSection();
    }
}

function applyWindowResolution() {
    const option = state.resolutionOptions.find((item) => item.id === state.settings.resolution);
    if (!option) {
        return;
    }

    try {
        const frameWidth = Math.max(0, window.outerWidth - window.innerWidth);
        const frameHeight = Math.max(0, window.outerHeight - window.innerHeight);
        window.resizeTo(option.width + frameWidth, option.height + frameHeight);
    } catch (error) {
        console.warn("Resize was blocked", error);
    }
}

function animateToggleCard(input) {
    const card = input.closest(".toggle-card");
    if (!card) {
        return;
    }

    card.classList.remove("is-toggled");
    window.requestAnimationFrame(() => {
        card.classList.add("is-toggled");
        window.setTimeout(() => card.classList.remove("is-toggled"), 360);
    });
}

function applySettingsToView() {
    const palette = getThemePalette(state.settings);
    const root = document.documentElement;

    Object.entries(palette).forEach(([key, value]) => {
        root.style.setProperty(key, value);
    });

    root.style.setProperty("--ui-scale", `${state.settings.ui_scale / 100}`);
    document.body.classList.toggle("compact-mode", state.settings.compact_mode);
    document.body.classList.toggle("hide-descriptions", !state.settings.show_descriptions);
    document.body.classList.toggle("reduce-motion", !state.settings.animations);

    if (themeColorMeta) {
        themeColorMeta.setAttribute("content", palette["--button"]);
    }
}

function updateHeroBadges() {
    themeBadge.textContent = getThemeDisplayName(state.settings);
    resolutionBadge.textContent = getResolutionLabel(state.settings.resolution);
}

function getDuplicateBindings() {
    const duplicates = new Set();
    const counts = new Map();

    Object.values(state.bindings).forEach((binding) => {
        const key = (binding || "").trim();
        if (!key) {
            return;
        }

        counts.set(key, (counts.get(key) || 0) + 1);
    });

    counts.forEach((count, binding) => {
        if (count > 1) {
            duplicates.add(binding);
        }
    });

    return duplicates;
}

function mergeSettings(patch) {
    return {
        ...state.settings,
        ...patch,
        custom_colors: {
            ...(state.settings.custom_colors || {}),
            ...(patch.custom_colors || {}),
        },
    };
}

function formatBinding(event) {
    const primary = getPrimaryKey(event);
    if (!primary) {
        return "";
    }

    if (!state.settings.allow_combinations) {
        return primary;
    }

    const parts = [];
    if (event.ctrlKey) {
        parts.push("Ctrl");
    }
    if (event.altKey) {
        parts.push("Alt");
    }
    if (event.shiftKey) {
        parts.push("Shift");
    }
    if (event.metaKey) {
        parts.push("Win");
    }

    parts.push(primary);
    return parts.join("+");
}

function getPrimaryKey(event) {
    const codeMap = {
        NumpadMultiply: "Numpad*",
        NumpadAdd: "Numpad+",
        NumpadSubtract: "Numpad-",
        PageUp: "PgUp",
        PageDown: "PgDn",
        Escape: "Esc",
        Space: "Space",
        ArrowUp: "ArrowUp",
        ArrowDown: "ArrowDown",
        ArrowLeft: "ArrowLeft",
        ArrowRight: "ArrowRight",
        Backquote: "`",
        Minus: "-",
        Equal: "=",
        BracketLeft: "[",
        BracketRight: "]",
        Backslash: "\\",
        Semicolon: ";",
        Quote: "'",
        Comma: ",",
        Period: ".",
        Slash: "/",
    };

    if (codeMap[event.code]) {
        return codeMap[event.code];
    }

    if (event.code.startsWith("Key")) {
        return event.code.slice(3).toUpperCase();
    }

    if (event.code.startsWith("Digit")) {
        return event.code.slice(5);
    }

    if (/^Numpad\d$/.test(event.code)) {
        return event.code;
    }

    if (/^F\d{1,2}$/.test(event.code)) {
        return event.code;
    }

    const keyMap = {
        " ": "Space",
        Insert: "Insert",
        Delete: "Delete",
        Home: "Home",
        End: "End",
        Tab: "Tab",
        Enter: "Enter",
        Backspace: "Backspace",
    };

    if (keyMap[event.key]) {
        return keyMap[event.key];
    }

    const modifiers = ["Control", "Shift", "Alt", "Meta"];
    if (modifiers.includes(event.key)) {
        return "";
    }

    if (event.key && event.key.length === 1) {
        return event.key.toUpperCase();
    }

    return event.key || "";
}

function getThemePalette(settings) {
    const primary = settings.custom_colors.primary || DEFAULT_SETTINGS.custom_colors.primary;
    const secondary = settings.custom_colors.secondary || DEFAULT_SETTINGS.custom_colors.secondary;
    const customThemeMode = settings.custom_theme_mode === "dark" ? "dark" : "light";

    if (settings.theme === "dark") {
        return {
            "--accent-primary": "#ffb07d",
            "--accent-secondary": "#7fb4ff",
            "--accent-primary-soft": "rgba(255, 176, 125, 0.18)",
            "--accent-primary-medium": "rgba(255, 176, 125, 0.34)",
            "--accent-secondary-soft": "rgba(127, 180, 255, 0.18)",
            "--accent-secondary-medium": "rgba(127, 180, 255, 0.34)",
            "--bg-start": "#151412",
            "--bg-mid": "#1b1a17",
            "--bg-end": "#22201c",
            "--panel": "rgba(30, 28, 25, 0.84)",
            "--panel-strong": "rgba(39, 35, 31, 0.92)",
            "--panel-soft": "rgba(44, 40, 35, 0.8)",
            "--panel-border": "rgba(255, 255, 255, 0.08)",
            "--text": "#f5efe7",
            "--muted": "#c0b5a8",
            "--button": "#f4ede5",
            "--button-text": "#171513",
            "--button-hover": "#fff8ef",
            "--shadow": "0 24px 80px rgba(0, 0, 0, 0.34)",
            "--ok": "#5ad2a6",
            "--pending": "#ffbc66",
            "--error": "#ff8f99",
            "--glow-primary": "rgba(255, 176, 125, 0.16)",
            "--glow-secondary": "rgba(127, 180, 255, 0.15)",
            "--overlay": "rgba(0, 0, 0, 0.54)",
        };
    }

    if (settings.theme === "custom") {
        if (customThemeMode === "dark") {
            return {
                "--accent-primary": mixHex(primary, "#FFFFFF", 0.12),
                "--accent-secondary": mixHex(secondary, "#FFFFFF", 0.1),
                "--accent-primary-soft": withAlpha(primary, 0.18),
                "--accent-primary-medium": withAlpha(primary, 0.34),
                "--accent-secondary-soft": withAlpha(secondary, 0.18),
                "--accent-secondary-medium": withAlpha(secondary, 0.34),
                "--bg-start": mixHex(primary, "#141210", 0.88),
                "--bg-mid": mixHex(secondary, "#171513", 0.84),
                "--bg-end": mixHex(primary, "#1d1a17", 0.9),
                "--panel": "rgba(26, 23, 21, 0.86)",
                "--panel-strong": "rgba(36, 32, 29, 0.94)",
                "--panel-soft": "rgba(44, 40, 36, 0.82)",
                "--panel-border": "rgba(255, 255, 255, 0.08)",
                "--text": "#f5efe7",
                "--muted": "#c8bdb0",
                "--button": mixHex(primary, "#0d0c0b", 0.5),
                "--button-text": "#fffaf3",
                "--button-hover": mixHex(primary, "#000000", 0.38),
                "--shadow": `0 24px 80px ${withAlpha(primary, 0.18)}`,
                "--ok": "#5ad2a6",
                "--pending": "#ffbc66",
                "--error": "#ff8f99",
                "--glow-primary": withAlpha(primary, 0.18),
                "--glow-secondary": withAlpha(secondary, 0.16),
                "--overlay": "rgba(0, 0, 0, 0.56)",
            };
        }

        return {
            "--accent-primary": primary,
            "--accent-secondary": secondary,
            "--accent-primary-soft": withAlpha(primary, 0.18),
            "--accent-primary-medium": withAlpha(primary, 0.34),
            "--accent-secondary-soft": withAlpha(secondary, 0.18),
            "--accent-secondary-medium": withAlpha(secondary, 0.34),
            "--bg-start": mixHex(primary, "#fbf5ee", 0.14),
            "--bg-mid": mixHex(secondary, "#efe4d3", 0.16),
            "--bg-end": mixHex(primary, "#fcfaf6", 0.08),
            "--panel": "rgba(255, 251, 246, 0.78)",
            "--panel-strong": "rgba(255, 255, 255, 0.92)",
            "--panel-soft": "rgba(255, 255, 255, 0.62)",
            "--panel-border": "rgba(32, 24, 18, 0.1)",
            "--text": "#201c18",
            "--muted": "#5d5349",
            "--button": mixHex(primary, "#1f1b18", 0.24),
            "--button-text": "#fffaf3",
            "--button-hover": mixHex(primary, "#120f0d", 0.34),
            "--shadow": `0 24px 80px ${withAlpha(primary, 0.14)}`,
            "--ok": "#197659",
            "--pending": "#9a5b16",
            "--error": "#9b2d3d",
            "--glow-primary": withAlpha(primary, 0.22),
            "--glow-secondary": withAlpha(secondary, 0.2),
            "--overlay": "rgba(20, 16, 14, 0.42)",
        };
    }

    return {
        "--accent-primary": DEFAULT_SETTINGS.custom_colors.primary,
        "--accent-secondary": DEFAULT_SETTINGS.custom_colors.secondary,
        "--accent-primary-soft": "rgba(255, 138, 91, 0.18)",
        "--accent-primary-medium": "rgba(255, 138, 91, 0.28)",
        "--accent-secondary-soft": "rgba(102, 147, 255, 0.18)",
        "--accent-secondary-medium": "rgba(102, 147, 255, 0.32)",
        "--bg-start": "#f9f2e8",
        "--bg-mid": "#f0e2cc",
        "--bg-end": "#f7f1e8",
        "--panel": "rgba(255, 251, 245, 0.78)",
        "--panel-strong": "rgba(255, 255, 255, 0.9)",
        "--panel-soft": "rgba(255, 255, 255, 0.56)",
        "--panel-border": "rgba(32, 24, 18, 0.1)",
        "--text": "#201c18",
        "--muted": "#5d5349",
        "--button": "#201c18",
        "--button-text": "#fbf6ef",
        "--button-hover": "#3a3028",
        "--shadow": "0 24px 80px rgba(58, 38, 22, 0.12)",
        "--ok": "#197659",
        "--pending": "#9a5b16",
        "--error": "#9b2d3d",
        "--glow-primary": "rgba(255, 148, 85, 0.22)",
        "--glow-secondary": "rgba(102, 147, 255, 0.2)",
        "--overlay": "rgba(20, 16, 14, 0.38)",
    };
}

function getThemeTitle(themeId) {
    return (
        state.themeOptions.find((option) => option.id === themeId)?.title ||
        themeId ||
        "Светлая"
    );
}

function getThemeDisplayName(settings) {
    if (settings.theme === "custom") {
        return settings.custom_theme_mode === "dark"
            ? "Пользовательская темная тема"
            : "Пользовательская светлая тема";
    }

    return `${getThemeTitle(settings.theme)} тема`;
}

function getResolutionLabel(resolutionId) {
    const option = state.resolutionOptions.find((item) => item.id === resolutionId);
    return option ? `${option.width} x ${option.height}` : "1000 x 700";
}

function setStatus(message, mode) {
    statusText.textContent = message;
    statusCard.classList.remove("is-saved", "is-pending", "is-error");

    if (mode === "saved") {
        statusCard.classList.add("is-saved");
    } else if (mode === "pending") {
        statusCard.classList.add("is-pending");
    } else if (mode === "error") {
        statusCard.classList.add("is-error");
    }
}

function refreshRuntimeStatusMessage(successMessage = "Все готово к работе") {
    const errors = Object.entries(state.runtimeStatus?.hotkeys?.errors || {});
    if (!errors.length) {
        setStatus(successMessage, "saved");
        return;
    }

    const labels = errors
        .map(([actionId]) => state.actions.find((action) => action.id === actionId)?.title || actionId)
        .slice(0, 2);
    const moreCount = Math.max(0, errors.length - labels.length);
    const suffix = moreCount > 0 ? ` и ещё ${moreCount}` : "";
    setStatus(`Не удалось зарегистрировать: ${labels.join(", ")}${suffix}`, "error");
}


function structuredCloneSafe(value) {
    return JSON.parse(JSON.stringify(value));
}

function hexToRgb(hex) {
    const clean = (hex || "#000000").replace("#", "");
    return {
        r: Number.parseInt(clean.slice(0, 2), 16),
        g: Number.parseInt(clean.slice(2, 4), 16),
        b: Number.parseInt(clean.slice(4, 6), 16),
    };
}

function rgbToHex(r, g, b) {
    return `#${[r, g, b].map((value) => value.toString(16).padStart(2, "0")).join("")}`.toUpperCase();
}

function mixHex(a, b, ratio) {
    const left = hexToRgb(a);
    const right = hexToRgb(b);
    const mix = (first, second) => Math.round(first + (second - first) * ratio);
    return rgbToHex(mix(left.r, right.r), mix(left.g, right.g), mix(left.b, right.b));
}

function withAlpha(hex, alpha) {
    const color = hexToRgb(hex);
    return `rgba(${color.r}, ${color.g}, ${color.b}, ${alpha})`;
}

function escapeHtml(value) {
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
}
