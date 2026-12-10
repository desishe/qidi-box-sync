// SPDX-License-Identifier: GPL-3.0-or-later
// Панель QIDI Box для Fluidd QIDI (Q2 01.01.03.04): свой файл рядом со сборкой, сама сборка не правится.
// Подключается строкой <script defer src="./qidi_box_sync/box.js?v=<8 знаков MD5 box.js>"></script> в ~/fluidd/index.html
// (номер версии - чтобы браузер не держал старый файл в кэше).
// Ставит и убирает плагин Orca «QIDI Box Sync» (раздел «Fluidd patch»): берет файлы из dist/, строку ищет с ?v= и без.
// Способ и решения - docs/filament_base/plan.md, этап 6.
// На принтер панель шлет те же команды, что экран, только по кнопкам (printer.js):
// UPDATE_FILAMENT_INFORMATION SLOT=<n> COLOR='<RRGGBB>' VENDOR='<производитель>' FILAMENT='<пластик>'
// LOAD_FILAMENT_CONTROL / UNLOAD_FILAMENT_CONTROL / EJECT_FILAMENT_CONTROL SLOT=<n> - после подтверждения
// READ_RFID SLOT=<n>
// Окно печати (docs/fluidd_fix/print_dialog.md, раздел 7) - по своей кнопке «Печать»:
// SAVE_VARIABLE VARIABLE=value_t<N> VALUE="'slot<M>'", затем printer.print.start с plateindex
import { fluidd, loadDb, watchController } from './printer';
import ru from './i18n/ru.json';
import en from './i18n/en.json';

import BoxCard from './components/BoxCard.vue';
import PrintDialog from './components/PrintDialog.vue';

let mounted = [];
let dialog = null;

// Открытые вкладки подхватывают обновление или удаление патча, когда меняются его файлы.
function watchPatch( script ){
    const indexUrl = new URL( '../index.html', script.src );
    const scripts = 'script[src="./assets/index-nyEzQB9T.js"]';
    const patch = 'script[src^="./qidi_box_sync/box.js"]';
    let revision = null;
    async function check(){
        try {
            if( document.hidden || dialog ){
                return;
            }
            const response = await fetch( indexUrl, { cache: 'no-store' } );
            if( !response.ok ){
                return;
            }
            const index = new DOMParser().parseFromString( await response.text(), 'text/html' );
            if( !index.querySelector( scripts ) ){
                return;
            }
            if( index.querySelector( patch )?.getAttribute( 'src' ) !== script.getAttribute( 'src' ) ){
                location.reload();
                return;
            }
            const box = await fetch( script.src, { method: 'HEAD', cache: 'no-store' } );
            if( box.ok ){
                const updated = box.headers.get( 'ETag' );
                if( revision && updated && updated !== revision ){
                    location.reload();
                    return;
                }
                revision = updated;
            }
        } catch {
            // Fluidd or Moonraker can be temporarily unavailable during the update.
        } finally {
            setTimeout( check, 10000 );
        }
    }
    check();
}

// Компоненты Fluidd в сборке не глобальные, берем конструктор карточки у живого экземпляра на странице
function findComponent( test ){
    let found = null;
    const walk = ( vm ) => {
        if( !found && test( vm ) ){
            found = vm.constructor;
        }
        if( !found ){
            vm.$children.forEach( walk );
        }
    };
    walk( fluidd.root );
    return found;
}

// Свои строки - в словарь Fluidd под qidi_box_sync.*; языка нет в нашем словаре - Fluidd берет английский.
// Fluidd подгружает словарь языка позже и заменяет его целиком - поэтому возвращаем строки, когда их нет.
function ensureMessages(){
    const i18n = fluidd.root.$i18n;
    // Проверяем каждый ключ: на странице может остаться словарь от прежней версии панели без новых строк
    const missing = ( locale, words ) => Object.keys( words ).some( ( key ) => i18n.messages[ locale ]?.qidi_box_sync?.[ key ] === undefined );
    if( missing( 'ru', ru ) ){
        i18n.mergeLocaleMessage( 'ru', { qidi_box_sync: ru } );
    }
    if( missing( 'en', en ) ){
        i18n.mergeLocaleMessage( 'en', { qidi_box_sync: en } );
    }
}

// Главная рисует пустой тег <box-card>: карточку QIDI убрала из сборки, а в раскладке она осталась.
// Монтируемся только в пустой тег без компонента за ним: вернет QIDI свою карточку - тега не будет.
function mount(){
    ensureMessages();
    fluidd.card = fluidd.card || findComponent( ( vm ) => vm.$props && 'layoutPath' in vm.$props );
    if( fluidd.card ){
        document.querySelectorAll( 'box-card' ).forEach( ( host ) => {
            if( host.__vue__ || host.querySelector( '[data-qidi-box-sync]' ) ){
                return;
            }
            // Родитель - ближайший компонент над тегом: от него Vuetify передает тему (светлая или темная)
            let parent = host.parentElement;
            while( parent && !parent.__vue__ ){
                parent = parent.parentElement;
            }
            const el = document.createElement( 'div' );
            host.style.display = 'block';
            host.appendChild( el );
            mounted.push( { host, vm: new fluidd.root.constructor( Object.assign( { parent: parent ? parent.__vue__ : fluidd.root }, BoxCard ) ).$mount( el ) } );
        } );
    }
    // Главная пересоздает тег при переходах и правке раскладки - старые экземпляры убираем
    mounted = mounted.filter( ( m ) => {
        if( !m.host.isConnected ){
            m.vm.$destroy();
            return false;
        }
        return true;
    } );
}

// Окно печати открывается, если Box включен и на связи, а своего окна QIDI в сборке нет (наше уступает)
function wantDialog(){
    const printer = fluidd.root.$store.state.printer.printer;
    const boxOn = printer.save_variables?.variables?.enable_box === 1;
    const online = ( printer.box_extras?.boxes || [] ).some( ( box ) => box.is_online === 1 );
    const qidi = findComponent( ( vm ) => vm.$options.components && 'FileSystemSelectLineDialog' in vm.$options.components );
    return boxOn && online && !qidi;
}

function openDialog( filename, emit ){
    if( dialog ){
        return;
    }
    // Родитель - v-app: от него Vuetify передает тему, окно - внутри .v-application, где действуют стили Vuetify
    const app = document.querySelector( '.v-application' );
    const el = document.createElement( 'div' );
    ( app || document.body ).appendChild( el );
    dialog = new fluidd.root.constructor( Object.assign( {
        parent: app?.__vue__ || fluidd.root,
        propsData: { filename, emit },
    }, PrintDialog ) ).$mount( el );
    dialog.$on( 'close', () => {
        dialog.$destroy();
        dialog.$el.remove();
        dialog = null;
    } );
}

// Все кнопки печати Fluidd шлют printer.print.start через $socket.emit - перехват в одном месте
function interceptPrint(){
    const socket = fluidd.root.$socket;
    const emit = socket.emit.bind( socket );
    socket.emit = ( method, options ) => {
        if( method === 'printer.print.start' && options?.params?.filename && wantDialog() ){
            openDialog( options.params.filename, emit );
            return;
        }
        return emit( method, options );
    };
}

// «Загрузить и напечатать»: загрузка с print=true (axios, XMLHttpRequest) - флаг снимаем, после загрузки - окно
function interceptUpload(){
    const send = XMLHttpRequest.prototype.send;
    XMLHttpRequest.prototype.send = function( body ){
        if( body instanceof FormData && body.get( 'print' ) === 'true' && wantDialog() ){
            body.delete( 'print' );
            const emit = fluidd.root.$socket.emit.bind( fluidd.root.$socket );
            this.addEventListener( 'load', () => {
                try {
                    const item = JSON.parse( this.responseText ).item || {};
                    if( this.status < 300 && item.root === 'gcodes' && item.path ){
                        openDialog( item.path, emit );
                    }
                } catch( e ){
                    console.log( e );
                }
            } );
        }
        return send.call( this, body );
    };
}

function start(){
    fluidd.root = document.querySelector( '#app' )?.__vue__?.$root;
    if( !fluidd.root || !fluidd.root.$store ){
        setTimeout( start, 500 );
        return;
    }
    fluidd.state = fluidd.root.constructor.observable( { db: null, codes: null, controller: null } );
    loadDb();
    watchController();
    interceptPrint();
    interceptUpload();
    let queued = false;
    new MutationObserver( () => {
        if( !queued ){
            queued = true;
            requestAnimationFrame( () => {
                queued = false;
                mount();
            } );
        }
    } ).observe( document.body, { childList: true, subtree: true } );
    mount();
}

if( document.currentScript ){
    watchPatch( document.currentScript );
}
start();
