<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<template>
    <!-- Окно печати с Box в стиле диалогов Fluidd (Vuetify 2): затемнение, карточка по центру -->
    <div>
        <div class="v-overlay v-overlay--active" :class="theme" style="z-index: 200">
            <div class="v-overlay__scrim" style="opacity: 0.46; background-color: rgb(33, 33, 33); border-color: rgb(33, 33, 33)"></div>
        </div>
        <div class="v-dialog__content v-dialog__content--active" style="z-index: 202" @click.self="$emit( 'close' )">
            <div class="v-dialog v-dialog--active v-dialog--scrollable" style="max-width: 640px; width: 100%">
                <div class="v-card v-sheet" :class="theme">
                    <div class="v-card__title card-heading py-2 px-4 text-subtitle-1 text-truncate d-block">{{ filename }}</div>
                    <div class="v-card__text pt-3" style="max-height: 70vh; overflow-y: auto">
                        <div v-if="phase === 'loading'" class="d-flex align-center" style="gap: 12px">
                            <div :class="theme" class="v-progress-linear v-progress-linear--visible flex-grow-1" style="height: 4px">
                                <div class="v-progress-linear__background primary" style="opacity: 0.3; left: 0; width: 100%"></div>
                                <div class="v-progress-linear__indeterminate v-progress-linear__indeterminate--active">
                                    <div class="v-progress-linear__indeterminate long primary"></div>
                                    <div class="v-progress-linear__indeterminate short primary"></div>
                                </div>
                            </div>
                            <span class="text-body-2 text--secondary">{{ $t( 'qidi_box_sync.loading' ) }}</span>
                        </div>
                        <div v-else-if="phase === 'error'" class="text-body-2 warning--text">{{ $t( 'qidi_box_sync.metaFailed' ) }}</div>
                        <template v-else>
                            <div class="d-flex align-center mb-3" style="gap: 16px">
                                <img v-if="thumb" :src="thumb" style="max-width: 96px; max-height: 96px" alt="">
                                <div class="text-body-2">
                                    <div>{{ summary }}</div>
                                    <div v-if="analysis.source" class="text-caption text--secondary mt-1">{{ $t( 'qidi_box_sync.source_' + analysis.source, { list: toolList } ) }}</div>
                                    <div v-if="analysis.startAdded" class="text-caption text--secondary">{{ $t( 'qidi_box_sync.startAdded', { n: analysis.start } ) }}</div>
                                </div>
                            </div>
                            <div v-if="analysis.reason" class="mb-3 text-body-2 warning--text">{{ $t( 'qidi_box_sync.' + analysis.reason ) }}</div>
                            <div v-if="fixedList" class="mb-3 text-body-2 warning--text">{{ $t( 'qidi_box_sync.fixedWarn', { list: fixedList } ) }}</div>
                            <!-- Строка на пластик файла: T, цвет и профиль из файла -> слот -> как найдено -->
                            <div
                                v-for="( row, i ) in rows"
                                :key="row.n"
                                :class="{ 'v-sheet--outlined': row.slot === null }"
                                :style="{ borderColor: row.slot === null ? 'var(--v-warning-base, #FB8C00)' : null }"
                                class="d-flex align-center flex-wrap py-2 px-2 rounded"
                                style="gap: 8px 12px"
                            >
                                <div
                                    class="d-flex align-center justify-center rounded-circle text-caption font-weight-medium"
                                    :style="{
                                        width: '32px',
                                        height: '32px',
                                        flex: 'none',
                                        background: row.file && row.file.color ? row.file.color.slice( 0, 7 ) : 'transparent',
                                        color: textColor( row.file && row.file.color ),
                                        border: '1px solid rgba(128, 128, 128, 0.5)',
                                    }"
                                >T{{ row.n }}</div>
                                <div style="flex: 1 1 160px; min-width: 0">
                                    <div class="text-body-2 text-truncate">{{ row.file && row.file.base || $t( 'qidi_box_sync.unknownFilament' ) }}</div>
                                    <div class="text-caption text--secondary">{{ row.file ? row.file.type : $t( 'qidi_box_sync.nowInSlot', { n: row.n, slot: currentSlot( row.n ) } ) }}</div>
                                </div>
                                <div class="d-flex align-center" style="flex: 1 1 220px; gap: 8px">
                                    <div class="rounded" :style="{ width: '20px', height: '20px', flex: 'none', background: slotColor( row.slot ), border: '1px solid rgba(128, 128, 128, 0.5)' }"></div>
                                    <select
                                        :class="theme"
                                        :disabled="row.how === 'fixed'"
                                        @change="choose( i, $event.target.value )"
                                        class="v-sheet v-sheet--outlined rounded px-2 py-1 text-body-2 flex-grow-1"
                                        style="color: inherit; background: transparent; appearance: auto"
                                    >
                                        <option v-if="row.slot === null" value="" selected :style="option">{{ $t( 'qidi_box_sync.chooseSlot' ) }}</option>
                                        <option
                                            v-for="s in slotsFor( row )"
                                            :key="s.n"
                                            :value="s.n"
                                            :selected="s.n === row.slot"
                                            :style="option"
                                        >{{ s.label }}</option>
                                    </select>
                                </div>
                                <div class="text-caption text--secondary" style="flex: 1 0 100%; padding-left: 44px">{{ howText( row ) }}</div>
                            </div>
                            <div v-if="question" class="mt-3 pa-2 rounded text-body-2" style="border-left: 3px solid var(--v-warning-base, #FB8C00)">{{ question }}</div>
                        </template>
                    </div>
                    <div class="v-card__actions px-4 pb-3 d-flex justify-end" style="gap: 8px">
                        <FluiddButton @click="$emit( 'close' )">{{ $t( 'qidi_box_sync.cancel' ) }}</FluiddButton>
                        <FluiddButton
                            :disabled="!canPrint"
                            :tip="canPrint ? '' : $t( 'qidi_box_sync.needSlots' )"
                            @click="print"
                            color="primary"
                        >{{ question ? $t( 'qidi_box_sync.printAnyway' ) : $t( 'app.general.btn.print' ) }}</FluiddButton>
                    </div>
                </div>
            </div>
        </div>
    </div>
</template>

<script>
import { slotLabel } from '../printer';
import { loadMeta, analyzeFile, plateOf, availableSlots, fileFilament, autoAssign, startPrint } from '../printJob';

import FluiddButton from './FluiddButton.vue';

export default {
    name: 'PrintDialog',
    components: {
        FluiddButton,
    },
    props: {
        filename: { type: String },
        // Исходный $socket.emit Fluidd: печать уходит мимо нашего перехвата
        emit: { type: Function },
    },
    data(){
        return {
            phase: 'loading',
            meta: {},
            analysis: { tools: null, source: '', reason: '', fixed: {}, start: null, startAdded: false },
            rows: [],
            question: '',
        };
    },
    mounted(){
        loadMeta( this.filename )
        .then( ( meta ) => {
            this.meta = meta;
            return analyzeFile( this.filename, meta );
        } )
        .then( ( analysis ) => {
            this.analysis = analysis;
            this.rows = this.buildRows();
            this.phase = 'ready';
        } )
        .catch( ( e ) => {
            console.log( e );
            this.phase = 'error';
        } );
    },
    computed: {
        printer(){
            return this.$store.state.printer.printer;
        },
        theme(){
            return this.$vuetify.theme.dark ? 'theme--dark' : 'theme--light';
        },
        option(){
            return { background: this.$vuetify.theme.dark ? '#2A2A2E' : '#FFFFFF' };
        },
        slots(){
            return availableSlots( this.printer ).map( ( s ) => Object.assign( {}, s, {
                label: slotLabel( s.n, this ) + ' - ' + ( ( s.vendor + ' ' + s.filament ).trim() || '?' ) + ( s.type ? ' (' + s.type + ')' : '' ),
            } ) );
        },
        plate(){
            return plateOf( this.meta );
        },
        thumb(){
            const thumbs = ( this.meta.thumbnails || [] ).slice().sort( ( a, b ) => b.width - a.width );
            if( !thumbs.length ){
                return '';
            }
            const dir = this.filename.split( '/' ).slice( 0, -1 ).join( '/' );
            return ( this.$store.state.config.apiUrl || '' ) + '/server/files/gcodes/' + ( dir ? dir + '/' : '' ) + thumbs[0].relative_path;
        },
        // Одна строка с подписями: время, расход, пластина
        summary(){
            let parts = [];
            if( this.meta.estimated_time ){
                const t = Math.round( this.meta.estimated_time );
                const h = Math.floor( t / 3600 );
                const m = Math.round( t % 3600 / 60 );
                parts.push( this.$t( 'qidi_box_sync.time', { value: h ? this.$t( 'qidi_box_sync.hoursMinutes', { h, m } ) : this.$t( 'qidi_box_sync.minutes', { m } ) } ) );
            }
            if( this.meta.filament_weight_total ){
                parts.push( this.$t( 'qidi_box_sync.weight', { g: Math.round( this.meta.filament_weight_total * 10 ) / 10 } ) );
            }
            parts.push( this.$t( 'qidi_box_sync.plate', { n: this.plate } ) );
            return parts.join( ' · ' );
        },
        toolList(){
            return ( this.analysis.tools || [] ).map( ( n ) => 'T' + n ).join( ', ' );
        },
        // Назначения из самого файла (.gcode из Orca) - при печати перезапишут выбор, здесь не меняются
        fixedList(){
            const list = Object.keys( this.analysis.fixed ).map( ( t ) => 'T' + t + ' -> ' + slotLabel( this.analysis.fixed[ t ], this ) );
            return list.join( ', ' );
        },
        // Без строк можно только файлу без PRINT_START и без команд T: Box в нем ничего не заправляет
        canPrint(){
            return this.phase === 'ready' && ( this.rows.length > 0 || this.analysis.start === false ) && this.rows.every( ( row ) => row.slot !== null );
        },
    },
    methods: {
        buildRows(){
            const tools = this.analysis.tools || ( this.analysis.start === false ? [] : [ 0 ] );
            // Номер пластика есть, а имени и типа нет (ручной G-код с T0, T1) - пластик не указан
            const filaments = tools.map( ( n ) => this.analysis.tools ? fileFilament( this.meta, n ) : null ).map( ( f ) => f && ( f.type || f.base ) ? f : null );
            // Пластики, назначенные в самом файле, в подбор не идут
            const free = filaments.filter( ( f, i ) => f && this.analysis.fixed[ tools[ i ] ] === undefined );
            const picked = autoAssign( free, this.slots );
            return tools.map( ( n, i ) => {
                const f = filaments[ i ];
                if( this.analysis.fixed[ n ] !== undefined ){
                    return { n, file: f, slot: this.analysis.fixed[ n ], how: 'fixed' };
                }
                if( !f ){
                    return { n, file: null, slot: null, how: 'unknown' };
                }
                const a = picked[ free.indexOf( f ) ];
                return { n, file: f, slot: a.slot, how: a.how, choices: a.choices, code: a.code, count: a.count };
            } );
        },
        // Ручной выбор: занятый другим пластиком слот - меняются местами (как у QIDI)
        choose( i, value ){
            const slot = value === '' ? null : parseInt( value, 10 );
            const other = this.rows.findIndex( ( row, k ) => k !== i && row.slot === slot && row.how !== 'fixed' );
            if( other >= 0 ){
                this.rows[ other ].slot = this.rows[ i ].slot;
                this.rows[ other ].how = 'manual';
            }
            this.rows[ i ].slot = slot;
            this.rows[ i ].how = 'manual';
            this.question = '';
        },
        // В списке - все слоты Box с прутком; у назначенного в файле - и тот слот, даже если он пуст
        slotsFor( row ){
            if( row.how === 'fixed' && !this.slots.some( ( s ) => s.n === row.slot ) ){
                return this.slots.concat( [ { n: row.slot, label: slotLabel( row.slot, this ) } ] );
            }
            return this.slots;
        },
        slotColor( n ){
            const s = this.slots.find( ( x ) => x.n === n );
            return s && s.colors[0] ? s.colors[0] : 'transparent';
        },
        currentSlot( n ){
            const value = this.printer.save_variables?.variables?.[ 'value_t' + n ];
            const m = String( value || '' ).match( /slot(\d+)/ );
            return m ? slotLabel( parseInt( m[1], 10 ), this ) : '?';
        },
        textColor( color ){
            const m = String( color || '' ).match( /^#?([0-9A-F]{2})([0-9A-F]{2})([0-9A-F]{2})/i );
            if( !m ){
                return 'inherit';
            }
            const y = parseInt( m[1], 16 ) * 0.299 + parseInt( m[2], 16 ) * 0.587 + parseInt( m[3], 16 ) * 0.114;
            return y > 125 ? '#000000' : '#FFFFFF';
        },
        // Под строкой - полностью, как найден слот и почему именно он
        howText( row ){
            const vars = {
                slots: ( row.choices || [] ).map( ( n ) => slotLabel( n, this ) ).join( ', ' ),
                slot: row.slot === null ? '' : slotLabel( row.slot, this ),
                code: row.code || '',
                type: row.file ? row.file.type : '',
                count: row.count || 0,
            };
            if( row.how === 'fixed' && !this.slots.some( ( s ) => s.n === row.slot ) ){
                return this.$t( 'qidi_box_sync.howFixedEmpty', vars );
            }
            if( ( row.how === 'byCode' || row.how === 'byType' ) && row.count > 1 ){
                return this.$t( 'qidi_box_sync.how_' + row.how + 'Nearest', vars );
            }
            return this.$t( 'qidi_box_sync.how_' + row.how, vars );
        },
        // Слот другого типа - вопрос со всеми несовпадениями сразу (как в Spoolman), печать по второму нажатию
        print(){
            if( !this.canPrint ){
                return;
            }
            if( !this.question ){
                const mismatch = this.rows.filter( ( row ) => {
                    const s = this.slots.find( ( x ) => x.n === row.slot );
                    return row.file && row.file.type && ( !s || s.type !== row.file.type );
                } ).map( ( row ) => {
                    const s = this.slots.find( ( x ) => x.n === row.slot );
                    return 'T' + row.n + ' ' + row.file.type + ' <- ' + slotLabel( row.slot, this ) + ' ' + ( s ? s.type : this.$t( 'qidi_box_sync.empty' ) );
                } );
                if( mismatch.length ){
                    this.question = this.$t( 'qidi_box_sync.typeMismatch', { list: mismatch.join( ', ' ) } );
                    return;
                }
            }
            startPrint( this.filename, this.rows.filter( ( row ) => row.how !== 'fixed' ), this.plate, this.emit );
            this.$emit( 'close' );
        },
    },
}
</script>
