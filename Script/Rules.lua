local Rules = {
    start = 102,
    startZ = 35,
    exit = 1362,
    exitZ = -32,
    relays = {438, 914},
    relayZ = {-38, 62},
    barriers = {342, 986},
    barrierZ = {35, 53},
    minZ = -54,
    maxZ = 94,
    cargo = {
        {x=252, z=-15, width=46, depth=33},
        {x=527, z=61, width=58, depth=36},
        {x=813, z=-21, width=48, depth=37},
        {x=1190, z=46, width=59, depth=43},
    },
    barrierHeight = 17,
    radius = 19,
    beamHalfWidth = 40,
    beamZ = 18,
    beamHalfDepth = 77,
    detectionTime = .43
}

function Rules.new()
    return {x = Rules.start, z = Rules.startZ, y = 0, vy = 0, vx = 0, vz = 0, facing = 1,
        t = 0, linked = {}, connected = 0, exposure = 0, status = "running"}
end

function Rules.beamX(t)
    return 683 + 128 * math.sin(t * .68)
end

local function clamp(value, low, high)
    return math.max(low, math.min(high, value))
end

local function contains(x, z, cx, cz, halfWidth, halfDepth)
    return math.abs(x - cx) < halfWidth and math.abs(z - cz) < halfDepth
end

local function barrierTop(x, z)
    for i, cx in ipairs(Rules.barriers) do
        if contains(x, z, cx, Rules.barrierZ[i], Rules.radius, 16) then
            return Rules.barrierHeight
        end
    end
    return 0
end

local function blocked(x, z, y)
    if y < barrierTop(x, z) then return true end
    for _, cargo in ipairs(Rules.cargo) do
        if contains(x, z, cargo.x, cargo.z, cargo.width/2 + 6, cargo.depth/2 + 6) then
            return true
        end
    end
    return false
end

function Rules.update(state, dt, input)
    if input.retry then
        for key, value in pairs(Rules.new()) do state[key] = value end
        state.duck, state.event, state.prompt = false, nil, nil
        return
    end
    state.event = nil
    if state.status ~= "running" then return end

    state.t = state.t + dt
    local move, depth = input.move or 0, input.depth or 0
    local length = math.max(1, math.sqrt(move*move + depth*depth))
    local ground = barrierTop(state.x, state.z)
    local grounded = state.y == ground and state.vy == 0
    state.duck = input.duck and grounded or false
    if move ~= 0 then state.facing = move > 0 and 1 or -1 end
    if input.jump and grounded and not state.duck then
        state.vy = 168
    end
    state.vy = state.vy - 470 * dt
    local speed = state.duck and 49 or 121
    local stride = speed * dt / length
    local nextX = clamp(state.x + move * stride, 33, 1439)
    if blocked(nextX, state.z, state.y) then nextX = state.x end
    local nextZ = clamp(state.z + depth * stride, Rules.minZ, Rules.maxZ)
    if blocked(nextX, nextZ, state.y) then nextZ = state.z end
    local nextGround = barrierTop(nextX, nextZ)
    state.vx = (nextX - state.x) / dt
    state.vz = (nextZ - state.z) / dt
    state.x, state.z = nextX, nextZ
    state.y = state.y + state.vy * dt
    if state.y <= nextGround then
        state.y, state.vy = nextGround, 0
    end

    local exposed = not state.duck and contains(state.x, state.z,
        Rules.beamX(state.t), Rules.beamZ, Rules.beamHalfWidth, Rules.beamHalfDepth)
    state.exposure = math.max(0, state.exposure + (exposed and dt or -2.4 * dt))
    if state.exposure >= Rules.detectionTime then
        state.status, state.event = "caught", "hit"
        return
    end

    state.prompt = nil
    for i, x in ipairs(Rules.relays) do
        if contains(state.x, state.z, x, Rules.relayZ[i], 29, 19)
            and state.y < 12 and not state.linked[i] then
            state.prompt = "E  接通中继"
            if input.use then
                state.linked[i] = true
                state.connected = state.connected + 1
                state.event = "connect"
            end
        end
    end
    if contains(state.x, state.z, Rules.exit, Rules.exitZ, 33, 22) and state.y < 12 then
        state.prompt = state.connected == #Rules.relays and "E  登船" or "需要接通两台中继"
        if input.use and state.connected == #Rules.relays then
            state.status, state.event = "escaped", "connect"
        end
    end
end

return Rules
