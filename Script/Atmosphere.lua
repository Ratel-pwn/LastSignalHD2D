local D = Dora
local Vec3 = D.Vec3

local Atmosphere = {}

function Atmosphere.create(model)
    local banks = {}
    local blooms = {}
    local reflections = {}

    local function placed(name,x,y,z,width,height,depth)
        local node = model(name,x,y,z)
        node.scale = Vec3(width,height,depth or 1)
        return node
    end

    local function bank(name,x,y,z,w,h,drift)
        banks[#banks+1] = {node=placed(name,x,y,z,w,h),x=x,y=y,drift=drift}
    end

    bank("haze",9,2.0,-12.0,36,6.4,1.20)
    bank("haze",31,2.9,-11.7,37,8.8,1.90)
    bank("haze",54,3.2,-16.6,45,9.0,2.50)
    bank("haze",6,.19,2.0,16,1.48,.74)
    bank("steam",10.5,.62,-1.50,5.1,2.15,.55)
    bank("steam",27.9,.69,-1.12,7.8,2.60,1.04)
    bank("steam",34.9,2.05,-1.55,8.6,4.1,.89)
    bank("harbor-fog",46,.54,-2.48,21,3.1,1.35)
    bank("harbor-fog",57,1.3,-7.0,29,4.9,1.70)
    bank("harbor-fog",61,.41,2.25,29,1.6,2.05)

    local lights = {
        {"rose",4.08,4.12,-2.30,3.65,4.3},
        {"rose",5.72,2.30,-2.49,4.0,1.9},
        {"sodium",11.36,2.59,-1.62,5.2,2.60},
        {"cyan",17.66,2.01,-2.81,4.52,2.30},
        {"cyan",30.8,3.8,-.86,7.1,2.4},
        {"sodium",36.55,2.26,-2.02,4.10,2.38},
        {"rose",42.92,2.41,-2.26,4.8,2.8},
        {"cyan",54.5,2.52,-1.61,6.9,4.15},
        {"sodium",2.63,3.73,6.09,2.85,1.45}
    }
    for _, light in ipairs(lights) do
        local tint,x,y,z,w,h = table.unpack(light)
        blooms[#blooms+1] = {node=placed(tint.."-bloom",x,y,z,w,h),w=w,h=h}
    end

    for _, light in ipairs(lights) do
        local tint,x = light[1],light[2]
        if x > 3 then
            reflections[#reflections+1] = placed(tint.."-reflection",x,.015,.68,2.55,1,5.7)
        end
    end

    local marketShaft = placed("sodium-shaft",10.21,3.68,-1.28,3.15,3.65)
    marketShaft.angleZ = 19
    local dockShaft = placed("cyan-shaft",52.45,4.41,-3.90,5.15,4.65)
    dockShaft.angleZ = -17

    local rainA, rainB = model("rain"), model("rain")
    rainB.z = -1.4
    local nearA, nearB = model("near-rain"), model("near-rain")
    nearB.z = -.44

    return function(age,track,lightsOn)
        marketShaft.visible, dockShaft.visible = lightsOn, lightsOn
        for i, bank in ipairs(banks) do
            bank.node.x = bank.x + math.sin(age*(.26+i*.012)+i)*bank.drift
            bank.node.y = bank.y + math.sin(age*.32+i*.83)*.11
        end
        for i, bloom in ipairs(blooms) do
            local drift = 1 + math.sin(age*(2.2+i*.15)+i)*.045
            bloom.node.scale = Vec3(bloom.w*drift,bloom.h*drift,1)
            bloom.node.visible = lightsOn
        end
        for _, reflection in ipairs(reflections) do reflection.visible = lightsOn end
        rainA.x, rainB.x = track,track
        local fall = (age*8.8)%10
        rainA.y, rainB.y = 5-fall,15-fall
        nearA.x,nearB.x = track,track
        local nearFall = (age*13.4)%8
        nearA.y,nearB.y = 3.4-nearFall,11.4-nearFall
    end
end

return Atmosphere
