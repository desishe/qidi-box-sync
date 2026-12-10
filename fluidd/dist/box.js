/*!
 * QIDI Box Sync: Fluidd patch for QIDI Q2 (Box panel, print dialog)
 * SPDX-License-Identifier: GPL-3.0-or-later AND AGPL-3.0-only
 *
 * Includes normalizeComponent from @vitejs/plugin-vue2,
 * MIT License, Copyright (c) 2019-present, Yuxi (Evan) You and contributors
 * Includes color names from OrcaSlicer 2.5.2
 * (resources/web/dialog/ColorPickerDialog/palettes.js, ru translation), AGPL-3.0
 */
(function() {
  "use strict";
  const fluidd = {
    root: null,
    // Карточка Fluidd (CollapsableCard) - конструктор с живого экземпляра на странице
    card: null,
    // Список пластиков с принтера: { db: { производитель: [ пластик, ... ] } }; null - грузится, false - нет
    state: null
  };
  function mergeDeep(target, source) {
    Object.keys(source).forEach((key) => {
      const value = source[key];
      if (value && typeof value === "object" && !Array.isArray(value) && target[key] && typeof target[key] === "object" && !Array.isArray(target[key])) {
        mergeDeep(target[key], value);
      } else {
        fluidd.root.$set(target, key, value);
      }
    });
  }
  function loadController() {
    fetch((fluidd.root.$store.state.config.apiUrl || "") + "/printer/objects/query?multi_color_controller", { cache: "no-store" }).then((response) => response.ok ? response.json() : Promise.reject(response.status)).then((json) => {
      fluidd.state.controller = json.result.status.multi_color_controller;
    }).catch((e) => {
      console.log(e);
    });
  }
  function watchController() {
    const store = fluidd.root.$store;
    loadController();
    store.subscribe((mutation) => {
      var _a;
      if (mutation.type === "printer/setSocketNotify" && ((_a = mutation.payload) == null ? void 0 : _a.key) === "multi_color_controller" && fluidd.state.controller) {
        mergeDeep(fluidd.state.controller, mutation.payload.payload);
      }
    });
    store.watch((state) => {
      var _a;
      return (_a = state.printer.printer.webhooks) == null ? void 0 : _a.state;
    }, (value) => {
      if (value === "ready") {
        loadController();
      }
    });
  }
  function controller(printer) {
    return fluidd.state.controller || printer.multi_color_controller || {};
  }
  function slotLabel(n, vm) {
    return n === 16 ? vm.$t("qidi_box_sync.external") : Math.floor(n / 4 + 1) + String.fromCharCode(n % 4 + 65);
  }
  function slotInfo(printer, n) {
    var _a, _b, _c, _d, _e, _f, _g;
    let info = null;
    if (n === 16) {
      info = (_a = controller(printer).extra) == null ? void 0 : _a.filament_info;
    } else {
      info = (_e = (_d = (_c = (_b = printer.box_extras) == null ? void 0 : _b.boxes) == null ? void 0 : _c[Math.floor(n / 4)]) == null ? void 0 : _d.filament_info) == null ? void 0 : _e[n % 4];
    }
    info = info || {};
    const present = n === 16 || ((_f = printer["box_stepper slot" + n]) == null ? void 0 : _f.runout_button) === 0;
    return {
      n,
      code: info.filament_id || "",
      vendor: info.vendor_str || "",
      filament: info.filament_str || "",
      type: info.filament_type || "",
      colors: (info.color_rgb_str || []).map((c) => "#" + String(c).replace("#", "").toUpperCase()),
      maxTemp: info.max_temp,
      present,
      loaded: ((_g = printer.box_extras) == null ? void 0 : _g.loaded_slot) === "slot" + n
    };
  }
  function boxBusy(printer) {
    const operation = controller(printer).operation || {};
    return !!(operation.box_button_state || operation.operate_state);
  }
  function slotLocked(printer) {
    var _a;
    return ((_a = printer.print_stats) == null ? void 0 : _a.state) === "printing" || boxBusy(printer);
  }
  function loadDb() {
    fetch((fluidd.root.$store.state.config.apiUrl || "") + "/server/files/config/.qidi_filaments/filament-0.4.json", { cache: "no-store" }).then((response) => response.ok ? response.json() : Promise.reject(response.status)).then((json) => {
      let db = {};
      let codes = {};
      Object.keys(json).forEach((key) => {
        const vendor = json[key].filament_vendor || key.split(" ")[0];
        if (key.indexOf(vendor + " ") === 0) {
          (db[vendor] = db[vendor] || []).push(key.slice(vendor.length + 1));
        }
        codes[key] = json[key].filament_id;
      });
      fluidd.state.codes = codes;
      fluidd.state.db = db;
    }).catch((e) => {
      console.log(e);
      fluidd.state.db = false;
    });
  }
  function clean(value) {
    return String(value).replace(/['"\\#;*\r\n]/g, "");
  }
  function sendGcode(script) {
    fluidd.root.$store.dispatch("console/onAddConsoleEntry", { message: script, type: "command" });
    fluidd.root.$socket.emit("printer.gcode.script", { dispatch: "console/onGcodeScript", params: { script } });
  }
  function slotInHead(printer, n) {
    const box2 = controller(printer).box || {};
    return box2.b_endstop_state === 0 && box2.last_load_slot === "slot" + n;
  }
  function headSlot(printer) {
    const box2 = controller(printer).box || {};
    const n = parseInt(String(box2.last_load_slot).replace("slot", ""), 10);
    return box2.b_endstop_state === 0 && n >= 0 && n < 16 ? n : null;
  }
  function hubEmpty(printer) {
    var _a;
    return ((_a = controller(printer).box) == null ? void 0 : _a.b_endstop_state) !== 0;
  }
  function slotCommand(command, n) {
    sendGcode(command + " SLOT=" + n);
  }
  function updateFilament(n, color, vendor, filament) {
    sendGcode("UPDATE_FILAMENT_INFORMATION SLOT=" + n + " COLOR='" + color + "' VENDOR='" + clean(vendor) + "' FILAMENT='" + clean(filament) + "'");
  }
  const box$1 = "Box";
  const external$1 = "Внешняя";
  const empty$1 = "нет прутка";
  const loaded$1 = "в голове";
  const temp$1 = "заправка до {temp} °C";
  const busy$1 = "Идёт операция Box: слот {slot}";
  const apply$1 = "Применить";
  const cancel$1 = "Отмена";
  const ok$1 = "ОК";
  const yes$1 = "Да";
  const readTag$1 = "Перечитать";
  const eject$1 = "Извлечь";
  const tipLoad$1 = "Заправить пруток {slot} в голову: нагрев до {temp} °C и прочистка у лотка";
  const tipLoadSwap$1 = "Заменить в голове пруток {head} на {slot}: {head} отрежется и уйдёт в Box, нагрев до {temp} °C";
  const tipUnload$1 = "Отрезать пруток {slot} и вытянуть его из головы обратно в Box";
  const tipEject$1 = "Отрезать пруток {slot} и вытянуть его из слота";
  const tipTag$1 = "Прочитать метку катушки {slot}: Box прокрутит катушку назад";
  const whyPrinting$1 = "Во время печати недоступно";
  const whyBusy$1 = "Идёт операция Box - дождитесь окончания";
  const whyEmpty$1 = "В слоте {slot} нет прутка";
  const whyInHead$1 = "Пруток {slot} уже в голове";
  const whyNotInHead$1 = "Пруток {slot} не в голове - выгружать нечего";
  const whyHub$1 = "Метку можно прочитать, когда в хабе нет прутка";
  const confirmLoad$1 = "Загрузить {slot}: сопло нагреется до {temp} °C, голова уедет к лотку и прочистится. Продолжить?";
  const confirmLoadSwap$1 = "Загрузить {slot}: пруток {head} в голове будет отрезан и убран в Box, сопло нагреется до {temp} °C, голова уедет к лотку и прочистится. Продолжить?";
  const confirmUnload$1 = "Выгрузить {slot}: сопло нагреется, пруток будет отрезан и вытянут обратно в Box. Продолжить?";
  const confirmEject$1 = "Извлечь пруток из {slot}: сопло нагреется, пруток будет отрезан и вытянут из слота. Продолжить?";
  const noDb$1 = "Нет списка пластиков с принтера (ссылка .qidi_filaments) - менять пластик нельзя";
  const notApplied$1 = "Принтер не принял изменение - ответ в консоли";
  const locked$1 = "Во время печати и операций Box пластик слота не меняется";
  const screenColors$1 = "Цвета экрана";
  const basicColors$1 = "Основные цвета";
  const orcaColors$1 = "Палитра Orca";
  const recent$1 = "Недавние";
  const loading$1 = "Читаю сведения файла…";
  const metaFailed$1 = "Не удалось прочитать сведения файла за 15 с - печать не запущена";
  const plate$1 = "Пластина: {n}";
  const time$1 = "Время: {value}";
  const weight$1 = "Расход: {g} г";
  const minutes$1 = "{m} мин";
  const hoursMinutes$1 = "{h} ч {m} мин";
  const source_meta$1 = "Пластики файла ({list}) - из сведений файла";
  const source_footer$1 = "Пластики файла ({list}) - по расходу пластиков в конце файла";
  const source_tcodes$1 = "Пластики файла ({list}) - по командам смены инструмента в файле";
  const source_start$1 = "Пластик файла ({list}) - по строке PRINT_START: его Box заправит на старте";
  const startAdded$1 = "T{n} - по строке PRINT_START: с него начинается печать, Box заправит его на старте";
  const noStart$1 = "В файле нет строки PRINT_START: Box на старте ничего не заправит, до первой команды T печать пойдёт тем прутком, что сейчас в голове.";
  const noStartNoTools$1 = "В файле нет ни строки PRINT_START, ни команд T: Box ничего не заправит, печать пойдёт тем прутком, что сейчас в голове. Слоты не назначаются.";
  const noInfo$1 = "Не удалось определить, какие пластики использует файл: в нём нет сведений о пластиках. Выберите слот сами.";
  const noTools$1 = "Не удалось определить, какие пластики использует файл: в сведениях нет списка пластиков. Выберите слот сами.";
  const fixedWarn$1 = "В файле свои назначения слотов ({list}): при печати они выполнятся и заменят выбор, поэтому здесь не меняются.";
  const unknownFilament$1 = "пластик в файле не указан";
  const nowInSlot$1 = "сейчас в value_t{n}: {slot}";
  const chooseSlot$1 = "- выберите слот -";
  const needSlots$1 = "Выберите слот для каждого пластика";
  const printAnyway$1 = "Всё равно печатать";
  const typeMismatch$1 = "Тип не совпадает: {list}. Печатать так?";
  const howFixedEmpty$1 = "Слот {slot} задан в самом файле, но в нём нет прутка";
  const how_byCode$1 = "Слот {slot} найден по коду пластика {code}";
  const how_byCodeNearest$1 = "По коду пластика {code} подходят слоты: {count}, выбран {slot} - ближайший по цвету";
  const how_byType$1 = "Кода этого профиля нет в базе принтера или в Box - слот {slot} подобран по типу {type}";
  const how_byTypeNearest$1 = "Кода этого профиля нет в базе принтера или в Box - по типу {type} подходят слоты: {count}, выбран {slot} - ближайший по цвету";
  const how_tie$1 = "Одинаково подходят {slots} (один цвет) - выберите слот сами";
  const how_none$1 = "В Box нет слота с этим пластиком или типом {type} - выберите слот";
  const how_manual$1 = "Слот {slot} выбран вручную";
  const how_fixed$1 = "Слот {slot} задан в самом файле";
  const how_unknown$1 = "Пластик в файле не указан - выберите слот";
  const ru = {
    box: box$1,
    external: external$1,
    empty: empty$1,
    loaded: loaded$1,
    temp: temp$1,
    busy: busy$1,
    apply: apply$1,
    cancel: cancel$1,
    ok: ok$1,
    yes: yes$1,
    readTag: readTag$1,
    eject: eject$1,
    tipLoad: tipLoad$1,
    tipLoadSwap: tipLoadSwap$1,
    tipUnload: tipUnload$1,
    tipEject: tipEject$1,
    tipTag: tipTag$1,
    whyPrinting: whyPrinting$1,
    whyBusy: whyBusy$1,
    whyEmpty: whyEmpty$1,
    whyInHead: whyInHead$1,
    whyNotInHead: whyNotInHead$1,
    whyHub: whyHub$1,
    confirmLoad: confirmLoad$1,
    confirmLoadSwap: confirmLoadSwap$1,
    confirmUnload: confirmUnload$1,
    confirmEject: confirmEject$1,
    noDb: noDb$1,
    notApplied: notApplied$1,
    locked: locked$1,
    screenColors: screenColors$1,
    basicColors: basicColors$1,
    orcaColors: orcaColors$1,
    recent: recent$1,
    loading: loading$1,
    metaFailed: metaFailed$1,
    plate: plate$1,
    time: time$1,
    weight: weight$1,
    minutes: minutes$1,
    hoursMinutes: hoursMinutes$1,
    source_meta: source_meta$1,
    source_footer: source_footer$1,
    source_tcodes: source_tcodes$1,
    source_start: source_start$1,
    startAdded: startAdded$1,
    noStart: noStart$1,
    noStartNoTools: noStartNoTools$1,
    noInfo: noInfo$1,
    noTools: noTools$1,
    fixedWarn: fixedWarn$1,
    unknownFilament: unknownFilament$1,
    nowInSlot: nowInSlot$1,
    chooseSlot: chooseSlot$1,
    needSlots: needSlots$1,
    printAnyway: printAnyway$1,
    typeMismatch: typeMismatch$1,
    howFixedEmpty: howFixedEmpty$1,
    how_byCode: how_byCode$1,
    how_byCodeNearest: how_byCodeNearest$1,
    how_byType: how_byType$1,
    how_byTypeNearest: how_byTypeNearest$1,
    how_tie: how_tie$1,
    how_none: how_none$1,
    how_manual: how_manual$1,
    how_fixed: how_fixed$1,
    how_unknown: how_unknown$1
  };
  const box = "Box";
  const external = "External";
  const empty = "no filament";
  const loaded = "in toolhead";
  const temp = "loads at up to {temp} °C";
  const busy = "Box operation in progress: slot {slot}";
  const apply = "Apply";
  const cancel = "Cancel";
  const ok = "OK";
  const yes = "Yes";
  const readTag = "Re-read";
  const eject = "Eject";
  const tipLoad = "Load the {slot} filament into the toolhead: heats to {temp} °C and purges at the chute";
  const tipLoadSwap = "Replace {head} in the toolhead with {slot}: {head} is cut and returned to the Box, heats to {temp} °C";
  const tipUnload = "Cut the {slot} filament and pull it from the toolhead back into the Box";
  const tipEject = "Cut the {slot} filament and pull it out of the slot";
  const tipTag = "Read the {slot} spool tag: the Box turns the spool backwards";
  const whyPrinting = "Not available while printing";
  const whyBusy = "A Box operation is in progress - wait for it to finish";
  const whyEmpty = "No filament in slot {slot}";
  const whyInHead = "The {slot} filament is already in the toolhead";
  const whyNotInHead = "The {slot} filament is not in the toolhead - nothing to unload";
  const whyHub = "The tag can be read when the hub is empty";
  const confirmLoad = "Load {slot}: the nozzle heats to {temp} °C, the toolhead moves to the chute and purges. Continue?";
  const confirmLoadSwap = "Load {slot}: the {head} filament in the toolhead is cut and pulled back into the Box, the nozzle heats to {temp} °C, the toolhead moves to the chute and purges. Continue?";
  const confirmUnload = "Unload {slot}: the nozzle heats, the filament is cut and pulled back into the Box. Continue?";
  const confirmEject = "Eject the filament from {slot}: the nozzle heats, the filament is cut and pulled out of the slot. Continue?";
  const noDb = "No filament list from the printer (.qidi_filaments link) - the filament cannot be changed";
  const notApplied = "The printer did not accept the change - see the console";
  const locked = "The slot filament cannot be changed while printing or during a Box operation";
  const screenColors = "Screen colours";
  const basicColors = "Basic Colors";
  const orcaColors = "Orca Palette";
  const recent = "Recent";
  const loading = "Reading the file details…";
  const metaFailed = "Could not read the file details within 15 s - the print was not started";
  const plate = "Plate: {n}";
  const time = "Time: {value}";
  const weight = "Filament: {g} g";
  const minutes = "{m} min";
  const hoursMinutes = "{h} h {m} min";
  const source_meta = "File filaments ({list}) - from the file details";
  const source_footer = "File filaments ({list}) - from the filament usage at the end of the file";
  const source_tcodes = "File filaments ({list}) - from the tool change commands in the file";
  const source_start = "File filament ({list}) - from the PRINT_START line: the Box loads it at the start";
  const startAdded = "T{n} - from the PRINT_START line: the print starts with it, the Box loads it at the start";
  const noStart = "The file has no PRINT_START line: the Box loads nothing at the start, and until the first T command the print uses the filament now in the toolhead.";
  const noStartNoTools = "The file has neither a PRINT_START line nor T commands: the Box loads nothing, and the print uses the filament now in the toolhead. No slots are assigned.";
  const noInfo = "Could not tell which filaments the file uses: it has no filament details. Choose the slot yourself.";
  const noTools = "Could not tell which filaments the file uses: the details have no filament list. Choose the slot yourself.";
  const fixedWarn = "The file sets its own slots ({list}): they run when printing and replace the choice, so they cannot be changed here.";
  const unknownFilament = "filament not stated in the file";
  const nowInSlot = "value_t{n} now: {slot}";
  const chooseSlot = "- choose a slot -";
  const needSlots = "Choose a slot for each filament";
  const printAnyway = "Print anyway";
  const typeMismatch = "Type mismatch: {list}. Print like this?";
  const howFixedEmpty = "Slot {slot} is set in the file itself, but it has no filament";
  const how_byCode = "Slot {slot} found by filament code {code}";
  const how_byCodeNearest = "Slots matching filament code {code}: {count}, chose {slot} - the closest colour";
  const how_byType = "This profile's code is not in the printer list or in the Box - slot {slot} chosen by type {type}";
  const how_byTypeNearest = "This profile's code is not in the printer list or in the Box - slots of type {type}: {count}, chose {slot} - the closest colour";
  const how_tie = "{slots} match equally (same colour) - choose the slot yourself";
  const how_none = "No slot in the Box with this filament or type {type} - choose a slot";
  const how_manual = "Slot {slot} chosen manually";
  const how_fixed = "Slot {slot} is set in the file itself";
  const how_unknown = "Filament not stated in the file - choose a slot";
  const en = {
    box,
    external,
    empty,
    loaded,
    temp,
    busy,
    apply,
    cancel,
    ok,
    yes,
    readTag,
    eject,
    tipLoad,
    tipLoadSwap,
    tipUnload,
    tipEject,
    tipTag,
    whyPrinting,
    whyBusy,
    whyEmpty,
    whyInHead,
    whyNotInHead,
    whyHub,
    confirmLoad,
    confirmLoadSwap,
    confirmUnload,
    confirmEject,
    noDb,
    notApplied,
    locked,
    screenColors,
    basicColors,
    orcaColors,
    recent,
    loading,
    metaFailed,
    plate,
    time,
    weight,
    minutes,
    hoursMinutes,
    source_meta,
    source_footer,
    source_tcodes,
    source_start,
    startAdded,
    noStart,
    noStartNoTools,
    noInfo,
    noTools,
    fixedWarn,
    unknownFilament,
    nowInSlot,
    chooseSlot,
    needSlots,
    printAnyway,
    typeMismatch,
    howFixedEmpty,
    how_byCode,
    how_byCodeNearest,
    how_byType,
    how_byTypeNearest,
    how_tie,
    how_none,
    how_manual,
    how_fixed,
    how_unknown
  };
  function normalizeComponent(scriptExports, render, staticRenderFns, functionalTemplate, injectStyles, scopeId, moduleIdentifier, shadowMode) {
    var options = typeof scriptExports === "function" ? scriptExports.options : scriptExports;
    if (render) {
      options.render = render;
      options.staticRenderFns = staticRenderFns;
      options._compiled = true;
    }
    return {
      exports: scriptExports,
      options
    };
  }
  const _sfc_main$7 = {
    name: "SpoolIcon",
    props: {
      info: { type: Object },
      dark: { type: Boolean }
    },
    data() {
      return { body: "M16 9 H46 A8 33 0 0 1 46 75 H16 Z" };
    },
    computed: {
      // Свой id у каждой катушки: при двух копиях панели на странице (одна скрыта) одинаковые id градиентов
      // браузер берет из скрытой копии, и заливка дисков и намотки пропадает
      id() {
        return "qidi-box-sync-spool-" + this._uid;
      },
      colors() {
        return this.info.present && this.info.colors.length ? this.info.colors : [this.dark ? "#3A3A40" : "#D6D6D6"];
      },
      // Намотка видна от 10 до 46 по X (левый край под передним диском)
      bands() {
        const count = this.colors.length;
        return this.colors.map((color, i) => {
          const a = 10 + 36 * i / count;
          const b = 10 + 36 * (i + 1) / count;
          return { color, d: "M" + a + " 9 H" + b + " A8 33 0 0 1 " + b + " 75 H" + a + " A8 33 0 0 0 " + a + " 9 Z" };
        });
      }
    }
  };
  var _sfc_render$7 = function render() {
    var _vm = this, _c = _vm._self._c;
    return _c("svg", { attrs: { "viewBox": "0 0 64 84", "width": "48", "height": "63" } }, [_c("defs", [_c("clipPath", { attrs: { "id": _vm.id + "-clip" } }, [_c("path", { attrs: { "d": _vm.body } })]), _c("linearGradient", { attrs: { "id": _vm.id + "-shade", "x1": "0", "y1": "0", "x2": "0", "y2": "1" } }, [_c("stop", { attrs: { "offset": "0", "stop-color": "#000", "stop-opacity": "0.25" } }), _c("stop", { attrs: { "offset": "0.22", "stop-color": "#FFF", "stop-opacity": "0.35" } }), _c("stop", { attrs: { "offset": "0.45", "stop-color": "#FFF", "stop-opacity": "0" } }), _c("stop", { attrs: { "offset": "1", "stop-color": "#000", "stop-opacity": "0.35" } })], 1), _c("linearGradient", { attrs: { "id": _vm.id + "-disc", "x1": "0", "y1": "0", "x2": "1", "y2": "0" } }, [_c("stop", { attrs: { "offset": "0", "stop-color": "#5A5A60" } }), _c("stop", { attrs: { "offset": "1", "stop-color": "#3A3A40" } })], 1)], 1), _c("ellipse", { attrs: { "cx": "46", "cy": "42", "rx": "9", "ry": "38", "fill": "#2E2E33", "stroke": "#6A6A70" } }), _vm.colors.length === 1 ? [_c("path", { attrs: { "d": _vm.body, "fill": _vm.colors[0] } }), _vm._l([23, 30, 37], function(x) {
      return _c("path", { key: x, attrs: { "d": "M" + x + " 9 A8 33 0 0 1 " + x + " 75", "fill": "none", "stroke": "#000", "stroke-opacity": "0.14" } });
    })] : _c("g", { attrs: { "clip-path": "url(#" + _vm.id + "-clip)" } }, _vm._l(_vm.bands, function(band, i) {
      return _c("path", { key: i, attrs: { "d": band.d, "fill": band.color } });
    }), 0), _c("path", { attrs: { "d": _vm.body, "fill": "url(#" + _vm.id + "-shade)" } }), _c("ellipse", { attrs: { "cx": "16", "cy": "42", "rx": "10", "ry": "38", "fill": "url(#" + _vm.id + "-disc)", "stroke": "#7A7A80" } }), _c("ellipse", { attrs: { "cx": "16", "cy": "42", "rx": "6", "ry": "23", "fill": "none", "stroke": "#8A8A90", "stroke-opacity": "0.6" } }), _c("ellipse", { attrs: { "cx": "16", "cy": "42", "rx": "3", "ry": "9", "fill": "#1B1B1E", "stroke": "#8A8A90" } })], 2);
  };
  var _sfc_staticRenderFns$7 = [];
  var __component__$7 = /* @__PURE__ */ normalizeComponent(
    _sfc_main$7,
    _sfc_render$7,
    _sfc_staticRenderFns$7
  );
  const SpoolIcon = __component__$7.exports;
  const _sfc_main$6 = {
    name: "BoxSlot",
    components: {
      SpoolIcon
    },
    props: {
      info: { type: Object },
      active: { type: Boolean },
      dark: { type: Boolean },
      primary: { type: String }
    },
    computed: {
      label() {
        return slotLabel(this.info.n, this);
      }
    }
  };
  var _sfc_render$6 = function render() {
    var _vm = this, _c = _vm._self._c;
    return _c("div", { staticClass: "rounded-lg pa-2 text-center", style: {
      width: "88px",
      cursor: "pointer",
      border: "1px solid " + (_vm.active ? _vm.primary : "transparent"),
      background: _vm.active ? _vm.dark ? "rgba(255, 255, 255, 0.05)" : "rgba(0, 0, 0, 0.04)" : "transparent",
      opacity: _vm.info.present ? 1 : 0.5
    }, on: { "click": function($event) {
      return _vm.$emit("select", _vm.info.n);
    } } }, [_c("div", { staticClass: "d-inline-flex align-center justify-center rounded-circle text-caption font-weight-medium", style: {
      minWidth: "28px",
      height: "28px",
      padding: "0 6px",
      border: "1px solid " + (_vm.info.loaded ? _vm.primary : "currentColor"),
      background: _vm.info.loaded ? _vm.primary : "transparent",
      color: _vm.info.loaded ? "#FFFFFF" : "inherit"
    } }, [_vm._v(_vm._s(_vm.info.n === 16 ? "R" : _vm.label))]), _c("div", { staticClass: "my-1" }, [_c("SpoolIcon", { attrs: { "info": _vm.info, "dark": _vm.dark } })], 1), _c("div", { staticClass: "text-caption text-truncate" }, [_vm._v(_vm._s(_vm.info.present ? _vm.info.vendor || "?" : _vm.$t("qidi_box_sync.empty")))]), _c("div", { staticClass: "text-caption font-weight-bold text-truncate" }, [_vm._v(_vm._s(_vm.info.present ? _vm.info.filament || "?" : ""))]), _c("div", { staticClass: "text-caption text--secondary text-truncate" }, [_vm._v(_vm._s(_vm.info.present ? _vm.info.type : ""))])]);
  };
  var _sfc_staticRenderFns$6 = [];
  var __component__$6 = /* @__PURE__ */ normalizeComponent(
    _sfc_main$6,
    _sfc_render$6,
    _sfc_staticRenderFns$6
  );
  const BoxSlot = __component__$6.exports;
  const _sfc_main$5 = {
    name: "FluiddButton",
    props: {
      color: { type: String, default: "btncolor" },
      disabled: { type: Boolean },
      block: { type: Boolean },
      tip: { type: String }
    },
    data() {
      return { hover: false };
    },
    computed: {
      theme() {
        return this.$vuetify.theme.dark ? "theme--dark" : "theme--light";
      }
    }
  };
  var _sfc_render$5 = function render() {
    var _vm = this, _c = _vm._self._c;
    return _c("span", { style: { position: "relative", display: _vm.block ? "block" : "inline-block" }, on: { "mouseenter": function($event) {
      _vm.hover = true;
    }, "mouseleave": function($event) {
      _vm.hover = false;
    } } }, [_c("button", { class: ["v-btn", "v-btn--has-bg", "v-size--small", _vm.theme, _vm.disabled ? "v-btn--disabled" : "v-btn--is-elevated " + _vm.color, { "v-btn--block": _vm.block }], attrs: { "disabled": _vm.disabled, "type": "button" }, on: { "click": function($event) {
      return _vm.$emit("click");
    } } }, [_c("span", { staticClass: "v-btn__content" }, [_vm._t("default")], 2)]), _vm.tip && _vm.hover ? _c("span", { staticClass: "v-tooltip__content menuable__content__active", staticStyle: { "bottom": "calc(100% + 6px)", "left": "50%", "transform": "translateX(-50%)", "width": "max-content", "max-width": "280px", "white-space": "normal", "z-index": "10" } }, [_vm._v(_vm._s(_vm.tip))]) : _vm._e()]);
  };
  var _sfc_staticRenderFns$5 = [];
  var __component__$5 = /* @__PURE__ */ normalizeComponent(
    _sfc_main$5,
    _sfc_render$5,
    _sfc_staticRenderFns$5
  );
  const FluiddButton = __component__$5.exports;
  const _sfc_main$4 = {
    name: "SlotActions",
    components: {
      FluiddButton
    },
    props: {
      info: { type: Object },
      label: { type: String }
    },
    data() {
      return { pendingCommand: null };
    },
    computed: {
      printer() {
        return this.$store.state.printer.printer;
      },
      // Во время печати и операций Box - ничего; на паузе можно, как у QIDI
      blocked() {
        var _a;
        return ((_a = this.printer.print_stats) == null ? void 0 : _a.state) === "printing" || boxBusy(this.printer);
      },
      // Подсказка: у активной кнопки - что она сделает, у погашенной - почему погашена (первая причина по порядку)
      actions() {
        var _a;
        const inHead = slotInHead(this.printer, this.info.n);
        const head = headSlot(this.printer);
        const swap = head !== null && head !== this.info.n;
        const vars = { slot: this.label, temp: this.info.maxTemp || "?", head: swap ? slotLabel(head, this) : "" };
        let common = null;
        if (((_a = this.printer.print_stats) == null ? void 0 : _a.state) === "printing") {
          common = "qidi_box_sync.whyPrinting";
        } else if (boxBusy(this.printer)) {
          common = "qidi_box_sync.whyBusy";
        } else if (!this.info.present) {
          common = "qidi_box_sync.whyEmpty";
        }
        const action = (command, title, own, does, question) => {
          const why = common || own;
          return {
            command,
            title,
            enabled: !why,
            tip: this.$t(why || does, vars),
            question: question ? this.$t(question, vars) : null
          };
        };
        return [
          action(
            "LOAD_FILAMENT_CONTROL",
            this.$t("app.box.btn.load"),
            inHead ? "qidi_box_sync.whyInHead" : null,
            swap ? "qidi_box_sync.tipLoadSwap" : "qidi_box_sync.tipLoad",
            swap ? "qidi_box_sync.confirmLoadSwap" : "qidi_box_sync.confirmLoad"
          ),
          action(
            "UNLOAD_FILAMENT_CONTROL",
            this.$t("app.box.btn.unload"),
            inHead ? null : "qidi_box_sync.whyNotInHead",
            "qidi_box_sync.tipUnload",
            "qidi_box_sync.confirmUnload"
          ),
          action("EJECT_FILAMENT_CONTROL", this.$t("qidi_box_sync.eject"), null, "qidi_box_sync.tipEject", "qidi_box_sync.confirmEject"),
          // Метка - без подтверждения: сопло не греется, крутится только мотор слота
          action("READ_RFID", this.$t("qidi_box_sync.readTag"), hubEmpty(this.printer) ? null : "qidi_box_sync.whyHub", "qidi_box_sync.tipTag", null)
        ];
      },
      // Состояние кнопки берем заново: пока висит вопрос, принтер мог начать печать или операцию Box
      pending() {
        return this.actions.find((a) => a.command === this.pendingCommand) || null;
      }
    },
    watch: {
      "info.n"() {
        this.pendingCommand = null;
      }
    },
    methods: {
      press(a) {
        if (a.question) {
          this.pendingCommand = a.command;
        } else {
          this.run(a);
        }
      },
      run(a) {
        if (a.enabled) {
          slotCommand(a.command, this.info.n);
        }
        this.pendingCommand = null;
      }
    }
  };
  var _sfc_render$4 = function render() {
    var _vm = this, _c = _vm._self._c;
    return _c("div", { staticClass: "mt-3" }, [_c("div", { staticClass: "d-flex flex-wrap", staticStyle: { "gap": "8px" } }, _vm._l(_vm.actions, function(a) {
      return _c("div", { key: a.command, staticStyle: { "width": "calc(50% - 4px)" } }, [_c("FluiddButton", { attrs: { "disabled": !a.enabled, "tip": a.tip, "block": "" }, on: { "click": function($event) {
        return _vm.press(a);
      } } }, [_vm._v(_vm._s(a.title))])], 1);
    }), 0), _vm.pending ? _c("div", { staticClass: "mt-2 pa-2 rounded", staticStyle: { "border-left": "3px solid var(--v-warning-base, #FB8C00)" } }, [_c("div", { staticClass: "text-body-2" }, [_vm._v(_vm._s(_vm.pending.question))]), _c("div", { staticClass: "d-flex mt-2", staticStyle: { "gap": "8px" } }, [_c("FluiddButton", { attrs: { "disabled": !_vm.pending.enabled, "color": "primary" }, on: { "click": function($event) {
      return _vm.run(_vm.pending);
    } } }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.yes")))]), _c("FluiddButton", { on: { "click": function($event) {
      _vm.pendingCommand = null;
    } } }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.cancel")))])], 1)]) : _vm._e()]);
  };
  var _sfc_staticRenderFns$4 = [];
  var __component__$4 = /* @__PURE__ */ normalizeComponent(
    _sfc_main$4,
    _sfc_render$4,
    _sfc_staticRenderFns$4
  );
  const SlotActions = __component__$4.exports;
  const PALETTE = [
    { color: "FAFAFA", ru: "Белый", en: "White" },
    { color: "060606", ru: "Чёрный", en: "Black" },
    { color: "D9E3ED", ru: "Светло-серый", en: "Silver" },
    { color: "5CF30E", ru: "Салатовый", en: "Neon Green" },
    { color: "63E492", ru: "Мятный", en: "Mint" },
    { color: "2850FF", ru: "Синий", en: "Blue" },
    { color: "FF98FE", ru: "Розовый", en: "Pink" },
    { color: "DFD628", ru: "Жёлтый", en: "Yellow" },
    { color: "228332", ru: "Зелёный", en: "Green" },
    { color: "99DEFF", ru: "Голубой", en: "Light Blue" },
    { color: "1714B0", ru: "Тёмно-синий", en: "Deep Blue" },
    { color: "CEC0FE", ru: "Сиреневый", en: "Lavender" },
    { color: "CADF4B", ru: "Жёлто-зелёный", en: "Lime" },
    { color: "1353AB", ru: "Кобальт", en: "Royal Blue" },
    { color: "5EA9FD", ru: "Васильковый", en: "Sky Blue" },
    { color: "A878FF", ru: "Фиолетовый", en: "Purple" },
    { color: "FF7174", ru: "Коралловый", en: "Coral" },
    { color: "FF362D", ru: "Красный", en: "Red" },
    { color: "E2DFCD", ru: "Бежевый", en: "Beige" },
    { color: "898F8B", ru: "Серый", en: "Medium Gray" },
    { color: "6E3812", ru: "Коричневый", en: "Brown" },
    { color: "CAC59F", ru: "Хаки", en: "Khaki" },
    { color: "F28636", ru: "Оранжевый", en: "Orange" },
    { color: "B87F2B", ru: "Тёмно-оранжевый", en: "Dark Orange" }
  ];
  function hexToRgb(hex) {
    return [0, 2, 4].map((i) => parseInt(hex.substr(i, 2), 16));
  }
  function rgbToHex(rgb) {
    return rgb.map((c) => Math.round(c).toString(16).padStart(2, "0")).join("").toUpperCase();
  }
  function rgbToHsv(rgb) {
    const [r, g, b] = rgb.map((c) => c / 255);
    const max = Math.max(r, g, b);
    const d = max - Math.min(r, g, b);
    let h = 0;
    if (d) {
      h = max === r ? (g - b) / d % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
    }
    return { h: (h * 60 + 360) % 360, s: max ? d / max : 0, v: max };
  }
  function hsvToRgb(hsv) {
    const f = (n) => {
      const k = (n + hsv.h / 60) % 6;
      return hsv.v * (1 - hsv.s * Math.max(0, Math.min(k, 4 - k, 1))) * 255;
    };
    return [f(5), f(3), f(1)];
  }
  function rgbToHsl(rgb) {
    const hsv = rgbToHsv(rgb);
    const l = hsv.v * (1 - hsv.s / 2);
    return { h: hsv.h, s: l === 0 || l === 1 ? 0 : (hsv.v - l) / Math.min(l, 1 - l), l };
  }
  function hslToRgb(hsl) {
    const v = hsl.l + hsl.s * Math.min(hsl.l, 1 - hsl.l);
    return hsvToRgb({ h: hsl.h, s: v ? 2 * (1 - hsl.l / v) : 0, v });
  }
  function recentColors() {
    try {
      return JSON.parse(localStorage.getItem("qidi-box-sync-recent")) || [];
    } catch (e) {
      return [];
    }
  }
  function rememberColor(hex) {
    localStorage.setItem("qidi-box-sync-recent", JSON.stringify([hex].concat(recentColors().filter((c) => c !== hex)).slice(0, 12)));
  }
  const ORCA_BASIC = [
    { color: "FF0000", ru: "Красный", en: "Red" },
    { color: "FF8000", ru: "Оранжевый", en: "Orange" },
    { color: "FFFF00", ru: "Жёлтый", en: "Yellow" },
    { color: "80FF00", ru: "Лайм", en: "Lime" },
    { color: "00FF00", ru: "Зелёный", en: "Green" },
    { color: "00FFFF", ru: "Голубой", en: "Cyan" },
    { color: "0000FF", ru: "Синий", en: "Blue" },
    { color: "8000FF", ru: "Пурпурный", en: "Purple" },
    { color: "FF00FF", ru: "Пурпурный", en: "Magenta" },
    { color: "FF8080", ru: "Розовый", en: "Pink" },
    { color: "804000", ru: "Коричневый", en: "Brown" },
    { color: "000000", ru: "Чёрный", en: "Black" },
    { color: "191919", ru: "%90", en: "%90" },
    { color: "333333", ru: "%80", en: "%80" },
    { color: "4C4C4C", ru: "%70", en: "%70" },
    { color: "666666", ru: "%60", en: "%60" },
    { color: "808080", ru: "%50", en: "%50" },
    { color: "999999", ru: "%40", en: "%40" },
    { color: "B3B3B3", ru: "%30", en: "%30" },
    { color: "CCCCCC", ru: "%20", en: "%20" },
    { color: "E6E6E6", ru: "%10", en: "%10" },
    { color: "FFFFFF", ru: "Белый", en: "White" },
    { color: "FF0000", ru: "Красный", en: "Red" },
    { color: "DC143C", ru: "Кармазин", en: "Crimson" },
    { color: "FF4500", ru: "Оранжево-красный", en: "Orange red" },
    { color: "FF6347", ru: "Томатный", en: "Tomato" },
    { color: "FFA500", ru: "Оранжевый", en: "Orange" },
    { color: "FF8C00", ru: "Тёмно-оранжевый", en: "Dark orange" },
    { color: "FFD700", ru: "Золотой", en: "Gold" },
    { color: "DEB887", ru: "Древесный", en: "Burly wood" },
    { color: "FFE4C4", ru: "Бисквитный", en: "Bisque" },
    { color: "FFE4E1", ru: "Туманная роза", en: "Misty rose" },
    { color: "FFFF00", ru: "Жёлтый", en: "Yellow" },
    { color: "FFFFE0", ru: "Светло-жёлтый", en: "Light yellow" },
    { color: "FFFACD", ru: "Лимонный шифон", en: "Lemon chiffon" },
    { color: "F5F5DC", ru: "Бежевый", en: "Beige" },
    { color: "FAFAD2", ru: "Светло-золотисто-жёлтый", en: "Light golden rod yellow" },
    { color: "EEE8AA", ru: "Бледно-золотистый", en: "Pale golden rod" },
    { color: "F0E68C", ru: "Хаки", en: "Khaki" },
    { color: "BDB76B", ru: "Тёмный хаки", en: "Dark khaki" },
    { color: "FFDAB9", ru: "Персиковый мусс", en: "Peach puff" },
    { color: "FFE4B5", ru: "Мокасиновый", en: "Moccasin" },
    { color: "FFEFD5", ru: "Взбитая папайя", en: "Papaya whip" },
    { color: "FFEBCD", ru: "Бланшированный миндаль", en: "Blanched almond" },
    { color: "FAEBD7", ru: "Античный белый", en: "Antique white" },
    { color: "FFDEAD", ru: "Белый навахо", en: "Navajo white" },
    { color: "F5DEB3", ru: "Пшеничный", en: "Wheat" },
    { color: "DAA520", ru: "Золотистый", en: "Golden rod" },
    { color: "D2691E", ru: "Шоколадный", en: "Chocolate" },
    { color: "CD853F", ru: "Перу", en: "Peru" },
    { color: "B22222", ru: "Кирпичный", en: "Fire brick" },
    { color: "A0522D", ru: "Сиена", en: "Sienna" },
    { color: "8B4513", ru: "Седельно-коричневый", en: "Saddle brown" },
    { color: "A52A2A", ru: "Коричневый", en: "Brown" },
    { color: "BC8F8F", ru: "Розово-коричневый", en: "Rosy brown" },
    { color: "FA8072", ru: "Лососевый", en: "Salmon" },
    { color: "FFA07A", ru: "Светло-лососевый", en: "Light salmon" },
    { color: "E9967A", ru: "Тёмно-лососевый", en: "Dark salmon" },
    { color: "F4A460", ru: "Песочно-коричневый", en: "Sandy brown" },
    { color: "FF7F50", ru: "Коралловый", en: "Coral" },
    { color: "F08080", ru: "Светло-коралловый", en: "Light coral" },
    { color: "CD5C5C", ru: "Индийский красный", en: "Indian red" },
    { color: "8B0000", ru: "Тёмно-красный", en: "Dark red" },
    { color: "800000", ru: "Бордовый", en: "Maroon" },
    { color: "ADFF2F", ru: "Зелёно-жёлтый", en: "Green yellow" },
    { color: "9ACD32", ru: "Жёлто-зелёный", en: "Yellow green" },
    { color: "7FFF00", ru: "Шартрез", en: "Chartreuse" },
    { color: "7CFC00", ru: "Зелёный газон", en: "Lawn green" },
    { color: "32CD32", ru: "Зелёный лайм", en: "Lime green" },
    { color: "00FF7F", ru: "Весенний зелёный", en: "Spring green" },
    { color: "00FA9A", ru: "Средний весенний зелёный", en: "Medium spring green" },
    { color: "00FF00", ru: "Лайм", en: "Lime" },
    { color: "008000", ru: "Зелёный", en: "Green" },
    { color: "228B22", ru: "Лесной зелёный", en: "Forest green" },
    { color: "006400", ru: "Тёмно-зелёный", en: "Dark green" },
    { color: "6B8E23", ru: "Тускло-оливковый", en: "Olive drab" },
    { color: "808000", ru: "Оливковый", en: "Olive" },
    { color: "556B2F", ru: "Тёмно-оливковый", en: "Dark olive green" },
    { color: "98FB98", ru: "Бледно-зелёный", en: "Pale green" },
    { color: "90EE90", ru: "Светло-зелёный", en: "Light green" },
    { color: "3CB371", ru: "Средний морской зелёный", en: "Medium sea green" },
    { color: "2E8B57", ru: "Морской зелёный", en: "Sea green" },
    { color: "8FBC8F", ru: "Тёмный морской зелёный", en: "Dark sea green" },
    { color: "5F9EA0", ru: "Кадетский синий", en: "Cadet blue" },
    { color: "66CDAA", ru: "Средний аквамарин", en: "Medium aqua marine" },
    { color: "40E0D0", ru: "Бирюзовый", en: "Turquoise" },
    { color: "48D1CC", ru: "Средне-бирюзовый", en: "Medium turquoise" },
    { color: "00CED1", ru: "Тёмно-бирюзовый", en: "Dark turquoise" },
    { color: "AFEEEE", ru: "Бледно-бирюзовый", en: "Pale turquoise" },
    { color: "00FFFF", ru: "Аква", en: "Aqua" },
    { color: "00FFFF", ru: "Голубой", en: "Cyan" },
    { color: "E0FFFF", ru: "Светло-циановый", en: "Light cyan" },
    { color: "F5FFFA", ru: "Мятный крем", en: "Mint cream" },
    { color: "F0FFF0", ru: "Медовая роса", en: "Honey dew" },
    { color: "7FFFD4", ru: "Аквамарин", en: "Aquamarine" },
    { color: "20B2AA", ru: "Светлый морской зелёный", en: "Light sea green" },
    { color: "008B8B", ru: "Тёмно-циановый", en: "Dark cyan" },
    { color: "008080", ru: "Зелёная бирюза", en: "Teal" },
    { color: "2F4F4F", ru: "Тёмный сланцево-серый", en: "Dark slate gray" },
    { color: "778899", ru: "Светлый сланцево-серый", en: "Light slate gray" },
    { color: "708090", ru: "Сланцево-серый", en: "Slate gray" },
    { color: "00BFFF", ru: "Насыщенный небесно-голубой", en: "Deep sky blue" },
    { color: "1E90FF", ru: "Синий доджер", en: "Dodger Blue" },
    { color: "87CEEB", ru: "Небесно-голубой", en: "Sky blue" },
    { color: "87CEFA", ru: "Светлый небесно-голубой", en: "Light sky blue" },
    { color: "ADD8E6", ru: "Светло-голубой", en: "Light blue" },
    { color: "B0E0E6", ru: "Пудрово-голубой", en: "Powder blue" },
    { color: "B0C4DE", ru: "Светлый стально-синий", en: "Light steel blue" },
    { color: "4682B4", ru: "Стально-синий", en: "Steel blue" },
    { color: "6495ED", ru: "Васильковый", en: "Cornflower blue" },
    { color: "4169E1", ru: "Королевский синий", en: "Royal blue" },
    { color: "0000FF", ru: "Синий", en: "Blue" },
    { color: "0000CD", ru: "Средний синий", en: "Medium blue" },
    { color: "191970", ru: "Полуночно-синий", en: "Midnight blue" },
    { color: "00008B", ru: "Тёмно-синий", en: "Dark blue" },
    { color: "000080", ru: "Морской синий", en: "Navy" },
    { color: "6A5ACD", ru: "Сланцево-синий", en: "Slate blue" },
    { color: "483D8B", ru: "Тёмный сланцево-синий", en: "Dark slate blue" },
    { color: "7B68EE", ru: "Средний сланцево-синий", en: "Medium slate blue" },
    { color: "8A2BE2", ru: "Сине-фиолетовый", en: "Blue violet" },
    { color: "4B0082", ru: "Индиго", en: "Indigo" },
    { color: "9400D3", ru: "Тёмно-фиолетовый", en: "Dark violet" },
    { color: "9932CC", ru: "Тёмная орхидея", en: "Dark orchid" },
    { color: "BA55D3", ru: "Средняя орхидея", en: "Medium orchid" },
    { color: "DA70D6", ru: "Орхидея", en: "Orchid" },
    { color: "EE82EE", ru: "Фиолетовый", en: "Violet" },
    { color: "9370DB", ru: "Средний пурпурный", en: "Medium purple" },
    { color: "800080", ru: "Пурпурный", en: "Purple" },
    { color: "663399", ru: "Пурпурный Ребекки", en: "Rebecca purple" },
    { color: "C71585", ru: "Средний фиолетово-красный", en: "Medium violet red" },
    { color: "DB7093", ru: "Бледный фиолетово-красный", en: "Pale violet red" },
    { color: "FF1493", ru: "Насыщенный розовый", en: "Deep pink" },
    { color: "FF69B4", ru: "Ярко-розовый", en: "Hot pink" },
    { color: "FFB6C1", ru: "Светло-розовый", en: "Light pink" },
    { color: "FFC0CB", ru: "Розовый", en: "Pink" },
    { color: "DDA0DD", ru: "Сливовый", en: "Plum" },
    { color: "D8BFD8", ru: "Чертополох", en: "Thistle" },
    { color: "FF00FF", ru: "Пурпурный", en: "Magenta" },
    { color: "FF00FF", ru: "Фуксия", en: "Fuchsia" },
    { color: "8B008B", ru: "Тёмная маджента", en: "Dark magenta" },
    { color: "FAF0E6", ru: "Льняной", en: "Linen" },
    { color: "FDF5E6", ru: "Старое кружево", en: "Old lace" },
    { color: "FFF5EE", ru: "Морская раковина", en: "Sea shell" },
    { color: "FFFFF0", ru: "Слоновая кость", en: "Ivory" },
    { color: "FFFAF0", ru: "Цветочно-белый", en: "Floral white" },
    { color: "FFF0F5", ru: "Лавандовый румянец", en: "Lavender blush" },
    { color: "F8F8FF", ru: "Призрачно-белый", en: "Ghost white" },
    { color: "F0F8FF", ru: "Голубой Элис", en: "Alice blue" },
    { color: "E6E6FA", ru: "Лавандовый", en: "Lavender" },
    { color: "F5F5F5", ru: "Белый дым", en: "White smoke" },
    { color: "DCDCDC", ru: "Гейнсборо", en: "Gainsboro" }
  ];
  const ORCA_PALETTE = [
    { color: "ED1C24", ru: "Коралловый огонь", en: "Coral fire" },
    { color: "C41E3A", ru: "Морская анемона", en: "Sea anemone" },
    { color: "800000", ru: "Глубокая бездна", en: "Deep abyss" },
    { color: "B22222", ru: "Красный омар", en: "Lobster red" },
    { color: "A0522D", ru: "Песчаная глина", en: "Sandy clay" },
    { color: "8B4513", ru: "Плавник", en: "Driftwood" },
    { color: "D2691E", ru: "Облепиха", en: "Sea buckthorn" },
    { color: "F26722", ru: "Закатный риф", en: "Sunset reef" },
    { color: "FF8C00", ru: "Тигровый коралл", en: "Tiger coral" },
    { color: "FA8173", ru: "Розовый коралл", en: "Pink coral" },
    { color: "FFA07A", ru: "Сияние ракушки", en: "Seashell glow" },
    { color: "F4E2C1", ru: "Песок", en: "Sand" },
    { color: "FFD700", ru: "Золотая ламинария", en: "Golden kelp" },
    { color: "F7B763", ru: "Дюна на солнце", en: "Sunlit dune" },
    { color: "FFAA33", ru: "Янтарный наутилус", en: "Amber nautilus" },
    { color: "FFEB31", ru: "Морской лимон", en: "Sea lemon" },
    { color: "D4ED91", ru: "Бледная морская звезда", en: "Pale starfish" },
    { color: "00FF7F", ru: "Весенний прилив", en: "Spring tide" },
    { color: "32CD32", ru: "Лаймовые водоросли", en: "Lime algae" },
    { color: "A4C41E", ru: "Морская трава", en: "Sea grass" },
    { color: "7CFC00", ru: "Неоновый планктон", en: "Neon plankton" },
    { color: "228B22", ru: "Лес ламинарии", en: "Kelp forest" },
    { color: "008000", ru: "Изумрудная волна", en: "Emerald wave" },
    { color: "345B2F", ru: "Тень кита", en: "Whale shadow" },
    { color: "2E8B57", ru: "Морская черепаха", en: "Sea turtle" },
    { color: "00C1AE", ru: "Лагуна", en: "Lagoon" },
    { color: "20B2AA", ru: "Тропическое течение", en: "Tropical current" },
    { color: "115877", ru: "Полуночная впадина", en: "Midnight trench" },
    { color: "008B8B", ru: "Тёмная ламинария", en: "Dark kelp" },
    { color: "00FFFF", ru: "Хрустальный прибой", en: "Crystal surf" },
    { color: "40E0D0", ru: "Бирюзовая бухта", en: "Turquoise bay" },
    { color: "2EBDEF", ru: "Небо над рифом", en: "Sky over reef" },
    { color: "87CEEB", ru: "Небо мелководья", en: "Shallow sky" },
    { color: "1E90FF", ru: "Электрик", en: "Electric blue" },
    { color: "4169E1", ru: "Дельфин", en: "Dolphin" },
    { color: "0000CD", ru: "Океанские глубины", en: "Ocean depths" },
    { color: "191970", ru: "Кит", en: "Whale" },
    { color: "4B0082", ru: "Индиговая бездна", en: "Indigo abyss" },
    { color: "7841CE", ru: "Морской ёж", en: "Sea urchin" },
    { color: "9370DB", ru: "Лавандовый коралл", en: "Lavender coral" },
    { color: "800080", ru: "Фиолетовый прилив", en: "Violet tide" },
    { color: "8B008B", ru: "Глубоководная орхидея", en: "Deep sea orchid" },
    { color: "FF00FF", ru: "Неоновое желе", en: "Neon jelly" },
    { color: "ED1E79", ru: "Фуксиевый коралл", en: "Fuchsia coral" },
    { color: "FF69B4", ru: "Розовая медуза", en: "Pink jellyfish" },
    { color: "FFFFFF", ru: "Пена", en: "Foam" },
    { color: "D3D3D3", ru: "Белая ракушка", en: "Seashell white" },
    { color: "808080", ru: "Галечно-серый", en: "Pebble gray" },
    { color: "696969", ru: "Грозовая туча", en: "Storm cloud" },
    { color: "000000", ru: "Чернильно-чёрный", en: "Ink black" }
  ];
  const _sfc_main$3 = {
    name: "ColorPicker",
    components: {
      FluiddButton
    },
    props: {
      color: { type: String },
      anchor: { type: HTMLElement },
      dark: { type: Boolean },
      primary: { type: String }
    },
    data() {
      return {
        hsv: rgbToHsv(hexToRgb(this.color)),
        group: "screen",
        at: { top: 0, left: 0 },
        recent: recentColors()
      };
    },
    mounted() {
      this.place();
      this.onScroll = () => this.place();
      window.addEventListener("scroll", this.onScroll, true);
      window.addEventListener("resize", this.onScroll);
    },
    beforeDestroy() {
      window.removeEventListener("scroll", this.onScroll, true);
      window.removeEventListener("resize", this.onScroll);
    },
    computed: {
      theme() {
        return this.dark ? "theme--dark" : "theme--light";
      },
      option() {
        return { background: this.dark ? "#2A2A2E" : "#FFFFFF" };
      },
      groups() {
        return {
          screen: { title: this.$t("qidi_box_sync.screenColors"), list: PALETTE },
          basic: { title: this.$t("qidi_box_sync.basicColors"), list: ORCA_BASIC },
          orca: { title: this.$t("qidi_box_sync.orcaColors"), list: ORCA_PALETTE }
        };
      },
      rgb() {
        return hsvToRgb(this.hsv);
      },
      hex() {
        return rgbToHex(this.rgb);
      },
      fields() {
        const rgb = this.rgb;
        const hsl = rgbToHsl(rgb);
        return [
          { label: "R", value: rgb[0], max: 255, set: (v) => this.setRgb([v, rgb[1], rgb[2]]) },
          { label: "G", value: rgb[1], max: 255, set: (v) => this.setRgb([rgb[0], v, rgb[2]]) },
          { label: "B", value: rgb[2], max: 255, set: (v) => this.setRgb([rgb[0], rgb[1], v]) },
          { label: "H", value: hsl.h, max: 360, set: (v) => this.setRgb(hslToRgb(Object.assign({}, hsl, { h: v }))) },
          { label: "S", value: hsl.s * 100, max: 100, set: (v) => this.setRgb(hslToRgb(Object.assign({}, hsl, { s: v / 100 }))) },
          { label: "L", value: hsl.l * 100, max: 100, set: (v) => this.setRgb(hslToRgb(Object.assign({}, hsl, { l: v / 100 }))) }
        ];
      }
    },
    methods: {
      // Под образцом цвета, а если снизу не помещается - над ним; при прокрутке переставляем
      place() {
        if (!this.anchor) {
          return;
        }
        const r = this.anchor.getBoundingClientRect();
        const height = 370;
        this.at = {
          top: r.bottom + 6 + height > window.innerHeight ? Math.max(8, r.top - 6 - height) : r.bottom + 6,
          left: Math.max(8, Math.min(r.left, window.innerWidth - 584))
        };
      },
      // Ахроматичный цвет теряет оттенок - оставляем прежний, чтобы полоса оттенка не прыгала
      setRgb(rgb) {
        const next = rgbToHsv(rgb);
        this.hsv = next.s ? next : Object.assign(next, { h: this.hsv.h });
      },
      pick(color) {
        this.setRgb(hexToRgb(color));
      },
      setHex(e) {
        const value = e.target.value.replace("#", "").trim().toUpperCase();
        if (/^[0-9A-F]{6}$/.test(value)) {
          this.pick(value);
        } else {
          e.target.value = this.hex;
        }
      },
      // Перетаскивание мышью или пальцем по полю и полосе
      drag(e, apply2) {
        const el = e.currentTarget;
        const move = (ev) => {
          const r = el.getBoundingClientRect();
          apply2(Math.min(1, Math.max(0, (ev.clientX - r.left) / r.width)), Math.min(1, Math.max(0, (ev.clientY - r.top) / r.height)));
        };
        el.setPointerCapture(e.pointerId);
        move(e);
        el.onpointermove = move;
        el.onpointerup = () => {
          el.onpointermove = null;
          el.onpointerup = null;
        };
      },
      marker(left, top) {
        return {
          position: "absolute",
          left,
          top,
          width: "12px",
          height: "12px",
          borderRadius: "50%",
          border: "2px solid #FFFFFF",
          boxShadow: "0 0 0 1px rgba(0, 0, 0, 0.6)",
          transform: "translate(-50%, -50%)",
          pointerEvents: "none"
        };
      },
      // В русском интерфейсе у цветов экрана английское название - в скобках
      colorName(p) {
        const locale = this.$i18n.locale === "ru" ? "ru" : "en";
        return locale === "ru" && this.group === "screen" ? p.ru + " (" + p.en + ")" : p[locale];
      },
      ok() {
        rememberColor(this.hex);
        this.$emit("ok", this.hex);
      }
    }
  };
  var _sfc_render$3 = function render() {
    var _vm = this, _c = _vm._self._c;
    return _c("div", [_c("div", { staticStyle: { "position": "fixed", "top": "0", "right": "0", "bottom": "0", "left": "0", "z-index": "20" }, on: { "click": function($event) {
      return _vm.$emit("cancel");
    } } }), _c("div", { staticClass: "v-sheet rounded elevation-8 pa-3 d-flex flex-wrap", class: _vm.theme, style: { position: "fixed", top: _vm.at.top + "px", left: _vm.at.left + "px", zIndex: 21, gap: "16px", width: "568px", maxWidth: "calc(100vw - 16px)" } }, [_c("div", { staticClass: "d-flex flex-column", staticStyle: { "width": "256px" } }, [_c("div", { staticStyle: { "height": "270px", "overflow-y": "auto" } }, _vm._l(_vm.groups[_vm.group].list, function(p, i) {
      return _c("div", { key: i, staticClass: "d-flex align-center px-1 rounded text-body-2", style: { gap: "8px", cursor: "pointer", height: "24px", background: p.color === _vm.hex ? "rgba(128, 128, 128, 0.25)" : "transparent" }, on: { "click": function($event) {
        return _vm.pick(p.color);
      } } }, [_c("div", { staticClass: "rounded-sm", style: { width: "14px", height: "14px", background: "#" + p.color, border: "1px solid rgba(128, 128, 128, 0.5)", flex: "none" } }), _c("span", { staticClass: "text-truncate" }, [_vm._v(_vm._s(_vm.colorName(p)))])]);
    }), 0), _c("select", { directives: [{ name: "model", rawName: "v-model", value: _vm.group, expression: "group" }], staticClass: "v-sheet v-sheet--outlined rounded px-2 py-1 mt-2 text-body-2", class: _vm.theme, staticStyle: { "width": "100%", "color": "inherit", "background": "transparent", "appearance": "auto" }, on: { "change": function($event) {
      var $$selectedVal = Array.prototype.filter.call($event.target.options, function(o) {
        return o.selected;
      }).map(function(o) {
        var val = "_value" in o ? o._value : o.value;
        return val;
      });
      _vm.group = $event.target.multiple ? $$selectedVal : $$selectedVal[0];
    } } }, _vm._l(_vm.groups, function(g, key) {
      return _c("option", { key, style: _vm.option, domProps: { "value": key } }, [_vm._v(_vm._s(g.title))]);
    }), 0)]), _c("div", { staticStyle: { "width": "264px" } }, [_c("div", { staticClass: "rounded", style: {
      position: "relative",
      height: "150px",
      cursor: "crosshair",
      touchAction: "none",
      backgroundColor: "hsl(" + _vm.hsv.h + ", 100%, 50%)",
      backgroundImage: "linear-gradient(to top, #000, transparent), linear-gradient(to right, #FFF, transparent)"
    }, on: { "pointerdown": function($event) {
      _vm.drag($event, (x, y) => _vm.hsv = Object.assign({}, _vm.hsv, { s: x, v: 1 - y }));
    } } }, [_c("div", { style: _vm.marker(_vm.hsv.s * 100 + "%", (1 - _vm.hsv.v) * 100 + "%") })]), _c("div", { staticClass: "rounded mt-3", style: {
      position: "relative",
      height: "12px",
      cursor: "pointer",
      touchAction: "none",
      background: "linear-gradient(to right, #F00, #FF0, #0F0, #0FF, #00F, #F0F, #F00)"
    }, on: { "pointerdown": function($event) {
      _vm.drag($event, (x) => _vm.hsv = Object.assign({}, _vm.hsv, { h: x * 360 }));
    } } }, [_c("div", { style: _vm.marker(_vm.hsv.h / 3.6 + "%", "50%") })]), _c("div", { staticClass: "d-flex align-center mt-3", staticStyle: { "gap": "8px" } }, [_c("div", { staticClass: "rounded", style: { width: "36px", height: "28px", background: "#" + _vm.hex, border: "1px solid rgba(128, 128, 128, 0.5)", flex: "none" } }), _c("span", { staticClass: "text-body-2" }, [_vm._v("#")]), _c("input", { staticClass: "v-sheet v-sheet--outlined rounded text-body-2 px-2", class: _vm.theme, staticStyle: { "width": "96px", "color": "inherit", "padding": "2px 0", "font-family": "monospace" }, attrs: { "maxlength": "7" }, domProps: { "value": _vm.hex }, on: { "change": _vm.setHex } })]), _c("div", { staticClass: "d-flex mt-2", staticStyle: { "gap": "4px" } }, _vm._l(_vm.fields, function(f) {
      return _c("div", { key: f.label, staticClass: "text-center" }, [_c("input", { staticClass: "v-sheet v-sheet--outlined rounded text-body-2 text-center", class: _vm.theme, staticStyle: { "width": "40px", "color": "inherit", "padding": "2px 0" }, attrs: { "max": f.max, "type": "number", "min": "0" }, domProps: { "value": Math.round(f.value) }, on: { "change": function($event) {
        f.set(Math.min(f.max, Math.max(0, Number($event.target.value) || 0)));
      } } }), _c("div", { staticClass: "text-caption text--secondary" }, [_vm._v(_vm._s(f.label))])]);
    }), 0), _vm.recent.length ? [_c("div", { staticClass: "text-caption text--secondary mt-2" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.recent")))]), _c("div", { staticClass: "d-flex flex-wrap mt-1", staticStyle: { "gap": "4px" } }, _vm._l(_vm.recent, function(c) {
      return _c("div", { key: c, staticClass: "rounded", style: { width: "20px", height: "20px", background: "#" + c, cursor: "pointer", border: "1px solid rgba(128, 128, 128, 0.5)" }, attrs: { "title": "#" + c }, on: { "click": function($event) {
        return _vm.pick(c);
      } } });
    }), 0)] : _vm._e(), _c("div", { staticClass: "d-flex justify-end mt-3", staticStyle: { "gap": "8px" } }, [_c("FluiddButton", { attrs: { "color": "primary" }, on: { "click": _vm.ok } }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.ok")))]), _c("FluiddButton", { on: { "click": function($event) {
      return _vm.$emit("cancel");
    } } }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.cancel")))])], 1)], 2)])]);
  };
  var _sfc_staticRenderFns$3 = [];
  var __component__$3 = /* @__PURE__ */ normalizeComponent(
    _sfc_main$3,
    _sfc_render$3,
    _sfc_staticRenderFns$3
  );
  const ColorPicker = __component__$3.exports;
  const _sfc_main$2 = {
    name: "SlotEditor",
    components: {
      ColorPicker,
      FluiddButton
    },
    props: {
      info: { type: Object },
      locked: { type: Boolean },
      dark: { type: Boolean },
      primary: { type: String }
    },
    data() {
      return {
        edit: null,
        sending: false,
        failed: false,
        picker: false,
        palette: PALETTE
      };
    },
    beforeDestroy() {
      clearTimeout(this.timer);
    },
    watch: {
      // Принтер прислал то же, что отправили, - поля снова показывают слот
      changed(value) {
        if (this.sending && !value) {
          this.done(false);
        }
      }
    },
    computed: {
      db() {
        return fluidd.state.db;
      },
      theme() {
        return this.dark ? "theme--dark" : "theme--light";
      },
      // Сброс стилей Vuetify прячет стрелку списка - возвращаем
      field() {
        return ["v-sheet", "v-sheet--outlined", "rounded", "px-2", "py-1", "text-body-2", this.theme];
      },
      option() {
        return { background: this.dark ? "#2A2A2E" : "#FFFFFF" };
      },
      slotColor() {
        return (this.info.colors[0] || "#FAFAFA").replace("#", "");
      },
      value() {
        return this.edit || { vendor: this.info.vendor, filament: this.info.filament, color: this.slotColor };
      },
      // Пластик слота, которого нет в списке, тоже показываем: иначе список молча выберет другой
      vendors() {
        const vendors = Object.keys(this.db);
        return vendors.indexOf(this.value.vendor) < 0 ? [this.value.vendor].concat(vendors) : vendors;
      },
      filaments() {
        const filaments = this.db[this.value.vendor] || [];
        return filaments.indexOf(this.value.filament) < 0 ? [this.value.filament].concat(filaments) : filaments;
      },
      changed() {
        return this.value.vendor !== this.info.vendor || this.value.filament !== this.info.filament || this.value.color !== this.slotColor;
      }
    },
    methods: {
      change(key, value) {
        const next = Object.assign({}, this.value, { [key]: value });
        if (key === "vendor") {
          next.filament = (this.db[value] || [])[0] || "";
        }
        this.edit = next;
        this.failed = false;
      },
      apply() {
        const color = /^[0-9A-F]{6}$/.test(this.value.color) ? this.value.color : "FAFAFA";
        updateFilament(this.info.n, color, this.value.vendor, this.value.filament);
        this.sending = true;
        this.failed = false;
        this.timer = setTimeout(() => this.done(true), 5e3);
      },
      // Ответа нет за 5 с - поля показывают то, что реально в слоте, и предупреждение
      done(timeout) {
        clearTimeout(this.timer);
        this.failed = !!timeout;
        this.edit = null;
        this.sending = false;
      },
      // В русском интерфейсе у цветов экрана английское название - в скобках
      colorName(p) {
        return this.$i18n.locale === "ru" ? p.ru + " (" + p.en + ")" : p.en;
      }
    }
  };
  var _sfc_render$2 = function render() {
    var _vm = this, _c = _vm._self._c;
    return _vm.db ? _c("div", { staticClass: "mt-1" }, [_c("div", { staticStyle: { "max-width": "420px" } }, [_c("div", { staticClass: "d-flex align-center mt-2" }, [_c("div", { staticClass: "text-body-2 text--secondary", staticStyle: { "width": "96px", "flex": "none" } }, [_vm._v(_vm._s(_vm.$t("app.box.label.vendor")))]), _c("select", { staticClass: "flex-grow-1", class: _vm.field, staticStyle: { "color": "inherit", "background": "transparent", "appearance": "auto" }, attrs: { "disabled": _vm.locked }, on: { "change": function($event) {
      return _vm.change("vendor", $event.target.value);
    } } }, _vm._l(_vm.vendors, function(v) {
      return _c("option", { key: v, style: _vm.option, domProps: { "value": v, "selected": v === _vm.value.vendor } }, [_vm._v(_vm._s(v))]);
    }), 0)]), _c("div", { staticClass: "d-flex align-center mt-2" }, [_c("div", { staticClass: "text-body-2 text--secondary", staticStyle: { "width": "96px", "flex": "none" } }, [_vm._v(_vm._s(_vm.$t("app.box.label.filament")))]), _c("select", { staticClass: "flex-grow-1", class: _vm.field, staticStyle: { "color": "inherit", "background": "transparent", "appearance": "auto" }, attrs: { "disabled": _vm.locked }, on: { "change": function($event) {
      return _vm.change("filament", $event.target.value);
    } } }, _vm._l(_vm.filaments, function(v) {
      return _c("option", { key: v, style: _vm.option, domProps: { "value": v, "selected": v === _vm.value.filament } }, [_vm._v(_vm._s(v))]);
    }), 0)]), _c("div", { staticClass: "d-flex align-center mt-2" }, [_c("div", { staticClass: "text-body-2 text--secondary", staticStyle: { "width": "96px", "flex": "none" } }, [_vm._v(_vm._s(_vm.$t("app.box.label.color")))]), _c("div", { staticClass: "flex-grow-1" }, [_c("div", { ref: "opener", staticClass: "d-inline-flex align-center", style: { gap: "8px", cursor: _vm.locked ? "default" : "pointer" }, on: { "click": function($event) {
      _vm.picker = !_vm.locked && !_vm.picker;
    } } }, [_c("div", { staticClass: "rounded", style: { width: "36px", height: "24px", background: "#" + _vm.value.color, border: "1px solid rgba(128, 128, 128, 0.5)" } }), _c("span", { staticClass: "text-caption text--secondary" }, [_vm._v("#" + _vm._s(_vm.value.color))])]), _vm.picker && !_vm.locked ? _c("ColorPicker", { attrs: { "color": _vm.value.color, "anchor": _vm.$refs.opener, "dark": _vm.dark, "primary": _vm.primary }, on: { "ok": function($event) {
      _vm.change("color", $event);
      _vm.picker = false;
    }, "cancel": function($event) {
      _vm.picker = false;
    } } }) : _vm._e(), _c("div", { staticClass: "d-flex flex-wrap mt-1", staticStyle: { "gap": "4px" } }, _vm._l(_vm.palette, function(p) {
      return _c("div", { key: p.color, staticClass: "rounded-circle", style: {
        width: "18px",
        height: "18px",
        background: "#" + p.color,
        cursor: _vm.locked ? "default" : "pointer",
        border: "2px solid " + (_vm.value.color === p.color ? _vm.primary : "rgba(128, 128, 128, 0.5)")
      }, attrs: { "title": _vm.colorName(p) + " #" + p.color }, on: { "click": function($event) {
        !_vm.locked && _vm.change("color", p.color);
      } } });
    }), 0)], 1)])]), _vm.locked ? _c("div", { staticClass: "mt-2 text-caption text--secondary" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.locked")))]) : _vm._e(), _vm.failed ? _c("div", { staticClass: "mt-2 text-caption warning--text" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.notApplied")))]) : _vm._e(), _c("div", { staticClass: "d-flex mt-3", staticStyle: { "gap": "8px", "max-width": "420px" } }, [_c("div", { staticStyle: { "width": "calc(50% - 4px)" } }, [_c("FluiddButton", { attrs: { "disabled": _vm.locked || !_vm.changed || _vm.sending, "color": "primary", "block": "" }, on: { "click": _vm.apply } }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.apply")))])], 1), _c("div", { staticStyle: { "width": "calc(50% - 4px)" } }, [_c("FluiddButton", { attrs: { "disabled": !_vm.edit || _vm.sending, "block": "" }, on: { "click": function($event) {
      _vm.edit = null;
      _vm.picker = false;
    } } }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.cancel")))])], 1)])]) : _vm.db === false ? _c("div", { staticClass: "mt-2 text-caption warning--text" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.noDb")))]) : _vm._e();
  };
  var _sfc_staticRenderFns$2 = [];
  var __component__$2 = /* @__PURE__ */ normalizeComponent(
    _sfc_main$2,
    _sfc_render$2,
    _sfc_staticRenderFns$2
  );
  const SlotEditor = __component__$2.exports;
  const _sfc_main$1 = {
    name: "BoxCard",
    components: {
      BoxSlot,
      SlotActions,
      SlotEditor
    },
    data() {
      return {
        card: fluidd.card,
        selected: null,
        tab: 0
      };
    },
    computed: {
      printer() {
        return this.$store.state.printer.printer;
      },
      dark() {
        return this.$vuetify.theme.dark;
      },
      primary() {
        return this.$vuetify.theme.currentTheme.primary;
      },
      sheet() {
        return ["v-sheet", "v-sheet--outlined", "rounded", this.dark ? "theme--dark" : "theme--light"];
      },
      boxes() {
        var _a;
        return (((_a = this.printer.box_extras) == null ? void 0 : _a.boxes) || []).map((box2, b) => ({ box: box2, b })).filter((x) => x.box.is_online === 1);
      },
      current() {
        return this.boxes[this.tab] || this.boxes[0];
      },
      selectedInfo() {
        return this.selected === null ? null : this.slotInfo(this.selected);
      },
      selectedLabel() {
        return slotLabel(this.selected, this);
      },
      selectedLine() {
        const info = this.selectedInfo;
        return [
          info.type,
          info.colors.join(" "),
          info.code,
          info.maxTemp ? this.$t("qidi_box_sync.temp", { temp: info.maxTemp }) : "",
          info.loaded ? this.$t("qidi_box_sync.loaded") : ""
        ].filter(Boolean).join(" · ");
      },
      busy() {
        return boxBusy(this.printer);
      },
      locked() {
        return slotLocked(this.printer);
      },
      activeLabel() {
        var _a;
        return slotLabel(parseInt(String((_a = controller(this.printer).operation) == null ? void 0 : _a.active_slot).replace("slot", ""), 10), this);
      }
    },
    methods: {
      slotInfo(n) {
        return slotInfo(this.printer, n);
      },
      select(n) {
        this.selected = n;
      }
    }
  };
  var _sfc_render$1 = function render() {
    var _vm = this, _c = _vm._self._c;
    return _c(_vm.card, { tag: "component", attrs: { "title": _vm.$t("app.box.label.title"), "help-tooltip": _vm.$t("app.box.tooltip.control_filament"), "icon": "$box", "layout-path": "dashboard.box-card", "data-qidi-box-sync": "", "draggable": "", "collapsable": "" } }, [_c("div", { staticClass: "pa-3" }, [_c("div", { staticClass: "d-flex flex-wrap", staticStyle: { "gap": "8px" } }, [_c("div", { staticClass: "pa-2 d-flex flex-column align-center", class: _vm.sheet }, [_c("div", { staticClass: "text-caption text--secondary mb-1" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.external")))]), _c("BoxSlot", { attrs: { "info": _vm.slotInfo(16), "active": _vm.selected === 16, "dark": _vm.dark, "primary": _vm.primary }, on: { "select": _vm.select } })], 1), _vm.current ? _c("div", { staticClass: "pa-2 flex-grow-1", class: _vm.sheet }, [_c("div", { staticClass: "d-flex align-center flex-wrap mb-1", staticStyle: { "gap": "4px" } }, [_vm.boxes.length > 1 ? _vm._l(_vm.boxes, function(x, i) {
      return _c("div", { key: x.b, staticClass: "px-4 py-1 rounded text-body-2", class: i === _vm.tab ? "primary--text font-weight-medium" : "text--secondary", style: { cursor: "pointer", borderBottom: "2px solid " + (i === _vm.tab ? _vm.primary : "transparent") }, on: { "click": function($event) {
        _vm.tab = i;
      } } }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.box")) + " " + _vm._s(x.b + 1))]);
    }) : _c("span", { staticClass: "text-body-2 font-weight-medium" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.box")) + " " + _vm._s(_vm.current.b + 1))]), _c("span", { staticClass: "ml-auto text-caption text--secondary" }, [_vm._v(_vm._s(_vm.current.box.aht20_humidity) + " % · " + _vm._s(Math.round(_vm.current.box.aht20_temp)) + " °C")])], 2), _c("div", { staticClass: "d-flex flex-wrap justify-space-around", staticStyle: { "gap": "2px" } }, _vm._l([0, 1, 2, 3], function(k) {
      return _c("BoxSlot", { key: k, attrs: { "info": _vm.slotInfo(_vm.current.b * 4 + k), "active": _vm.selected === _vm.current.b * 4 + k, "dark": _vm.dark, "primary": _vm.primary }, on: { "select": _vm.select } });
    }), 1)]) : _vm._e()]), _vm.selectedInfo ? _c("div", { staticClass: "mt-3" }, [_c("div", { staticClass: "text-subtitle-1 font-weight-medium" }, [_vm._v(_vm._s(_vm.selectedLabel) + " | " + _vm._s(_vm.selectedInfo.present ? (_vm.selectedInfo.vendor + " " + _vm.selectedInfo.filament).trim() || "?" : _vm.$t("qidi_box_sync.empty")))]), _vm.selectedInfo.present ? _c("div", { staticClass: "text-body-2 text--secondary" }, [_vm._v(_vm._s(_vm.selectedLine))]) : _vm._e(), _c("div", { staticClass: "d-flex flex-wrap align-start", staticStyle: { "gap": "0 24px" } }, [_vm.selectedInfo.present ? _c("SlotEditor", { key: _vm.selected, staticStyle: { "flex": "1 1 320px", "max-width": "420px" }, attrs: { "info": _vm.selectedInfo, "locked": _vm.locked, "dark": _vm.dark, "primary": _vm.primary } }) : _vm._e(), _vm.selectedInfo.present && _vm.selected !== 16 ? _c("SlotActions", { staticStyle: { "flex": "1 1 240px", "max-width": "360px" }, attrs: { "info": _vm.selectedInfo, "label": _vm.selectedLabel } }) : _vm._e()], 1)]) : _vm._e(), _vm.busy ? _c("div", { staticClass: "mt-3" }, [_c("div", { staticClass: "v-progress-linear v-progress-linear--visible", class: _vm.dark ? "theme--dark" : "theme--light", staticStyle: { "height": "4px" } }, [_c("div", { staticClass: "v-progress-linear__background primary", staticStyle: { "opacity": "0.3", "left": "0", "width": "100%" } }), _c("div", { staticClass: "v-progress-linear__indeterminate v-progress-linear__indeterminate--active" }, [_c("div", { staticClass: "v-progress-linear__indeterminate long primary" }), _c("div", { staticClass: "v-progress-linear__indeterminate short primary" })])]), _c("div", { staticClass: "mt-1 text-body-2 text--secondary" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.busy", { slot: _vm.activeLabel })))])]) : _vm._e()])]);
  };
  var _sfc_staticRenderFns$1 = [];
  var __component__$1 = /* @__PURE__ */ normalizeComponent(
    _sfc_main$1,
    _sfc_render$1,
    _sfc_staticRenderFns$1
  );
  const BoxCard = __component__$1.exports;
  function api(path) {
    return (fluidd.root.$store.state.config.apiUrl || "") + path;
  }
  function fileUrl(filename) {
    return "/server/files/gcodes/" + filename.split("/").map(encodeURIComponent).join("/");
  }
  function loadMeta(filename) {
    const started = Date.now();
    const attempt = () => fetch(api("/server/files/metadata?filename=" + encodeURIComponent(filename)), { cache: "no-store" }).then((response) => response.ok ? response.json() : Promise.reject(response.status)).then((json) => json.result).catch((e) => {
      if (Date.now() - started > 15e3) {
        return Promise.reject(e);
      }
      return new Promise((resolve) => setTimeout(resolve, 1e3)).then(attempt);
    });
    return attempt();
  }
  function fetchText(filename, range) {
    return fetch(fileUrl(filename), { cache: "no-store", headers: range ? { Range: range } : {} }).then((response) => response.ok ? response.text() : Promise.reject(response.status));
  }
  function analyzeFile(filename, meta) {
    var _a;
    const result = { tools: null, source: "", reason: "", fixed: {}, start: null, startAdded: false };
    const plain = !/\.3mf$/i.test(filename);
    let chain = Promise.resolve();
    if ((_a = meta.used_extruders) == null ? void 0 : _a.length) {
      result.tools = meta.used_extruders.map((n) => parseInt(n, 10));
      result.source = "meta";
    }
    if (plain) {
      const whole = meta.size <= 5 * 1024 * 1024;
      const parts = whole ? fetchText(filename).then((text) => [text, text]) : Promise.all([fetchText(filename, "bytes=0-65535"), fetchText(filename, "bytes=-300000")]);
      chain = parts.then(([head, tail]) => {
        head.replace(/^SAVE_VARIABLE VARIABLE=value_t(\d+) VALUE=['"]+slot(\d+)['"]+/gim, (line, t, slot) => {
          result.fixed[parseInt(t, 10)] = parseInt(slot, 10);
        });
        const start2 = head.match(/^(?:BOX_PRINT_START|PRINT_START)\b(.*)$/im);
        if (start2) {
          const m2 = start2[1].match(/\bEXTRUDER=(\d+)/i);
          result.start = m2 ? parseInt(m2[1], 10) : 0;
        } else if (whole) {
          result.start = false;
        }
        if (result.tools) {
          return;
        }
        const m = tail.match(/^; filament used \[g\] = (.+)$/m);
        if (m) {
          const used = m[1].split(",").map((x, i) => ({ i, g: parseFloat(x) })).filter((x) => x.g > 0);
          if (used.length) {
            result.tools = used.map((x) => x.i);
            result.source = "footer";
            return;
          }
        }
        if (whole) {
          const found = /* @__PURE__ */ new Set();
          head.replace(/^T(\d+)\b/gim, (line, t) => found.add(parseInt(t, 10)));
          if (found.size) {
            result.tools = [...found].sort((a, b) => a - b);
            result.source = "tcodes";
          }
        }
      }).catch((e) => console.log(e));
    }
    return chain.then(() => {
      if (result.start !== null && result.start !== false) {
        if (!result.tools) {
          result.tools = [result.start];
          result.source = "start";
        } else if (!result.tools.includes(result.start)) {
          result.tools = result.tools.concat([result.start]).sort((a, b) => a - b);
          result.startAdded = true;
        }
      }
      if (result.start === false) {
        result.reason = result.tools ? "noStart" : "noStartNoTools";
      } else if (!result.tools) {
        result.reason = plain ? "noInfo" : "noTools";
      }
      return result;
    });
  }
  function plateOf(meta) {
    for (const t of meta.thumbnails || []) {
      const m = String(t.relative_path || "").match(/plate_(\d+)\.png$/);
      if (m) {
        return parseInt(m[1], 10);
      }
    }
    return 1;
  }
  function parseColor(value) {
    const hex = String(value || "").replace("#", "").toUpperCase();
    if (!/^[0-9A-F]{6}([0-9A-F]{2})?$/.test(hex)) {
      return null;
    }
    return { rgb: hexToRgb(hex.slice(0, 6)), alpha: hex.length === 8 ? parseInt(hex.slice(6), 16) : null };
  }
  function distance(a, b) {
    if (!a || !b) {
      return { color: Infinity, alpha: 0 };
    }
    const color = a.rgb.reduce((s, c, i) => s + (c - b.rgb[i]) * (c - b.rgb[i]), 0);
    const alpha = a.alpha !== null && b.alpha !== null ? Math.abs(a.alpha - b.alpha) : 0;
    return { color, alpha };
  }
  function availableSlots(printer) {
    var _a;
    const boxes = ((_a = printer.box_extras) == null ? void 0 : _a.boxes) || [];
    let slots = [];
    boxes.forEach((box2, b) => {
      if (box2.is_online !== 1) {
        return;
      }
      [0, 1, 2, 3].forEach((k) => {
        const info = slotInfo(printer, b * 4 + k);
        if (info.present) {
          slots.push(info);
        }
      });
    });
    return slots;
  }
  function fileFilament(meta, n) {
    const types = String(meta.filament_type || "").split(";");
    const names = String(meta.filament_name || "").split(";");
    const colors = meta.preset_colours || [];
    const profile = (names[n] || "").replace(/^"|"$/g, "").trim();
    return {
      n,
      type: (types[n] || "").replace(/^"|"$/g, "").trim(),
      profile,
      base: profile.split(" @")[0].trim(),
      color: colors[n] || ""
    };
  }
  function autoAssign(filaments, slots) {
    const codes = fluidd.state.codes || {};
    const taken = /* @__PURE__ */ new Set();
    return filaments.map((f) => {
      const free = slots.filter((s) => !taken.has(s.n));
      const code = codes[f.base];
      let how = "byCode";
      let candidates = code ? free.filter((s) => s.code === code) : [];
      if (!candidates.length) {
        how = "byType";
        candidates = free.filter((s) => s.type === f.type);
      }
      if (!candidates.length) {
        return { slot: null, how: "none", code };
      }
      const target = parseColor(f.color);
      const scored = candidates.map((s) => ({ s, d: distance(target, parseColor(s.colors[0])) }));
      const best = Math.min(...scored.map((x) => x.d.color));
      let near = scored.filter((x) => x.d.color === best);
      if (near.length > 1) {
        const alpha = Math.min(...near.map((x) => x.d.alpha));
        near = near.filter((x) => x.d.alpha === alpha);
      }
      if (near.length > 1) {
        return { slot: null, how: "tie", choices: near.map((x) => x.s.n), code, count: candidates.length };
      }
      taken.add(near[0].s.n);
      return { slot: near[0].s.n, how, code, count: candidates.length };
    });
  }
  function startPrint(filename, assignments, plate2, emit) {
    const lines = assignments.filter((a) => a.slot !== null).map((a) => "SAVE_VARIABLE VARIABLE=value_t" + a.n + ` VALUE="'slot` + a.slot + `'"`);
    if (lines.length) {
      sendGcode(lines.join("\n"));
    }
    emit("printer.print.start", { dispatch: "void", params: { filename, plateindex: String(plate2) } });
    if (fluidd.root.$route.path !== "/") {
      fluidd.root.$router.push({ path: "/" });
    }
  }
  const _sfc_main = {
    name: "PrintDialog",
    components: {
      FluiddButton
    },
    props: {
      filename: { type: String },
      // Исходный $socket.emit Fluidd: печать уходит мимо нашего перехвата
      emit: { type: Function }
    },
    data() {
      return {
        phase: "loading",
        meta: {},
        analysis: { tools: null, source: "", reason: "", fixed: {}, start: null, startAdded: false },
        rows: [],
        question: ""
      };
    },
    mounted() {
      loadMeta(this.filename).then((meta) => {
        this.meta = meta;
        return analyzeFile(this.filename, meta);
      }).then((analysis) => {
        this.analysis = analysis;
        this.rows = this.buildRows();
        this.phase = "ready";
      }).catch((e) => {
        console.log(e);
        this.phase = "error";
      });
    },
    computed: {
      printer() {
        return this.$store.state.printer.printer;
      },
      theme() {
        return this.$vuetify.theme.dark ? "theme--dark" : "theme--light";
      },
      option() {
        return { background: this.$vuetify.theme.dark ? "#2A2A2E" : "#FFFFFF" };
      },
      slots() {
        return availableSlots(this.printer).map((s) => Object.assign({}, s, {
          label: slotLabel(s.n, this) + " - " + ((s.vendor + " " + s.filament).trim() || "?") + (s.type ? " (" + s.type + ")" : "")
        }));
      },
      plate() {
        return plateOf(this.meta);
      },
      thumb() {
        const thumbs = (this.meta.thumbnails || []).slice().sort((a, b) => b.width - a.width);
        if (!thumbs.length) {
          return "";
        }
        const dir = this.filename.split("/").slice(0, -1).join("/");
        return (this.$store.state.config.apiUrl || "") + "/server/files/gcodes/" + (dir ? dir + "/" : "") + thumbs[0].relative_path;
      },
      // Одна строка с подписями: время, расход, пластина
      summary() {
        let parts = [];
        if (this.meta.estimated_time) {
          const t = Math.round(this.meta.estimated_time);
          const h = Math.floor(t / 3600);
          const m = Math.round(t % 3600 / 60);
          parts.push(this.$t("qidi_box_sync.time", { value: h ? this.$t("qidi_box_sync.hoursMinutes", { h, m }) : this.$t("qidi_box_sync.minutes", { m }) }));
        }
        if (this.meta.filament_weight_total) {
          parts.push(this.$t("qidi_box_sync.weight", { g: Math.round(this.meta.filament_weight_total * 10) / 10 }));
        }
        parts.push(this.$t("qidi_box_sync.plate", { n: this.plate }));
        return parts.join(" · ");
      },
      toolList() {
        return (this.analysis.tools || []).map((n) => "T" + n).join(", ");
      },
      // Назначения из самого файла (.gcode из Orca) - при печати перезапишут выбор, здесь не меняются
      fixedList() {
        const list = Object.keys(this.analysis.fixed).map((t) => "T" + t + " -> " + slotLabel(this.analysis.fixed[t], this));
        return list.join(", ");
      },
      // Без строк можно только файлу без PRINT_START и без команд T: Box в нем ничего не заправляет
      canPrint() {
        return this.phase === "ready" && (this.rows.length > 0 || this.analysis.start === false) && this.rows.every((row) => row.slot !== null);
      }
    },
    methods: {
      buildRows() {
        const tools = this.analysis.tools || (this.analysis.start === false ? [] : [0]);
        const filaments = tools.map((n) => this.analysis.tools ? fileFilament(this.meta, n) : null).map((f) => f && (f.type || f.base) ? f : null);
        const free = filaments.filter((f, i) => f && this.analysis.fixed[tools[i]] === void 0);
        const picked = autoAssign(free, this.slots);
        return tools.map((n, i) => {
          const f = filaments[i];
          if (this.analysis.fixed[n] !== void 0) {
            return { n, file: f, slot: this.analysis.fixed[n], how: "fixed" };
          }
          if (!f) {
            return { n, file: null, slot: null, how: "unknown" };
          }
          const a = picked[free.indexOf(f)];
          return { n, file: f, slot: a.slot, how: a.how, choices: a.choices, code: a.code, count: a.count };
        });
      },
      // Ручной выбор: занятый другим пластиком слот - меняются местами (как у QIDI)
      choose(i, value) {
        const slot = value === "" ? null : parseInt(value, 10);
        const other = this.rows.findIndex((row, k) => k !== i && row.slot === slot && row.how !== "fixed");
        if (other >= 0) {
          this.rows[other].slot = this.rows[i].slot;
          this.rows[other].how = "manual";
        }
        this.rows[i].slot = slot;
        this.rows[i].how = "manual";
        this.question = "";
      },
      // В списке - все слоты Box с прутком; у назначенного в файле - и тот слот, даже если он пуст
      slotsFor(row) {
        if (row.how === "fixed" && !this.slots.some((s) => s.n === row.slot)) {
          return this.slots.concat([{ n: row.slot, label: slotLabel(row.slot, this) }]);
        }
        return this.slots;
      },
      slotColor(n) {
        const s = this.slots.find((x) => x.n === n);
        return s && s.colors[0] ? s.colors[0] : "transparent";
      },
      currentSlot(n) {
        var _a, _b;
        const value = (_b = (_a = this.printer.save_variables) == null ? void 0 : _a.variables) == null ? void 0 : _b["value_t" + n];
        const m = String(value || "").match(/slot(\d+)/);
        return m ? slotLabel(parseInt(m[1], 10), this) : "?";
      },
      textColor(color) {
        const m = String(color || "").match(/^#?([0-9A-F]{2})([0-9A-F]{2})([0-9A-F]{2})/i);
        if (!m) {
          return "inherit";
        }
        const y = parseInt(m[1], 16) * 0.299 + parseInt(m[2], 16) * 0.587 + parseInt(m[3], 16) * 0.114;
        return y > 125 ? "#000000" : "#FFFFFF";
      },
      // Под строкой - полностью, как найден слот и почему именно он
      howText(row) {
        const vars = {
          slots: (row.choices || []).map((n) => slotLabel(n, this)).join(", "),
          slot: row.slot === null ? "" : slotLabel(row.slot, this),
          code: row.code || "",
          type: row.file ? row.file.type : "",
          count: row.count || 0
        };
        if (row.how === "fixed" && !this.slots.some((s) => s.n === row.slot)) {
          return this.$t("qidi_box_sync.howFixedEmpty", vars);
        }
        if ((row.how === "byCode" || row.how === "byType") && row.count > 1) {
          return this.$t("qidi_box_sync.how_" + row.how + "Nearest", vars);
        }
        return this.$t("qidi_box_sync.how_" + row.how, vars);
      },
      // Слот другого типа - вопрос со всеми несовпадениями сразу (как в Spoolman), печать по второму нажатию
      print() {
        if (!this.canPrint) {
          return;
        }
        if (!this.question) {
          const mismatch = this.rows.filter((row) => {
            const s = this.slots.find((x) => x.n === row.slot);
            return row.file && row.file.type && (!s || s.type !== row.file.type);
          }).map((row) => {
            const s = this.slots.find((x) => x.n === row.slot);
            return "T" + row.n + " " + row.file.type + " <- " + slotLabel(row.slot, this) + " " + (s ? s.type : this.$t("qidi_box_sync.empty"));
          });
          if (mismatch.length) {
            this.question = this.$t("qidi_box_sync.typeMismatch", { list: mismatch.join(", ") });
            return;
          }
        }
        startPrint(this.filename, this.rows.filter((row) => row.how !== "fixed"), this.plate, this.emit);
        this.$emit("close");
      }
    }
  };
  var _sfc_render = function render() {
    var _vm = this, _c = _vm._self._c;
    return _c("div", [_c("div", { staticClass: "v-overlay v-overlay--active", class: _vm.theme, staticStyle: { "z-index": "200" } }, [_c("div", { staticClass: "v-overlay__scrim", staticStyle: { "opacity": "0.46", "background-color": "rgb(33, 33, 33)", "border-color": "rgb(33, 33, 33)" } })]), _c("div", { staticClass: "v-dialog__content v-dialog__content--active", staticStyle: { "z-index": "202" }, on: { "click": function($event) {
      if ($event.target !== $event.currentTarget) return null;
      return _vm.$emit("close");
    } } }, [_c("div", { staticClass: "v-dialog v-dialog--active v-dialog--scrollable", staticStyle: { "max-width": "640px", "width": "100%" } }, [_c("div", { staticClass: "v-card v-sheet", class: _vm.theme }, [_c("div", { staticClass: "v-card__title card-heading py-2 px-4 text-subtitle-1 text-truncate d-block" }, [_vm._v(_vm._s(_vm.filename))]), _c("div", { staticClass: "v-card__text pt-3", staticStyle: { "max-height": "70vh", "overflow-y": "auto" } }, [_vm.phase === "loading" ? _c("div", { staticClass: "d-flex align-center", staticStyle: { "gap": "12px" } }, [_c("div", { staticClass: "v-progress-linear v-progress-linear--visible flex-grow-1", class: _vm.theme, staticStyle: { "height": "4px" } }, [_c("div", { staticClass: "v-progress-linear__background primary", staticStyle: { "opacity": "0.3", "left": "0", "width": "100%" } }), _vm._m(0)]), _c("span", { staticClass: "text-body-2 text--secondary" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.loading")))])]) : _vm.phase === "error" ? _c("div", { staticClass: "text-body-2 warning--text" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.metaFailed")))]) : [_c("div", { staticClass: "d-flex align-center mb-3", staticStyle: { "gap": "16px" } }, [_vm.thumb ? _c("img", { staticStyle: { "max-width": "96px", "max-height": "96px" }, attrs: { "src": _vm.thumb, "alt": "" } }) : _vm._e(), _c("div", { staticClass: "text-body-2" }, [_c("div", [_vm._v(_vm._s(_vm.summary))]), _vm.analysis.source ? _c("div", { staticClass: "text-caption text--secondary mt-1" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.source_" + _vm.analysis.source, { list: _vm.toolList })))]) : _vm._e(), _vm.analysis.startAdded ? _c("div", { staticClass: "text-caption text--secondary" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.startAdded", { n: _vm.analysis.start })))]) : _vm._e()])]), _vm.analysis.reason ? _c("div", { staticClass: "mb-3 text-body-2 warning--text" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync." + _vm.analysis.reason)))]) : _vm._e(), _vm.fixedList ? _c("div", { staticClass: "mb-3 text-body-2 warning--text" }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.fixedWarn", { list: _vm.fixedList })))]) : _vm._e(), _vm._l(_vm.rows, function(row, i) {
      return _c("div", { key: row.n, staticClass: "d-flex align-center flex-wrap py-2 px-2 rounded", class: { "v-sheet--outlined": row.slot === null }, staticStyle: { "gap": "8px 12px" }, style: { borderColor: row.slot === null ? "var(--v-warning-base, #FB8C00)" : null } }, [_c("div", { staticClass: "d-flex align-center justify-center rounded-circle text-caption font-weight-medium", style: {
        width: "32px",
        height: "32px",
        flex: "none",
        background: row.file && row.file.color ? row.file.color.slice(0, 7) : "transparent",
        color: _vm.textColor(row.file && row.file.color),
        border: "1px solid rgba(128, 128, 128, 0.5)"
      } }, [_vm._v("T" + _vm._s(row.n))]), _c("div", { staticStyle: { "flex": "1 1 160px", "min-width": "0" } }, [_c("div", { staticClass: "text-body-2 text-truncate" }, [_vm._v(_vm._s(row.file && row.file.base || _vm.$t("qidi_box_sync.unknownFilament")))]), _c("div", { staticClass: "text-caption text--secondary" }, [_vm._v(_vm._s(row.file ? row.file.type : _vm.$t("qidi_box_sync.nowInSlot", { n: row.n, slot: _vm.currentSlot(row.n) })))])]), _c("div", { staticClass: "d-flex align-center", staticStyle: { "flex": "1 1 220px", "gap": "8px" } }, [_c("div", { staticClass: "rounded", style: { width: "20px", height: "20px", flex: "none", background: _vm.slotColor(row.slot), border: "1px solid rgba(128, 128, 128, 0.5)" } }), _c("select", { staticClass: "v-sheet v-sheet--outlined rounded px-2 py-1 text-body-2 flex-grow-1", class: _vm.theme, staticStyle: { "color": "inherit", "background": "transparent", "appearance": "auto" }, attrs: { "disabled": row.how === "fixed" }, on: { "change": function($event) {
        return _vm.choose(i, $event.target.value);
      } } }, [row.slot === null ? _c("option", { style: _vm.option, attrs: { "value": "", "selected": "" } }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.chooseSlot")))]) : _vm._e(), _vm._l(_vm.slotsFor(row), function(s) {
        return _c("option", { key: s.n, style: _vm.option, domProps: { "value": s.n, "selected": s.n === row.slot } }, [_vm._v(_vm._s(s.label))]);
      })], 2)]), _c("div", { staticClass: "text-caption text--secondary", staticStyle: { "flex": "1 0 100%", "padding-left": "44px" } }, [_vm._v(_vm._s(_vm.howText(row)))])]);
    }), _vm.question ? _c("div", { staticClass: "mt-3 pa-2 rounded text-body-2", staticStyle: { "border-left": "3px solid var(--v-warning-base, #FB8C00)" } }, [_vm._v(_vm._s(_vm.question))]) : _vm._e()]], 2), _c("div", { staticClass: "v-card__actions px-4 pb-3 d-flex justify-end", staticStyle: { "gap": "8px" } }, [_c("FluiddButton", { on: { "click": function($event) {
      return _vm.$emit("close");
    } } }, [_vm._v(_vm._s(_vm.$t("qidi_box_sync.cancel")))]), _c("FluiddButton", { attrs: { "disabled": !_vm.canPrint, "tip": _vm.canPrint ? "" : _vm.$t("qidi_box_sync.needSlots"), "color": "primary" }, on: { "click": _vm.print } }, [_vm._v(_vm._s(_vm.question ? _vm.$t("qidi_box_sync.printAnyway") : _vm.$t("app.general.btn.print")))])], 1)])])])]);
  };
  var _sfc_staticRenderFns = [function() {
    var _vm = this, _c = _vm._self._c;
    return _c("div", { staticClass: "v-progress-linear__indeterminate v-progress-linear__indeterminate--active" }, [_c("div", { staticClass: "v-progress-linear__indeterminate long primary" }), _c("div", { staticClass: "v-progress-linear__indeterminate short primary" })]);
  }];
  var __component__ = /* @__PURE__ */ normalizeComponent(
    _sfc_main,
    _sfc_render,
    _sfc_staticRenderFns
  );
  const PrintDialog = __component__.exports;
  let mounted = [];
  let dialog = null;
  function watchPatch(script) {
    const indexUrl = new URL("../index.html", script.src);
    const scripts = 'script[src="./assets/index-nyEzQB9T.js"]';
    const patch = 'script[src^="./qidi_box_sync/box.js"]';
    let revision = null;
    async function check() {
      var _a;
      try {
        if (document.hidden || dialog) {
          return;
        }
        const response = await fetch(indexUrl, { cache: "no-store" });
        if (!response.ok) {
          return;
        }
        const index = new DOMParser().parseFromString(await response.text(), "text/html");
        if (!index.querySelector(scripts)) {
          return;
        }
        if (((_a = index.querySelector(patch)) == null ? void 0 : _a.getAttribute("src")) !== script.getAttribute("src")) {
          location.reload();
          return;
        }
        const box2 = await fetch(script.src, { method: "HEAD", cache: "no-store" });
        if (box2.ok) {
          const updated = box2.headers.get("ETag");
          if (revision && updated && updated !== revision) {
            location.reload();
            return;
          }
          revision = updated;
        }
      } catch {
      } finally {
        setTimeout(check, 1e4);
      }
    }
    check();
  }
  function findComponent(test) {
    let found = null;
    const walk = (vm) => {
      if (!found && test(vm)) {
        found = vm.constructor;
      }
      if (!found) {
        vm.$children.forEach(walk);
      }
    };
    walk(fluidd.root);
    return found;
  }
  function ensureMessages() {
    const i18n = fluidd.root.$i18n;
    const missing = (locale, words) => Object.keys(words).some((key) => {
      var _a, _b;
      return ((_b = (_a = i18n.messages[locale]) == null ? void 0 : _a.qidi_box_sync) == null ? void 0 : _b[key]) === void 0;
    });
    if (missing("ru", ru)) {
      i18n.mergeLocaleMessage("ru", { qidi_box_sync: ru });
    }
    if (missing("en", en)) {
      i18n.mergeLocaleMessage("en", { qidi_box_sync: en });
    }
  }
  function mount() {
    ensureMessages();
    fluidd.card = fluidd.card || findComponent((vm) => vm.$props && "layoutPath" in vm.$props);
    if (fluidd.card) {
      document.querySelectorAll("box-card").forEach((host) => {
        if (host.__vue__ || host.querySelector("[data-qidi-box-sync]")) {
          return;
        }
        let parent = host.parentElement;
        while (parent && !parent.__vue__) {
          parent = parent.parentElement;
        }
        const el = document.createElement("div");
        host.style.display = "block";
        host.appendChild(el);
        mounted.push({ host, vm: new fluidd.root.constructor(Object.assign({ parent: parent ? parent.__vue__ : fluidd.root }, BoxCard)).$mount(el) });
      });
    }
    mounted = mounted.filter((m) => {
      if (!m.host.isConnected) {
        m.vm.$destroy();
        return false;
      }
      return true;
    });
  }
  function wantDialog() {
    var _a, _b, _c;
    const printer = fluidd.root.$store.state.printer.printer;
    const boxOn = ((_b = (_a = printer.save_variables) == null ? void 0 : _a.variables) == null ? void 0 : _b.enable_box) === 1;
    const online = (((_c = printer.box_extras) == null ? void 0 : _c.boxes) || []).some((box2) => box2.is_online === 1);
    const qidi = findComponent((vm) => vm.$options.components && "FileSystemSelectLineDialog" in vm.$options.components);
    return boxOn && online && !qidi;
  }
  function openDialog(filename, emit) {
    if (dialog) {
      return;
    }
    const app = document.querySelector(".v-application");
    const el = document.createElement("div");
    (app || document.body).appendChild(el);
    dialog = new fluidd.root.constructor(Object.assign({
      parent: (app == null ? void 0 : app.__vue__) || fluidd.root,
      propsData: { filename, emit }
    }, PrintDialog)).$mount(el);
    dialog.$on("close", () => {
      dialog.$destroy();
      dialog.$el.remove();
      dialog = null;
    });
  }
  function interceptPrint() {
    const socket = fluidd.root.$socket;
    const emit = socket.emit.bind(socket);
    socket.emit = (method, options) => {
      var _a;
      if (method === "printer.print.start" && ((_a = options == null ? void 0 : options.params) == null ? void 0 : _a.filename) && wantDialog()) {
        openDialog(options.params.filename, emit);
        return;
      }
      return emit(method, options);
    };
  }
  function interceptUpload() {
    const send = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.send = function(body) {
      if (body instanceof FormData && body.get("print") === "true" && wantDialog()) {
        body.delete("print");
        const emit = fluidd.root.$socket.emit.bind(fluidd.root.$socket);
        this.addEventListener("load", () => {
          try {
            const item = JSON.parse(this.responseText).item || {};
            if (this.status < 300 && item.root === "gcodes" && item.path) {
              openDialog(item.path, emit);
            }
          } catch (e) {
            console.log(e);
          }
        });
      }
      return send.call(this, body);
    };
  }
  function start() {
    var _a, _b;
    fluidd.root = (_b = (_a = document.querySelector("#app")) == null ? void 0 : _a.__vue__) == null ? void 0 : _b.$root;
    if (!fluidd.root || !fluidd.root.$store) {
      setTimeout(start, 500);
      return;
    }
    fluidd.state = fluidd.root.constructor.observable({ db: null, codes: null, controller: null });
    loadDb();
    watchController();
    interceptPrint();
    interceptUpload();
    let queued = false;
    new MutationObserver(() => {
      if (!queued) {
        queued = true;
        requestAnimationFrame(() => {
          queued = false;
          mount();
        });
      }
    }).observe(document.body, { childList: true, subtree: true });
    mount();
  }
  if (document.currentScript) {
    watchPatch(document.currentScript);
  }
  start();
})();
