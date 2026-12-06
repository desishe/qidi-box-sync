// SPDX-License-Identifier: GPL-3.0-or-later
// Окно печати: что за файл, какие пластики он использует, какой слот какому пластику, запуск.
// Описание - docs/fluidd_fix/print_dialog.md, раздел 7.
import { fluidd, slotInfo, sendGcode } from './printer';
import { hexToRgb } from './colors/convert';

function api( path ){
    return ( fluidd.root.$store.state.config.apiUrl || '' ) + path;
}

// Файл - через тот же адрес, что у страницы (nginx): Moonraker на 7125 по CORS не пропускает заголовок Range
function fileUrl( filename ){
    return '/server/files/gcodes/' + filename.split( '/' ).map( encodeURIComponent ).join( '/' );
}

// Сведения Moonraker. Сразу после загрузки их может еще не быть - ждем до 15 с
export function loadMeta( filename ){
    const started = Date.now();
    const attempt = () => fetch( api( '/server/files/metadata?filename=' + encodeURIComponent( filename ) ), { cache: 'no-store' } )
    .then( ( response ) => response.ok ? response.json() : Promise.reject( response.status ) )
    .then( ( json ) => json.result )
    .catch( ( e ) => {
        if( Date.now() - started > 15000 ){
            return Promise.reject( e );
        }
        return new Promise( ( resolve ) => setTimeout( resolve, 1000 ) ).then( attempt );
    } );
    return attempt();
}

function fetchText( filename, range ){
    return fetch( fileUrl( filename ), { cache: 'no-store', headers: range ? { Range: range } : {} } )
    .then( ( response ) => response.ok ? response.text() : Promise.reject( response.status ) );
}

// Какие пластики использует файл - ищем в самом файле, по порядку; не нашли однозначно - спрашиваем.
// Заодно в .gcode: свои SAVE_VARIABLE value_tN (при печати перезапишут выбор окна) и строка старта: PRINT_START
// на Q2, BOX_PRINT_START на Plus 5.
// start: номер пластика старта, false - строки старта в файле нет, null - не знаем (большой файл)
export function analyzeFile( filename, meta ){
    const result = { tools: null, source: '', reason: '', fixed: {}, start: null, startAdded: false };
    const plain = !/\.3mf$/i.test( filename );
    let chain = Promise.resolve();

    if( meta.used_extruders?.length ){
        result.tools = meta.used_extruders.map( ( n ) => parseInt( n, 10 ) );
        result.source = 'meta';
    }
    if( plain ){
        // Небольшой файл читаем целиком: тогда «строки нет» - точно. Большой - начало и конец
        const whole = meta.size <= 5 * 1024 * 1024;
        const parts = whole
            ? fetchText( filename ).then( ( text ) => [ text, text ] )
            : Promise.all( [ fetchText( filename, 'bytes=0-65535' ), fetchText( filename, 'bytes=-300000' ) ] );
        chain = parts.then( ( [ head, tail ] ) => {
            // Назначения слотов в самом файле (Orca 2.5.0, калибраторы K3D)
            head.replace( /^SAVE_VARIABLE VARIABLE=value_t(\d+) VALUE=['"]+slot(\d+)['"]+/gim, ( line, t, slot ) => {
                result.fixed[ parseInt( t, 10 ) ] = parseInt( slot, 10 );
            } );
            // Старт: BOX_PRINT_START заправляет слот value_t<EXTRUDER>, без EXTRUDER - value_t0 (на Q2 его вызывает
            // PRINT_START, gcode_macro.cfg); на Plus 5 BOX_PRINT_START стоит в G-коде сам (профиль Qidi X-Plus 5 в QIDI
            // Studio и Orca), как он там выбирает слот - не проверено. Без этих строк Box на старте ничего не заправляет
            const start = head.match( /^(?:BOX_PRINT_START|PRINT_START)\b(.*)$/im );
            if( start ){
                const m = start[1].match( /\bEXTRUDER=(\d+)/i );
                result.start = m ? parseInt( m[1], 10 ) : 0;
            } else if( whole ){
                result.start = false;
            }
            if( result.tools ){
                return;
            }
            // Конец файла: расход по пластикам, строка Orca "; filament used [g] = a, b, ..."
            const m = tail.match( /^; filament used \[g\] = (.+)$/m );
            if( m ){
                const used = m[1].split( ',' ).map( ( x, i ) => ( { i, g: parseFloat( x ) } ) ).filter( ( x ) => x.g > 0 );
                if( used.length ){
                    result.tools = used.map( ( x ) => x.i );
                    result.source = 'footer';
                    return;
                }
            }
            // Небольшой файл без сведений (калибраторы, ручной G-код) - команды смены инструмента
            if( whole ){
                const found = new Set();
                head.replace( /^T(\d+)\b/gim, ( line, t ) => found.add( parseInt( t, 10 ) ) );
                if( found.size ){
                    result.tools = [ ...found ].sort( ( a, b ) => a - b );
                    result.source = 'tcodes';
                }
            }
        } ).catch( ( e ) => console.log( e ) );
    }
    return chain.then( () => {
        // Пластик старта - тоже в список: с него начинается печать, даже если команды T для него нет
        if( result.start !== null && result.start !== false ){
            if( !result.tools ){
                result.tools = [ result.start ];
                result.source = 'start';
            } else if( !result.tools.includes( result.start ) ){
                result.tools = result.tools.concat( [ result.start ] ).sort( ( a, b ) => a - b );
                result.startAdded = true;
            }
        }
        if( result.start === false ){
            result.reason = result.tools ? 'noStart' : 'noStartNoTools';
        } else if( !result.tools ){
            result.reason = plain ? 'noInfo' : 'noTools';
        }
        return result;
    } );
}

// Пластина - из пути миниатюры .thumbs/<файл>/plate_N.png (наша правка metadata.py); нет - 1
export function plateOf( meta ){
    for( const t of meta.thumbnails || [] ){
        const m = String( t.relative_path || '' ).match( /plate_(\d+)\.png$/ );
        if( m ){
            return parseInt( m[1], 10 );
        }
    }
    return 1;
}

function parseColor( value ){
    const hex = String( value || '' ).replace( '#', '' ).toUpperCase();
    if( !/^[0-9A-F]{6}([0-9A-F]{2})?$/.test( hex ) ){
        return null;
    }
    return { rgb: hexToRgb( hex.slice( 0, 6 ) ), alpha: hex.length === 8 ? parseInt( hex.slice( 6 ), 16 ) : null };
}

// Расстояние цветов как у окна QIDI: сумма квадратов разностей R, G, B, порога нет.
// Прозрачность - только если она есть с обеих сторон, и решает только ничью по цвету
function distance( a, b ){
    if( !a || !b ){
        return { color: Infinity, alpha: 0 };
    }
    const color = a.rgb.reduce( ( s, c, i ) => s + ( c - b.rgb[ i ] ) * ( c - b.rgb[ i ] ), 0 );
    const alpha = a.alpha !== null && b.alpha !== null ? Math.abs( a.alpha - b.alpha ) : 0;
    return { color, alpha };
}

// Слоты Box с прутком (внешней катушки в списке нет, как у QIDI)
export function availableSlots( printer ){
    const boxes = printer.box_extras?.boxes || [];
    let slots = [];
    boxes.forEach( ( box, b ) => {
        if( box.is_online !== 1 ){
            return;
        }
        [ 0, 1, 2, 3 ].forEach( ( k ) => {
            const info = slotInfo( printer, b * 4 + k );
            if( info.present ){
                slots.push( info );
            }
        } );
    } );
    return slots;
}

// Пластик файла номер n: тип, профиль, цвет
export function fileFilament( meta, n ){
    const types = String( meta.filament_type || '' ).split( ';' );
    const names = String( meta.filament_name || '' ).split( ';' );
    const colors = meta.preset_colours || [];
    const profile = ( names[ n ] || '' ).replace( /^"|"$/g, '' ).trim();
    return {
        n,
        type: ( types[ n ] || '' ).replace( /^"|"$/g, '' ).trim(),
        profile,
        base: profile.split( ' @' )[0].trim(),
        color: colors[ n ] || '',
    };
}

// Подбор: по коду (имя профиля без @… -> запись базы -> код), иначе по типу; из подходящих - ближайший цвет;
// ничья по цвету - не выбираем. Пластики по порядку, каждый слот одному (docs/fluidd_fix/print_dialog.md, 7.3)
export function autoAssign( filaments, slots ){
    const codes = fluidd.state.codes || {};
    const taken = new Set();
    return filaments.map( ( f ) => {
        const free = slots.filter( ( s ) => !taken.has( s.n ) );
        const code = codes[ f.base ];
        let how = 'byCode';
        let candidates = code ? free.filter( ( s ) => s.code === code ) : [];
        if( !candidates.length ){
            how = 'byType';
            candidates = free.filter( ( s ) => s.type === f.type );
        }
        if( !candidates.length ){
            return { slot: null, how: 'none', code };
        }
        const target = parseColor( f.color );
        const scored = candidates.map( ( s ) => ( { s, d: distance( target, parseColor( s.colors[0] ) ) } ) );
        const best = Math.min( ...scored.map( ( x ) => x.d.color ) );
        let near = scored.filter( ( x ) => x.d.color === best );
        if( near.length > 1 ){
            const alpha = Math.min( ...near.map( ( x ) => x.d.alpha ) );
            near = near.filter( ( x ) => x.d.alpha === alpha );
        }
        if( near.length > 1 ){
            return { slot: null, how: 'tie', choices: near.map( ( x ) => x.s.n ), code, count: candidates.length };
        }
        taken.add( near[0].s.n );
        return { slot: near[0].s.n, how, code, count: candidates.length };
    } );
}

// Запуск: value_tN для выбранных слотов (кроме заданных в самом файле), затем печать с пластиной.
// То же пишут окно QIDI и Orca при отправке; plateindex Moonraker QIDI принимает (klippy_apis.py, строка 126)
export function startPrint( filename, assignments, plate, emit ){
    const lines = assignments.filter( ( a ) => a.slot !== null ).map( ( a ) => 'SAVE_VARIABLE VARIABLE=value_t' + a.n + " VALUE=\"'slot" + a.slot + "'\"" );
    if( lines.length ){
        sendGcode( lines.join( '\n' ) );
    }
    emit( 'printer.print.start', { dispatch: 'void', params: { filename, plateindex: String( plate ) } } );
    if( fluidd.root.$route.path !== '/' ){
        fluidd.root.$router.push( { path: '/' } );
    }
}
