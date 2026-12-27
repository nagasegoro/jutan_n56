-- 何も操作していないときは、その場の高さで揺れずに止まる(左右キーだけは、その場で向きを変える)
local MODEL = `jutan_n56`
local ACCELERATE, BRAKE, STEER, PITCH = 71, 72, 59, 60
local SLOW, STOPPED = 3.0, 0.5                         -- m/s
local TURN = 75.0                                      -- 度/秒
local held, turning = nil, 0.0

local function release()
    if held and DoesEntityExist(held) then
        FreezeEntityPosition(held, false)
        ActivatePhysics(held)
    end
    held, turning = nil, 0.0
end

local function flying(ped, veh)
    return veh ~= 0 and GetEntityModel(veh) == MODEL and GetPedInVehicleSeat(veh, -1) == ped and NetworkHasControlOfEntity(veh)
        and GetIsVehicleEngineRunning(veh) and not IsEntityDead(veh) and not IsEntityDead(ped) and not IsEntityInWater(veh)
        and not GetIsTaskActive(ped, 2)
end

local function moving()
    return GetControlNormal(0, ACCELERATE) > 0.1 or GetControlNormal(0, BRAKE) > 0.1 or math.abs(GetControlNormal(0, PITCH)) > 0.1
end

local function settle(veh, dt)
    local v = GetEntityVelocity(veh)
    local speed = #v
    if speed < STOPPED then
        held = veh
        FreezeEntityPosition(veh, true)
        return
    end
    local flat, keep = speed < SLOW and math.exp(-4.0 * dt) or 1.0, math.exp(-5.0 * dt)
    SetEntityVelocity(veh, v.x * flat, v.y * flat, v.z * keep)
end

local function hold(veh, dt)
    turning = turning + (GetControlNormal(0, STEER) * TURN - turning) * math.min(1.0, dt * 6.0)
    local r, keep = GetEntityRotation(veh, 2), math.exp(-4.0 * dt)
    if math.abs(turning) < 0.5 and math.abs(r.x) < 0.05 and math.abs(r.y) < 0.05 then return end
    SetEntityRotation(veh, r.x * keep, r.y * keep, r.z - turning * dt, 2, true)
end

CreateThread(function()
    while true do
        local ped = PlayerPedId()
        local veh = GetVehiclePedIsIn(ped, false)
        if flying(ped, veh) then
            if held and held ~= veh then release() end
            if moving() then
                release()
            elseif held then
                hold(veh, GetFrameTime())
            else
                settle(veh, GetFrameTime())
            end
            Wait(0)
        else
            release()
            Wait(veh ~= 0 and GetEntityModel(veh) == MODEL and 0 or 250)
        end
    end
end)

AddEventHandler('onResourceStop', function(name)
    if name == GetCurrentResourceName() then release() end
end)
