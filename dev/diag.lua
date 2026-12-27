-- fxmanifest.lua に client_script 'dev/diag.lua' と server_script 'dev/server.lua' を足すと使える
-- 開発用(配布では読み込まない)
-- /jt_mate = となりに人を乗せる / 降ろす・/jt_sound <名前> = 音を替える・/jt_log <秒> = 記録
local MODEL = `jutan_n56`
local mate

local function send(...) TriggerServerEvent('jutan_n56:diag', table.concat({ ... }, ' ')) end
local function f(v) return ('%.2f'):format(v) end
local function v3(v) return ('(%.3f, %.3f, %.3f)'):format(v.x, v.y, v.z) end

local function carpet()
    local veh = GetVehiclePedIsIn(PlayerPedId(), false)
    return veh ~= 0 and GetEntityModel(veh) == MODEL and veh or nil
end

RegisterCommand('jt_mate', function()
    if mate and DoesEntityExist(mate) then DeleteEntity(mate) mate = nil return end
    local veh = carpet()
    if not veh then return end
    local hash = `a_f_y_hipster_01`
    RequestModel(hash)
    while not HasModelLoaded(hash) do Wait(20) end
    mate = CreatePedInsideVehicle(veh, 4, hash, 0, true, false)
    SetBlockingOfNonTemporaryEvents(mate, true)
    SetModelAsNoLongerNeeded(hash)
end, false)

RegisterCommand('jt_sound', function(_, args)
    local veh = carpet()
    if veh and args[1] then ForceUseAudioGameObject(veh, args[1]) send('sound', args[1]) end
end, false)

local function report(veh, tag)
    local ped = PlayerPedId()
    local cloth = ClothOf(veh)
    if cloth then
        local state = {}
        for _, c in ipairs({ 'hover', 'cruise', 'fast' }) do
            if IsEntityPlayingAnim(cloth.obj, 'jutan_n56@cloth', c, 3) then state[#state + 1] = c .. f(GetEntityAnimCurrentTime(cloth.obj, 'jutan_n56@cloth', c)) end
        end
        local tip = GetEntityBoneIndexByName(cloth.obj, 'tassel_lf_tip')
        send(tag, 'cloth', table.concat(state, ','), 'tip', tostring(tip), v3(GetOffsetFromEntityGivenWorldCoords(cloth.obj, GetWorldPositionOfEntityBone(cloth.obj, tip))))
    else
        send(tag, 'cloth none')
    end
    local r = GetEntityRotation(veh, 2)
    local function bone(id) return v3(GetOffsetFromEntityGivenWorldCoords(veh, GetPedBoneCoords(ped, id, 0.0, 0.0, 0.0))) end
    send(tag, 'speed', f(GetEntitySpeed(veh) * 3.6), 'height', f(GetEntityHeightAboveGround(veh)), 'pitch', f(r.x), 'roll', f(r.y), 'wheelsOnGround', tostring(IsVehicleOnAllWheels(veh)),
        'pelvis', bone(11816), 'head', bone(31086), 'Lfoot', bone(14201), 'Rfoot', bone(52301), 'Lhand', bone(18905), 'ped', v3(GetOffsetFromEntityGivenWorldCoords(veh, GetEntityCoords(ped))))
end

RegisterCommand('jt_log', function(_, args)
    CreateThread(function()
        for i = 1, tonumber(args[1]) or 20 do
            local veh = carpet()
            if veh then report(veh, 'log' .. i) end
            Wait(1000)
        end
    end)
end, false)

CreateThread(function()
    local last
    while true do
        local veh = carpet()
        if veh and veh ~= last then
            send('seats', tostring(GetVehicleModelNumberOfSeats(MODEL)), 'bike', tostring(IsThisModelABike(MODEL)), 'wheels', tostring(GetVehicleNumberOfWheels(veh)))
            Wait(1500)
            for i = 1, 40 do
                if carpet() ~= veh then break end
                report(veh, 'auto' .. i)
                Wait(1500)
            end
        end
        last = veh
        Wait(500)
    end
end)

CreateThread(function()
    while true do
        local ped = PlayerPedId()
        local veh = GetVehiclePedIsTryingToEnter(ped)
        if veh ~= 0 and GetEntityModel(veh) == MODEL then
            local rows, start = {}, GetGameTimer()
            while GetGameTimer() - start < 6000 do
                local clip = 'none'
                for _, c in ipairs({ 'center', 'left', 'right' }) do if IsEntityPlayingAnim(ped, 'jutan_n56@sit', c, 3) then clip = c end end
                local now = ('att=%s in=%s try=%s %s'):format(tostring(IsEntityAttachedToEntity(ped, veh)), tostring(GetVehiclePedIsIn(ped, false) == veh), tostring(GetVehiclePedIsTryingToEnter(ped) == veh), clip)
                if now ~= rows.last then rows[#rows + 1] = (GetGameTimer() - start) .. 'ms ' .. now rows.last = now end
                Wait(0)
            end
            for _, row in ipairs(rows) do send('enter', row) end
        end
        Wait(100)
    end
end)

CreateThread(function()
    while true do
        for veh in pairs(Cloths()) do
            if DoesEntityExist(veh) and not IsVehicleSeatFree(veh, 0) and IsVehicleSeatFree(veh, -1) then
                local v = GetEntityVelocity(veh)
                send('landing', 'height', f(GetEntityHeightAboveGround(veh)), 'vz', f(v.z), 'flat', f(#vector2(v.x, v.y)), 'control', tostring(NetworkHasControlOfEntity(veh)))
            end
        end
        Wait(700)
    end
end)
