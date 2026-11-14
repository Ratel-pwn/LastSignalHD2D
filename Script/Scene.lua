local D = Dora
local Rules = require("Script/Rules")
local HUD = require("Script/HUD")
local Atmosphere = require("Script/Atmosphere")
local Vec3, Color3 = D.Vec3, D.Color3
local U = 25

local Scene = {}

function Scene.create()
    local view = D.Director.entry
    local camera = D.Camera3D()
    D.Director:pushCamera(camera)
    D.View.fieldOfView = 37
    D.View.nearPlaneDistance = .12
    D.View.farPlaneDistance = 210
    view.shadowMapSize = 2048
    view:setEnvironmentMap("")
    view:setEnvironmentIntensity(.16, .28, .97)

    local function model(name, x, y, z)
        local node = assert(D.Model3D("Assets/World/" .. name .. ".glb"), "Missing mesh: " .. name)
        node.position = Vec3(x or 0, y or 0, z or 0)
        view:addChild(node)
        return node
    end
    model("sky")
    model("distance")
    model("distance",90,0,0)
    model("towers")
    model("towers",74,0,0)
    model("pixel-paving")
    model("pixel-frontages")
    local function card(name, x, z, width, height)
        local node = model("pixel-" .. name, x/U, .02, z/U)
        node.scale = Vec3(width, height, 1)
        return node
    end
    for i, x in ipairs(Rules.barriers) do
        card("barricade", x, Rules.barrierZ[i], 1.30, Rules.barrierHeight/U)
    end
    for _, cargo in ipairs(Rules.cargo) do
        card("cargo", cargo.x, cargo.z, cargo.width/U, 1.15)
    end
    local relays = {}
    for i, x in ipairs(Rules.relays) do
        local z = Rules.relayZ[i]
        relays[i] = {card("relay", x, z, .88, 1.28), card("relay-on", x, z, .88, 1.28)}
    end
    local hatch = card("hatch", Rules.exit, Rules.exitZ, 1.52, 2.08)
    local hatchOn = card("hatch-on", Rules.exit, Rules.exitZ, 1.52, 2.08)

    local moon = D.DirectionalLight3D()
    moon.color = Color3(0xb2d4ee)
    moon.angleX, moon.angleY = -53, -31
    moon.castShadow = true
    moon.shadowBias, moon.shadowNormalBias, moon.shadowSoftness = .0018, .016, 2.0
    view:addChild(moon)

    local points = {}
    local function point(x, y, z, rgb, strength, range)
        local light = D.PointLight3D()
        light.position = Vec3(x,y,z)
        light.color = Color3(rgb)
        light.intensity, light.range = strength, range
        view:addChild(light)
        points[#points+1] = {node = light, power = strength}
        return light
    end
    local fixtures = {
        {130, 2.15, -1.4, 0xff4288, 39, 6.7},
        {285, 2.27, -1.3, 0xffb35d, 53, 7.5},
        {445, 2.03, -1.2, 0x62f9fc, 52, 7.0},
        {600, 1.86, -.8, 0xe844a6, 36, 6.0},
        {765, 2.48, -1.9, 0x51c2ff, 62, 8.0},
        {915, 2.33, -.95, 0xffa363, 57, 7.5},
        {1066, 2.13, -.98, 0xf342a3, 45, 6.3},
        {1355, 2.07, -.58, 0x80fff5, 48, 7.4},
    }
    for _, p in ipairs(fixtures) do
        point(p[1]/U,p[2],p[3],p[4],p[5],p[6])
    end
    point(3.86,2.83,2.53,0xffbc88,24,5.1)
    point(10.24,3.47,-1.10,0xffc78d,27,5.7)
    point(31.80,3.75,.13,0x70e5f1,27,6.2)
    point(49.0,3.45,-1.25,0x92d9ea,24,8.5)
    for _, x in ipairs({298, 516, 855, 1146, 1463}) do
        card("lamp", x, 109, 1.06, 3.95)
        point(x/U-.22,3.30,4.32,0xffcf9b,31,7.5)
        local glow = model("glow",x/U-.22,3.40,4.38)
        glow.scale = Vec3(1.4,1.2,1)
    end

    local runner = model("runner")
    local runnerMaterial = assert(runner:getMaterial(0))
    local frames = {}
    for i=0,8 do frames[i] = assert(D.Texture2D("Assets/runner"..i..".png")) end
    local previousFrame = 0
    local drone = card("drone", 0, Rules.beamZ, 1.68, .60)
    local sweep = model("pixel-sweep")
    sweep.scale = Vec3(2*Rules.beamHalfWidth/U, 1, 2*Rules.beamHalfDepth/U)
    local lens = model("glow")
    local patrol = point(0,2.45,.68,0xffad73,61,5.9)
    local updateAtmosphere = Atmosphere.create(model)
    local updateHUD = HUD.create()
    local age, track, trackDepth = 0, Rules.start/U, Rules.startZ/U

    local function frame(state, dt, mode)
        age = age + dt
        local x, z = state.x/U, state.z/U
        track = track + (x-track)*math.min(1,dt*5.6)
        trackDepth = trackDepth + (z-trackDepth)*math.min(1,dt*3.6)
        -- Follow from a fixed, low angle on the front side of the scene.
        camera:lookAt(Vec3(track, 2.40, trackDepth + 7.25), Vec3(track, 1.12, trackDepth))

        local lightsOn = mode ~= "dim"
        local lightScale = lightsOn and 1 or 0
        moon.intensity = 1.05 * lightScale
        moon.castShadow = mode ~= "no-shadow"
        for i, p in ipairs(points) do
            p.node.intensity = p.power*lightScale*(.93+.068*math.sin(age*(1.2+i*.05)+i))
        end

        local index = state.duck and 8 or (state.y > 1 and state.vy ~= 0 and 7)
            or ((math.abs(state.vx) > 1 or math.abs(state.vz) > 1) and 1+math.floor(age*12)%6) or 0
        if index ~= previousFrame then
            runnerMaterial:setBaseColorTexture(frames[index])
            previousFrame = index
        end
        runner.position = Vec3(x,state.y/U+.024,z)
        runner.scaleX = state.facing
        for i, pair in ipairs(relays) do
            pair[1].visible, pair[2].visible = not state.linked[i], state.linked[i] == true
        end
        local powered = state.connected == #Rules.relays
        hatch.visible, hatchOn.visible = not powered, powered

        local bx, dy = Rules.beamX(state.t)/U, 4.05+math.sin(age*2.2)*.13
        local danger = state.exposure > 0
        local beamZ = Rules.beamZ/U
        drone.position = Vec3(bx,dy,beamZ)
        drone.angleZ = math.sin(state.t*.68+1.57)*6
        sweep.position = Vec3(bx,.020,beamZ)
        sweep.visible = lightsOn
        lens.position = Vec3(bx,dy+.075,beamZ+.13)
        lens.scale = Vec3(1.05,.90,1)
        lens.visible = lightsOn
        patrol.position = Vec3(bx,1.75,.68)
        patrol.color = Color3(danger and 0xff6254 or 0xffb383)
        patrol.intensity = (danger and 64 or 48) * lightScale
        updateAtmosphere(age,track,lightsOn)
        updateHUD(state)
    end

    return frame, view
end

return Scene

