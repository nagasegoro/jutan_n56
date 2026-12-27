-- Optional (Qbox): add this entry to qbx_core/shared/vehicles.lua, inside the returned table.
-- It removes the harmless server warning "No vehicle type found for model: jutan_n56" when the carpet is
-- spawned with /car, and lets shops / garages know the carpet. Change `price` and `category` as you like.
-- 任意(Qbox): qbx_core/shared/vehicles.lua の、返している table の中に足します。
-- /car jutan_n56 のときの、サーバーの警告(害はない)が出なくなり、ショップ・ガレージが、この絨毯を知ることができます。

    jutan_n56 = {
        name = 'Jutan N56',
        brand = 'N.GORO',
        model = 'jutan_n56',
        price = 30000,
        category = 'motorcycles',
        type = 'bike',
        hash = `jutan_n56`,
    },
