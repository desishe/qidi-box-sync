// SPDX-License-Identifier: GPL-3.0-or-later
// Цвета: hex 'RRGGBB' <-> [ r, g, b ] 0-255 <-> HSV и HSL (оттенок 0-360, остальное 0-1)

export function hexToRgb( hex ){
    return [ 0, 2, 4 ].map( ( i ) => parseInt( hex.substr( i, 2 ), 16 ) );
}

export function rgbToHex( rgb ){
    return rgb.map( ( c ) => Math.round( c ).toString( 16 ).padStart( 2, '0' ) ).join( '' ).toUpperCase();
}

export function rgbToHsv( rgb ){
    const [ r, g, b ] = rgb.map( ( c ) => c / 255 );
    const max = Math.max( r, g, b );
    const d = max - Math.min( r, g, b );
    let h = 0;
    if( d ){
        h = max === r ? ( g - b ) / d % 6 : max === g ? ( b - r ) / d + 2 : ( r - g ) / d + 4;
    }
    return { h: ( h * 60 + 360 ) % 360, s: max ? d / max : 0, v: max };
}

export function hsvToRgb( hsv ){
    const f = ( n ) => {
        const k = ( n + hsv.h / 60 ) % 6;
        return hsv.v * ( 1 - hsv.s * Math.max( 0, Math.min( k, 4 - k, 1 ) ) ) * 255;
    };
    return [ f( 5 ), f( 3 ), f( 1 ) ];
}

export function rgbToHsl( rgb ){
    const hsv = rgbToHsv( rgb );
    const l = hsv.v * ( 1 - hsv.s / 2 );
    return { h: hsv.h, s: l === 0 || l === 1 ? 0 : ( hsv.v - l ) / Math.min( l, 1 - l ), l };
}

export function hslToRgb( hsl ){
    const v = hsl.l + hsl.s * Math.min( hsl.l, 1 - hsl.l );
    return hsvToRgb( { h: hsl.h, s: v ? 2 * ( 1 - hsl.l / v ) : 0, v } );
}

// Недавние цвета - в этом браузере
export function recentColors(){
    try {
        return JSON.parse( localStorage.getItem( 'qidi-box-sync-recent' ) ) || [];
    } catch( e ){
        return [];
    }
}

export function rememberColor( hex ){
    localStorage.setItem( 'qidi-box-sync-recent', JSON.stringify( [ hex ].concat( recentColors().filter( ( c ) => c !== hex ) ).slice( 0, 12 ) ) );
}
