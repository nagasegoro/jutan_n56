-- 乗り物に重ねる、なびく布。どの画面でも自分の側だけに作る(ネットワークには載せない)
local MODEL, CLOTH, DICT = `jutan_n56`, `jutan_n56_cloth`, 'jutan_n56@cloth'
local DISTANCE = 220.0
local STEPS = {                                        -- 速さ(m/s)がこれを超えたら次の動きへ
    { clip = 'hover', up = 5.0, down = 0.0, rate = function(v) return 0.8 + v * 0.05 end },
    { clip = 'cruise', up = 20.0, down = 3.5, rate = function(v) return 0.7 + v * 0.025 end },
    { clip = 'fast', up = 1000.0, down = 17.0, rate = function(v) return math.min(1.5, 0.7 + v * 0.015) end },
}
local cloths = {}

function ClothOf(veh) return cloths[veh] end

function Cloths() return cloths end

local function remove(veh)
    if DoesEntityExist(cloths[veh].obj) then DeleteEntity(cloths[veh].obj) end
    cloths[veh] = nil
end

local function add(veh)
    local obj = CreateObjectNoOffset(CLOTH, GetEntityCoords(veh), false, false, false)
    if obj == 0 then return end
    SetEntityCollision(obj, false, false)
    AttachEntityToEntity(obj, veh, 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, false, false, false, false, 2, true)
    cloths[veh] = { obj = obj, step = 1 }
end

local function flutter(veh, cloth)
    local speed = GetEntitySpeed(veh)
    local step = cloth.step
    if speed > STEPS[step].up then step = step + 1 elseif speed < STEPS[step].down then step = step - 1 end
    local clip = STEPS[step].clip
    if step ~= cloth.step or not IsEntityPlayingAnim(cloth.obj, DICT, clip, 3) then
        PlayEntityAnim(cloth.obj, clip, DICT, cloth.playing and 2.0 or 1000.0, true, false, false, cloth.playing and 0.0 or math.random(), 0)
        cloth.step, cloth.playing = step, true
    end
    SetEntityAnimSpeed(cloth.obj, DICT, clip, STEPS[step].rate(speed))
end

local function ready()
    if HasModelLoaded(CLOTH) and HasAnimDictLoaded(DICT) then return true end
    RequestModel(CLOTH)
    RequestAnimDict(DICT)
    return false
end

CreateThread(function()
    while true do
        local me, seen = GetFinalRenderedCamCoord(), {}
        for _, veh in ipairs(GetGamePool('CVehicle')) do
            if GetEntityModel(veh) == MODEL and #(GetEntityCoords(veh) - me) < DISTANCE and ready() then
                seen[veh] = true
                if cloths[veh] and not DoesEntityExist(cloths[veh].obj) then cloths[veh] = nil end
                if not cloths[veh] then add(veh) end
                if cloths[veh] then flutter(veh, cloths[veh]) end
            end
        end
        for veh in pairs(cloths) do
            if not seen[veh] then remove(veh) end
        end
        Wait(next(cloths) and 100 or 300)
    end
end)

AddEventHandler('onResourceStop', function(name)
    if name ~= GetCurrentResourceName() then return end
    for veh in pairs(cloths) do remove(veh) end
end)
