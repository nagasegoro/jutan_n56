fx_version 'cerulean'
game 'gta5'
lua54 'yes'

name 'jutan_n56'
author 'N.GORO & Claude'
description 'Jutan N56 - a flying magic carpet for two. / 2 人で乗れる、空飛ぶ魔法の絨毯。'
version '0.1.0'
license 'MIT'

files {
    'data/vehicles.meta',
    'data/handling.meta',
    'data/carvariations.meta',
}

data_file 'HANDLING_FILE'          'data/handling.meta'
data_file 'VEHICLE_METADATA_FILE'  'data/vehicles.meta'
data_file 'VEHICLE_VARIATION_FILE' 'data/carvariations.meta'
data_file 'DLC_ITYP_REQUEST'       'stream/jutan_n56.ytyp'

client_scripts { 'client.lua', 'cloth.lua', 'hover.lua', 'landing.lua' }
