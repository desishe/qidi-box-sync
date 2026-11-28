// SPDX-License-Identifier: GPL-3.0-or-later
// Связь с Fluidd и принтером: корень Fluidd, слоты Box, база пластиков, отправка команд.
// Компоненты Fluidd и Vue в сборку не входят - берутся со страницы (main.js).

export const fluidd = {
    root: null,
    // Карточка Fluidd (CollapsableCard) - конструктор с живого экземпляра на странице
    card: null,
    // Список пластиков с принтера: { db: { производитель: [ пластик, ... ] } }; null - грузится, false - нет
    state: null,
};

// Fluidd сливает частичные обновления объекта только на первом уровне: уведомление {box: {box0_aht20_temp: 29.6}}
// заменяет весь multi_color_controller.box, и в хранилище теряются b_endstop_state, last_load_slot и др.
// Поэтому держим свою полную копию: читаем объект целиком, дальше сливаем те же уведомления вглубь.
function mergeDeep( target, source ){
    Object.keys( source ).forEach( ( key ) => {
        const value = source[ key ];
        if( value && typeof value === 'object' && !Array.isArray( value ) && target[ key ] && typeof target[ key ] === 'object' && !Array.isArray( target[ key ] ) ){
            mergeDeep( target[ key ], value );
        } else {
            fluidd.root.$set( target, key, value );
        }
    } );
}

function loadController(){
    fetch( ( fluidd.root.$store.state.config.apiUrl || '' ) + '/printer/objects/query?multi_color_controller', { cache: 'no-store' } )
    .then( ( response ) => response.ok ? response.json() : Promise.reject( response.status ) )
    .then( ( json ) => {
        fluidd.state.controller = json.result.status.multi_color_controller;
    } )
    .catch( ( e ) => {
        console.log( e );
    } );
}

export function watchController(){
    const store = fluidd.root.$store;
    loadController();
    store.subscribe( ( mutation ) => {
        if( mutation.type === 'printer/setSocketNotify' && mutation.payload?.key === 'multi_color_controller' && fluidd.state.controller ){
            mergeDeep( fluidd.state.controller, mutation.payload.payload );
        }
    } );
    // После перезапуска Klipper копия могла устареть - перечитываем
    store.watch( ( state ) => state.printer.printer.webhooks?.state, ( value ) => {
        if( value === 'ready' ){
            loadController();
        }
    } );
}

// multi_color_controller: своя полная копия, пока она не прочитана - то, что есть в хранилище Fluidd
export function controller( printer ){
    return fluidd.state.controller || printer.multi_color_controller || {};
}

export function slotLabel( n, vm ){
    return n === 16 ? vm.$t( 'qidi_box_sync.external' ) : Math.floor( n / 4 + 1 ) + String.fromCharCode( n % 4 + 65 );
}

// Слот n: 0-15 - Box, 16 - внешняя катушка
export function slotInfo( printer, n ){
    let info = null;
    if( n === 16 ){
        info = controller( printer ).extra?.filament_info;
    } else {
        info = printer.box_extras?.boxes?.[ Math.floor( n / 4 ) ]?.filament_info?.[ n % 4 ];
    }
    info = info || {};
    // Пруток в слоте Box - по кнопке слота, как у QIDI; внешняя катушка показывается всегда
    const present = n === 16 || printer[ 'box_stepper slot' + n ]?.runout_button === 0;
    return {
        n,
        code: info.filament_id || '',
        vendor: info.vendor_str || '',
        filament: info.filament_str || '',
        type: info.filament_type || '',
        colors: ( info.color_rgb_str || [] ).map( ( c ) => '#' + String( c ).replace( '#', '' ).toUpperCase() ),
        maxTemp: info.max_temp,
        present,
        loaded: printer.box_extras?.loaded_slot === 'slot' + n,
    };
}

// Операция Box (заправка, выгрузка, выброс) идет
export function boxBusy( printer ){
    const operation = controller( printer ).operation || {};
    return !!( operation.box_button_state || operation.operate_state );
}

// Пластик слота не меняем во время печати и операций Box; на паузе - можно, как у QIDI
export function slotLocked( printer ){
    return printer.print_stats?.state === 'printing' || boxBusy( printer );
}

// Список пластиков - из той же базы, что читают экран и Box (filament-0.4.json через ссылку .qidi_filaments).
// Производитель - filament_vendor записи, пластик - остаток ключа после производителя и пробела.
export function loadDb(){
    fetch( ( fluidd.root.$store.state.config.apiUrl || '' ) + '/server/files/config/.qidi_filaments/filament-0.4.json', { cache: 'no-store' } )
    .then( ( response ) => response.ok ? response.json() : Promise.reject( response.status ) )
    .then( ( json ) => {
        let db = {};
        let codes = {};
        Object.keys( json ).forEach( ( key ) => {
            const vendor = json[ key ].filament_vendor || key.split( ' ' )[0];
            if( key.indexOf( vendor + ' ' ) === 0 ){
                ( db[ vendor ] = db[ vendor ] || [] ).push( key.slice( vendor.length + 1 ) );
            }
            // Ключ записи = имя профиля Orca без @… - по нему окно печати находит код пластика файла
            codes[ key ] = json[ key ].filament_id;
        } );
        fluidd.state.codes = codes;
        fluidd.state.db = db;
    } )
    .catch( ( e ) => {
        console.log( e );
        fluidd.state.db = false;
    } );
}

// Klipper режет строку команды на # ; * и сам снимает кавычки (shlex) - такие знаки из имен убираем
function clean( value ){
    return String( value ).replace( /['"\\#;*\r\n]/g, '' );
}

// Как кнопки Fluidd: команда видна в консоли, ответ принтера - там же
export function sendGcode( script ){
    fluidd.root.$store.dispatch( 'console/onAddConsoleEntry', { message: script, type: 'command' } );
    fluidd.root.$socket.emit( 'printer.gcode.script', { dispatch: 'console/onGcodeScript', params: { script } } );
}

// Пруток этого слота в голове - по правилу старой панели QIDI: хаб занят (b_endstop_state = 0) и слот последний загруженный
export function slotInHead( printer, n ){
    const box = controller( printer ).box || {};
    return box.b_endstop_state === 0 && box.last_load_slot === 'slot' + n;
}

// Номер слота, чей пруток сейчас в голове (по тому же правилу), или null
export function headSlot( printer ){
    const box = controller( printer ).box || {};
    const n = parseInt( String( box.last_load_slot ).replace( 'slot', '' ), 10 );
    return box.b_endstop_state === 0 && n >= 0 && n < 16 ? n : null;
}

// Хаб пуст - метку читать можно (иначе модуль отказывает с QDE_004_011)
export function hubEmpty( printer ){
    return controller( printer ).box?.b_endstop_state !== 0;
}

// Кнопки слота - те же команды, что шлет экран: LOAD/UNLOAD/EJECT_FILAMENT_CONTROL и READ_RFID, номер слота числом
export function slotCommand( command, n ){
    sendGcode( command + ' SLOT=' + n );
}

// Смена пластика слота - та же команда, что шлет экран
export function updateFilament( n, color, vendor, filament ){
    sendGcode( 'UPDATE_FILAMENT_INFORMATION SLOT=' + n + " COLOR='" + color + "' VENDOR='" + clean( vendor ) + "' FILAMENT='" + clean( filament ) + "'" );
}
