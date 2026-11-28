<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<template>
    <!-- Карточка Fluidd: сворачивание, перетаскивание и место в раскладке главной - как у штатных карточек -->
    <component
        :is="card"
        :title="$t( 'app.box.label.title' )"
        :help-tooltip="$t( 'app.box.tooltip.control_filament' )"
        icon="$box"
        layout-path="dashboard.box-card"
        data-qidi-box-sync
        draggable
        collapsable
    >
        <div class="pa-3">
            <div class="d-flex flex-wrap" style="gap: 8px">
                <div :class="sheet" class="pa-2 d-flex flex-column align-center">
                    <div class="text-caption text--secondary mb-1">{{ $t( 'qidi_box_sync.external' ) }}</div>
                    <BoxSlot
                        :info="slotInfo( 16 )"
                        :active="selected === 16"
                        :dark="dark"
                        :primary="primary"
                        @select="select"
                    />
                </div>
                <div v-if="current" :class="sheet" class="pa-2 flex-grow-1">
                    <div class="d-flex align-center flex-wrap mb-1" style="gap: 4px">
                        <!-- Вкладки - только у Box на связи и только когда их больше одного -->
                        <template v-if="boxes.length > 1">
                            <div
                                v-for="( x, i ) in boxes"
                                :key="x.b"
                                :class="i === tab ? 'primary--text font-weight-medium' : 'text--secondary'"
                                :style="{ cursor: 'pointer', borderBottom: '2px solid ' + ( i === tab ? primary : 'transparent' ) }"
                                @click="tab = i"
                                class="px-4 py-1 rounded text-body-2"
                            >{{ $t( 'qidi_box_sync.box' ) }} {{ x.b + 1 }}</div>
                        </template>
                        <span v-else class="text-body-2 font-weight-medium">{{ $t( 'qidi_box_sync.box' ) }} {{ current.b + 1 }}</span>
                        <span class="ml-auto text-caption text--secondary">{{ current.box.aht20_humidity }} % · {{ Math.round( current.box.aht20_temp ) }} °C</span>
                    </div>
                    <div class="d-flex flex-wrap justify-space-around" style="gap: 2px">
                        <BoxSlot
                            v-for="k in [ 0, 1, 2, 3 ]"
                            :key="k"
                            :info="slotInfo( current.b * 4 + k )"
                            :active="selected === current.b * 4 + k"
                            :dark="dark"
                            :primary="primary"
                            @select="select"
                        />
                    </div>
                </div>
            </div>

            <div v-if="selectedInfo" class="mt-3">
                <div class="text-subtitle-1 font-weight-medium">{{ selectedLabel }} | {{ selectedInfo.present ? ( selectedInfo.vendor + ' ' + selectedInfo.filament ).trim() || '?' : $t( 'qidi_box_sync.empty' ) }}</div>
                <div v-if="selectedInfo.present" class="text-body-2 text--secondary">{{ selectedLine }}</div>
                <!-- Две колонки: слева пластик и цвет, справа кнопки слота; на узкой карточке правая уходит вниз -->
                <div class="d-flex flex-wrap align-start" style="gap: 0 24px">
                    <SlotEditor
                        v-if="selectedInfo.present"
                        :key="selected"
                        :info="selectedInfo"
                        :locked="locked"
                        :dark="dark"
                        :primary="primary"
                        style="flex: 1 1 320px; max-width: 420px"
                    />
                    <!-- У внешней катушки кнопок нет: ею управляет экран, ветку команд для нее мы не разбирали -->
                    <SlotActions
                        v-if="selectedInfo.present && selected !== 16"
                        :info="selectedInfo"
                        :label="selectedLabel"
                        style="flex: 1 1 240px; max-width: 360px"
                    />
                </div>
            </div>
            <!-- Идущая операция - как у Fluidd в статусе печати: тонкая бегущая полоса цвета темы и текст под ней -->
            <div v-if="busy" class="mt-3">
                <div :class="dark ? 'theme--dark' : 'theme--light'" class="v-progress-linear v-progress-linear--visible" style="height: 4px">
                    <div class="v-progress-linear__background primary" style="opacity: 0.3; left: 0; width: 100%"></div>
                    <div class="v-progress-linear__indeterminate v-progress-linear__indeterminate--active">
                        <div class="v-progress-linear__indeterminate long primary"></div>
                        <div class="v-progress-linear__indeterminate short primary"></div>
                    </div>
                </div>
                <div class="mt-1 text-body-2 text--secondary">{{ $t( 'qidi_box_sync.busy', { slot: activeLabel } ) }}</div>
            </div>
        </div>
    </component>
</template>

<script>
import { fluidd, controller, slotInfo, slotLabel, boxBusy, slotLocked } from '../printer';

import BoxSlot from './BoxSlot.vue';
import SlotActions from './SlotActions.vue';
import SlotEditor from './SlotEditor.vue';

export default {
    name: 'BoxCard',
    components: {
        BoxSlot,
        SlotActions,
        SlotEditor,
    },
    data(){
        return {
            card: fluidd.card,
            selected: null,
            tab: 0,
        };
    },
    computed: {
        printer(){
            return this.$store.state.printer.printer;
        },
        dark(){
            return this.$vuetify.theme.dark;
        },
        primary(){
            return this.$vuetify.theme.currentTheme.primary;
        },
        sheet(){
            return [ 'v-sheet', 'v-sheet--outlined', 'rounded', this.dark ? 'theme--dark' : 'theme--light' ];
        },
        boxes(){
            return ( this.printer.box_extras?.boxes || [] ).map( ( box, b ) => ( { box, b } ) ).filter( ( x ) => x.box.is_online === 1 );
        },
        current(){
            return this.boxes[ this.tab ] || this.boxes[0];
        },
        selectedInfo(){
            return this.selected === null ? null : this.slotInfo( this.selected );
        },
        selectedLabel(){
            return slotLabel( this.selected, this );
        },
        selectedLine(){
            const info = this.selectedInfo;
            return [
                info.type,
                info.colors.join( ' ' ),
                info.code,
                info.maxTemp ? this.$t( 'qidi_box_sync.temp', { temp: info.maxTemp } ) : '',
                info.loaded ? this.$t( 'qidi_box_sync.loaded' ) : '',
            ].filter( Boolean ).join( ' · ' );
        },
        busy(){
            return boxBusy( this.printer );
        },
        locked(){
            return slotLocked( this.printer );
        },
        activeLabel(){
            return slotLabel( parseInt( String( controller( this.printer ).operation?.active_slot ).replace( 'slot', '' ), 10 ), this );
        },
    },
    methods: {
        slotInfo( n ){
            return slotInfo( this.printer, n );
        },
        select( n ){
            this.selected = n;
        },
    },
}
</script>
