<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<template>
    <!-- Смена пластика слота: изменения уходят на принтер только кнопкой «Применить» -->
    <div v-if="db" class="mt-1">
        <div style="max-width: 420px">
            <div class="d-flex align-center mt-2">
                <div class="text-body-2 text--secondary" style="width: 96px; flex: none">{{ $t( 'app.box.label.vendor' ) }}</div>
                <select
                    :class="field"
                    :disabled="locked"
                    style="color: inherit; background: transparent; appearance: auto"
                    @change="change( 'vendor', $event.target.value )"
                    class="flex-grow-1"
                >
                    <option v-for="v in vendors" :key="v" :value="v" :selected="v === value.vendor" :style="option">{{ v }}</option>
                </select>
            </div>
            <div class="d-flex align-center mt-2">
                <div class="text-body-2 text--secondary" style="width: 96px; flex: none">{{ $t( 'app.box.label.filament' ) }}</div>
                <select
                    :class="field"
                    :disabled="locked"
                    style="color: inherit; background: transparent; appearance: auto"
                    @change="change( 'filament', $event.target.value )"
                    class="flex-grow-1"
                >
                    <option v-for="v in filaments" :key="v" :value="v" :selected="v === value.filament" :style="option">{{ v }}</option>
                </select>
            </div>
            <div class="d-flex align-center mt-2">
                <div class="text-body-2 text--secondary" style="width: 96px; flex: none">{{ $t( 'app.box.label.color' ) }}</div>
                <div class="flex-grow-1">
                    <!-- Цвет слота - кнопкой открывает всплывающее окно выбора цвета -->
                    <div
                        ref="opener"
                        :style="{ gap: '8px', cursor: locked ? 'default' : 'pointer' }"
                        @click="picker = !locked && !picker"
                        class="d-inline-flex align-center"
                    >
                        <div class="rounded" :style="{ width: '36px', height: '24px', background: '#' + value.color, border: '1px solid rgba(128, 128, 128, 0.5)' }"></div>
                        <span class="text-caption text--secondary">#{{ value.color }}</span>
                    </div>
                    <ColorPicker
                        v-if="picker && !locked"
                        :color="value.color"
                        :anchor="$refs.opener"
                        :dark="dark"
                        :primary="primary"
                        @ok="change( 'color', $event ); picker = false"
                        @cancel="picker = false"
                    />
                    <!-- Быстрые образцы - палитра экрана -->
                    <div class="d-flex flex-wrap mt-1" style="gap: 4px">
                        <div
                            v-for="p in palette"
                            :key="p.color"
                            :title="colorName( p ) + ' #' + p.color"
                            :style="{
                                width: '18px',
                                height: '18px',
                                background: '#' + p.color,
                                cursor: locked ? 'default' : 'pointer',
                                border: '2px solid ' + ( value.color === p.color ? primary : 'rgba(128, 128, 128, 0.5)' ),
                            }"
                            @click="!locked && change( 'color', p.color )"
                            class="rounded-circle"
                        ></div>
                    </div>
                </div>
            </div>
        </div>
        <div v-if="locked" class="mt-2 text-caption text--secondary">{{ $t( 'qidi_box_sync.locked' ) }}</div>
        <div v-if="failed" class="mt-2 text-caption warning--text">{{ $t( 'qidi_box_sync.notApplied' ) }}</div>
        <div class="d-flex mt-3" style="gap: 8px; max-width: 420px">
            <div style="width: calc(50% - 4px)">
                <FluiddButton :disabled="locked || !changed || sending" @click="apply" color="primary" block>{{ $t( 'qidi_box_sync.apply' ) }}</FluiddButton>
            </div>
            <div style="width: calc(50% - 4px)">
                <FluiddButton :disabled="!edit || sending" @click="edit = null; picker = false" block>{{ $t( 'qidi_box_sync.cancel' ) }}</FluiddButton>
            </div>
        </div>
    </div>
    <div v-else-if="db === false" class="mt-2 text-caption warning--text">{{ $t( 'qidi_box_sync.noDb' ) }}</div>
</template>

<script>
import { fluidd, updateFilament } from '../printer';
import { PALETTE } from '../colors/qidi';

import ColorPicker from './ColorPicker.vue';
import FluiddButton from './FluiddButton.vue';

export default {
    name: 'SlotEditor',
    components: {
        ColorPicker,
        FluiddButton,
    },
    props: {
        info: { type: Object },
        locked: { type: Boolean },
        dark: { type: Boolean },
        primary: { type: String },
    },
    data(){
        return {
            edit: null,
            sending: false,
            failed: false,
            picker: false,
            palette: PALETTE,
        };
    },
    beforeDestroy(){
        clearTimeout( this.timer );
    },
    watch: {
        // Принтер прислал то же, что отправили, - поля снова показывают слот
        changed( value ){
            if( this.sending && !value ){
                this.done( false );
            }
        },
    },
    computed: {
        db(){
            return fluidd.state.db;
        },
        theme(){
            return this.dark ? 'theme--dark' : 'theme--light';
        },
        // Сброс стилей Vuetify прячет стрелку списка - возвращаем
        field(){
            return [ 'v-sheet', 'v-sheet--outlined', 'rounded', 'px-2', 'py-1', 'text-body-2', this.theme ];
        },
        option(){
            return { background: this.dark ? '#2A2A2E' : '#FFFFFF' };
        },
        slotColor(){
            return ( this.info.colors[0] || '#FAFAFA' ).replace( '#', '' );
        },
        value(){
            return this.edit || { vendor: this.info.vendor, filament: this.info.filament, color: this.slotColor };
        },
        // Пластик слота, которого нет в списке, тоже показываем: иначе список молча выберет другой
        vendors(){
            const vendors = Object.keys( this.db );
            return vendors.indexOf( this.value.vendor ) < 0 ? [ this.value.vendor ].concat( vendors ) : vendors;
        },
        filaments(){
            const filaments = this.db[ this.value.vendor ] || [];
            return filaments.indexOf( this.value.filament ) < 0 ? [ this.value.filament ].concat( filaments ) : filaments;
        },
        changed(){
            return this.value.vendor !== this.info.vendor || this.value.filament !== this.info.filament || this.value.color !== this.slotColor;
        },
    },
    methods: {
        change( key, value ){
            const next = Object.assign( {}, this.value, { [ key ]: value } );
            // Сменили производителя - пластик первый из его списка
            if( key === 'vendor' ){
                next.filament = ( this.db[ value ] || [] )[0] || '';
            }
            this.edit = next;
            this.failed = false;
        },
        apply(){
            const color = /^[0-9A-F]{6}$/.test( this.value.color ) ? this.value.color : 'FAFAFA';
            updateFilament( this.info.n, color, this.value.vendor, this.value.filament );
            // Поля держат отправленное, пока принтер не пришлет его же (около секунды), но не дольше 5 с:
            // иначе на миг мелькает прежний пластик слота; отказал принтер - покажется настоящее значение
            this.sending = true;
            this.failed = false;
            this.timer = setTimeout( () => this.done( true ), 5000 );
        },
        // Ответа нет за 5 с - поля показывают то, что реально в слоте, и предупреждение
        done( timeout ){
            clearTimeout( this.timer );
            this.failed = !!timeout;
            this.edit = null;
            this.sending = false;
        },
        // В русском интерфейсе у цветов экрана английское название - в скобках
        colorName( p ){
            return this.$i18n.locale === 'ru' ? p.ru + ' (' + p.en + ')' : p.en;
        },
    },
}
</script>
