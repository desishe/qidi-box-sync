<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<template>
    <!-- Кнопки слота Box: заправка, выгрузка и выброс греют сопло и двигают пруток - только после подтверждения -->
    <div class="mt-3">
        <!-- Две колонки кнопок во всю ширину, как в карточках Fluidd (сетка стола) -->
        <div class="d-flex flex-wrap" style="gap: 8px">
            <div v-for="a in actions" :key="a.command" style="width: calc(50% - 4px)">
                <FluiddButton :disabled="!a.enabled" :tip="a.tip" @click="press( a )" block>{{ a.title }}</FluiddButton>
            </div>
        </div>
        <div
            v-if="pending"
            class="mt-2 pa-2 rounded"
            style="border-left: 3px solid var(--v-warning-base, #FB8C00)"
        >
            <div class="text-body-2">{{ pending.question }}</div>
            <div class="d-flex mt-2" style="gap: 8px">
                <FluiddButton :disabled="!pending.enabled" @click="run( pending )" color="primary">{{ $t( 'qidi_box_sync.yes' ) }}</FluiddButton>
                <FluiddButton @click="pendingCommand = null">{{ $t( 'qidi_box_sync.cancel' ) }}</FluiddButton>
            </div>
        </div>
    </div>
</template>

<script>
import { boxBusy, slotInHead, headSlot, hubEmpty, slotCommand, slotLabel } from '../printer';

import FluiddButton from './FluiddButton.vue';

export default {
    name: 'SlotActions',
    components: {
        FluiddButton,
    },
    props: {
        info: { type: Object },
        label: { type: String },
    },
    data(){
        return { pendingCommand: null };
    },
    computed: {
        printer(){
            return this.$store.state.printer.printer;
        },
        // Во время печати и операций Box - ничего; на паузе можно, как у QIDI
        blocked(){
            return this.printer.print_stats?.state === 'printing' || boxBusy( this.printer );
        },
        // Подсказка: у активной кнопки - что она сделает, у погашенной - почему погашена (первая причина по порядку)
        actions(){
            const inHead = slotInHead( this.printer, this.info.n );
            // В голове пруток другого слота - заправка сначала отрежет его и уберет в Box (видно по шагам на экране)
            const head = headSlot( this.printer );
            const swap = head !== null && head !== this.info.n;
            const vars = { slot: this.label, temp: this.info.maxTemp || '?', head: swap ? slotLabel( head, this ) : '' };
            let common = null;
            if( this.printer.print_stats?.state === 'printing' ){
                common = 'qidi_box_sync.whyPrinting';
            } else if( boxBusy( this.printer ) ){
                common = 'qidi_box_sync.whyBusy';
            } else if( !this.info.present ){
                common = 'qidi_box_sync.whyEmpty';
            }
            const action = ( command, title, own, does, question ) => {
                const why = common || own;
                return {
                    command,
                    title,
                    enabled: !why,
                    tip: this.$t( why || does, vars ),
                    question: question ? this.$t( question, vars ) : null,
                };
            };
            return [
                action( 'LOAD_FILAMENT_CONTROL', this.$t( 'app.box.btn.load' ), inHead ? 'qidi_box_sync.whyInHead' : null,
                    swap ? 'qidi_box_sync.tipLoadSwap' : 'qidi_box_sync.tipLoad', swap ? 'qidi_box_sync.confirmLoadSwap' : 'qidi_box_sync.confirmLoad' ),
                action( 'UNLOAD_FILAMENT_CONTROL', this.$t( 'app.box.btn.unload' ), inHead ? null : 'qidi_box_sync.whyNotInHead',
                    'qidi_box_sync.tipUnload', 'qidi_box_sync.confirmUnload' ),
                action( 'EJECT_FILAMENT_CONTROL', this.$t( 'qidi_box_sync.eject' ), null, 'qidi_box_sync.tipEject', 'qidi_box_sync.confirmEject' ),
                // Метка - без подтверждения: сопло не греется, крутится только мотор слота
                action( 'READ_RFID', this.$t( 'qidi_box_sync.readTag' ), hubEmpty( this.printer ) ? null : 'qidi_box_sync.whyHub', 'qidi_box_sync.tipTag', null ),
            ];
        },
        // Состояние кнопки берем заново: пока висит вопрос, принтер мог начать печать или операцию Box
        pending(){
            return this.actions.find( ( a ) => a.command === this.pendingCommand ) || null;
        },
    },
    watch: {
        'info.n'(){
            this.pendingCommand = null;
        },
    },
    methods: {
        press( a ){
            if( a.question ){
                this.pendingCommand = a.command;
            } else {
                this.run( a );
            }
        },
        run( a ){
            if( a.enabled ){
                slotCommand( a.command, this.info.n );
            }
            this.pendingCommand = null;
        },
    },
}
</script>
