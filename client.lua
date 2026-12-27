-- 名前の鍵は 11 文字まで
AddTextEntry('JUTANN56', 'Jutan N56')
AddTextEntry('JUTANMAKE', 'N.GORO')

local MODEL = `jutan_n56`
local DICT = 'jutan_n56@sit'
local CLIPS = { 'center', 'left', 'right' }
local EXIT_TASK = 2
local ANIM_FLAG, NO_LIMB_IK = 33, 3

local shown = {}

local function boarding(veh)
    for _, player in ipairs(GetActivePlayers()) do
        local ped = GetPlayerPed(player)
        if GetVehiclePedIsTryingToEnter(ped) == veh and GetSeatPedIsTryingToEnter(ped) == 0 then return true end
    end
    return false
end

local function clipFor(veh, seat)
    if seat == 0 then return 'right' end
    return (not IsVehicleSeatFree(veh, 0) or boarding(veh)) and 'left' or 'center'
end

local function stand(ped)
    for _, clip in ipairs(CLIPS) do
        if IsEntityPlayingAnim(ped, DICT, clip, 3) then StopAnimTask(ped, DICT, clip, 4.0) end
    end
    shown[ped] = nil
end

local function sit(ped, clip, blend)
    if IsEntityPlayingAnim(ped, DICT, clip, 3) then return end
    local slide = shown[ped] and shown[ped] ~= clip
    TaskPlayAnim(ped, DICT, clip, slide and 3.0 or blend, slide and -3.0 or -0.5, -1, ANIM_FLAG, 0.0, false, NO_LIMB_IK, false)
    if not slide and blend > 100.0 then ForcePedAiAndAnimationUpdate(ped, false, false) end
    shown[ped] = clip
end

local function update(veh)
    for seat = -1, 0 do
        local ped = GetPedInVehicleSeat(veh, seat)
        if ped ~= 0 and NetworkHasControlOfEntity(ped) and not IsPedDeadOrDying(ped, true) then
            if GetIsTaskActive(ped, EXIT_TASK) then stand(ped) else sit(ped, clipFor(veh, seat), 1000.0) end
        end
    end
end

-- 乗り込みの途中(体が絨毯に付いた時)から座る形に変え、バイクにまたがる動きを見せない
local function entering(ped)
    local veh = GetVehiclePedIsTryingToEnter(ped)
    if veh == 0 or GetEntityModel(veh) ~= MODEL then return false end
    if IsEntityAttachedToEntity(ped, veh) and not GetIsTaskActive(ped, EXIT_TASK) then
        sit(ped, clipFor(veh, GetSeatPedIsTryingToEnter(ped)), 6.0)
    end
    return true
end

CreateThread(function()
    RequestAnimDict(DICT)
    while not HasAnimDictLoaded(DICT) do Wait(50) end
    while true do
        local ped = PlayerPedId()
        local veh = GetVehiclePedIsIn(ped, false)
        if veh ~= 0 and GetEntityModel(veh) == MODEL then
            update(veh)
            Wait(0)
        elseif entering(ped) then
            Wait(0)
        else
            if next(shown) then
                stand(ped)
                shown = {}
            end
            Wait(100)
        end
    end
end)
