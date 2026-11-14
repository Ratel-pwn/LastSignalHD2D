local D = Dora
local Rules = require("Script/Rules")
local phase, pending = "opening", false
local captured = {}
local steps = 0
local visualCheck, openingFrame = nil, 0
local waypoint, jumped = 1, false
local route = {
    {438, 35}, {438, Rules.relayZ[1], true},
    {492, Rules.relayZ[1]}, {492, 12}, {914, 12},
    {914, Rules.relayZ[2], true}, {914, 12}, {Rules.exit, 12},
    {Rules.exit, Rules.exitZ, true},
}

local function capture(name)
    pending = true
    local file = D.Path(D.Content.assetPath, "Preview", name .. ".png")
    assert(D.Director:captureGameAsync(file, function(success)
        assert(success, "capture failed: " .. name)
        captured[name] = true
        pending = false
    end))
end

local function input(state)
    if pending or phase == "opening" or phase == "done" or phase == "closing" then
        return 0,0,false,false,false,false
    end
    if phase == "retry" then
        phase = "win"
        jumped, waypoint = false, 1
        return 0,0,false,false,false,true
    end
    local jump = not jumped and state.x > Rules.barriers[1]-26
    if jump then jumped = true end
    if phase == "lose" then
        return state.x < 682 and 1 or 0,0,false,jump,false,false
    end
    local target = route[waypoint]
    if not target then return 0,0,false,false,false,false end
    local dx, dz = target[1]-state.x, target[2]-state.z
    local move = math.abs(dx) < 2.1 and 0 or (dx > 0 and 1 or -1)
    local depth = math.abs(dz) < 2.1 and 0 or (dz > 0 and 1 or -1)
    local arrived = move == 0 and depth == 0
    if arrived then waypoint = waypoint + 1 end
    local duck = state.x > 485 and state.x < 863
    return move,depth,duck,jump,arrived and target[3],false
end

local function afterFrame(state, view)
    steps = steps + 1
    assert(steps < 2400, "replay did not finish: "..phase.." x="..state.x.." z="..state.z)
    if pending then return end
    if phase == "opening" and steps >= 8 then
        openingFrame = openingFrame + 1
        local stats = view.stats
        assert(stats.triangles > 200 and stats.opaqueItems > 12, "native 3D renderer did not draw the stage")
        if openingFrame == 1 then
            capture("01-night-market")
        elseif openingFrame == 2 then
            visualCheck = "dim"
        elseif openingFrame == 3 then
            capture("06-lights-off")
        elseif openingFrame == 4 then
            visualCheck = "no-shadow"
        elseif openingFrame == 5 then
            capture("08-shadow-off")
        else
            visualCheck, phase = nil, "lose"
        end
    elseif phase == "lose" and state.status == "caught" then
        capture("04-detected")
        phase = "retry"
    elseif phase == "win" then
        assert(state.status ~= "caught", "winning replay entered the patrol beam while standing")
        if state.x > 817 and not captured["02-patrol-sweep"] then
            capture("02-patrol-sweep")
        elseif state.x > 1120 and not captured["03-south-quay"] then
            capture("03-south-quay")
        elseif state.status == "escaped" then
            assert(state.connected == 2)
            capture("05-escaped")
            phase = "done"
        end
    elseif phase == "done" then
        assert(captured["05-escaped"])
        assert(D.Content:save(D.Path(D.Content.writablePath,"replay-result.txt"),
            ("PASS | caught -> retry -> 2 relays -> escaped\n3D renderer: %d triangles, %d opaque items")
                :format(view.stats.triangles, view.stats.opaqueItems)))
        D.Director:endGameCapture()
        phase = "closing"
        D.thread(function()
            D.sleep(.15)
            D.App:shutdown()
        end)
    end
end

return {input=input, afterFrame=afterFrame,
    freeze=function() return pending or phase == "opening" end,
    mode=function() return visualCheck end}




