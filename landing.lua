-- 飛んでいる間に運転手がいなくなったら、残った乗客を乗せたまま、ゆっくり地面に降りる
local MODEL = `jutan_n56`
local LANDED = 0.5                                     -- m
local FASTEST, SLOWEST = 8.0, 0.8                      -- 降りる速さ(m/s)。地面に近いほど遅くなる
local EXIT_TASK = 2

local function abandoned(veh)
    if GetEntityModel(veh) ~= MODEL or IsVehicleSeatFree(veh, 0) or IsEntityDead(veh) or IsEntityInWater(veh) then return false end
    local driver = GetPedInVehicleSeat(veh, -1)
    return driver == 0 or IsPedDeadOrDying(driver, true) or GetIsTaskActive(driver, EXIT_TASK)
end

local function descend(veh, dt)
    local height = GetEntityHeightAboveGround(veh)
    if height <= LANDED then return false end
    local v, r = GetEntityVelocity(veh), GetEntityRotation(veh, 2)
    local flat, level = math.exp(-0.8 * dt), math.exp(-3.0 * dt)
    local goal = -math.max(SLOWEST, math.min(FASTEST, height * 0.3))
    SetEntityRotation(veh, r.x * level, r.y * level, r.z, 2, true)
    SetEntityVelocity(veh, v.x * flat, v.y * flat, v.z + (goal - v.z) * math.min(1.0, dt * 3.0))
    return true
end

CreateThread(function()
    while true do
        local busy = false
        for veh in pairs(Cloths()) do
            if DoesEntityExist(veh) and NetworkHasControlOfEntity(veh) and abandoned(veh) and descend(veh, GetFrameTime()) then busy = true end
        end
        Wait(busy and 0 or 50)
    end
end)
