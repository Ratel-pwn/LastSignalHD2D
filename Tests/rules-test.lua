local Rules = require("Script/Rules")
local step = 1 / 120
local function advance(state, seconds, input)
    for _ = 1, math.floor(seconds / step) do
        Rules.update(state, step, input or {})
    end
end

local state = Rules.new()
state.x = Rules.exit
state.z = Rules.exitZ
Rules.update(state, step, {use = true})
assert(state.status == "running", "exit must require two relays")

state = Rules.new()
advance(state, 4, {move = 1})
assert(state.x <= Rules.barriers[1] - Rules.radius
    and state.x > Rules.barriers[1] - Rules.radius - 2, "barrier must stop a grounded runner")
Rules.update(state, step, {move = 1, jump = true})
advance(state, .60, {move = 1})
assert(state.x > Rules.barriers[1] + 24, "jump must clear the barrier")

state = Rules.new()
advance(state, .75, {depth = -1})
assert(state.x == Rules.start and state.z == Rules.minZ, "depth movement must stay on the street")
advance(state, 3, {move = 1})
assert(state.x > Rules.barriers[1], "a barrier can be bypassed at another depth")

state = Rules.new()
state.x = Rules.beamX(0)
advance(state, 1, {duck = true})
assert(state.status == "running" and state.exposure == 0, "ducking must conceal the runner")
state = Rules.new()
state.x = Rules.beamX(0)
advance(state, 1)
assert(state.status == "caught", "staying exposed in a sweep must fail")
Rules.update(state, step, {retry = true})
assert(state.status == "running" and state.x == Rules.start and state.z == Rules.startZ,
    "retry must restore the starting position")

state.x = Rules.relays[1]
Rules.update(state, step, {use = true})
assert(state.connected == 0, "a relay must be used from its own depth")
for i, x in ipairs(Rules.relays) do
    state.x, state.z = x, Rules.relayZ[i]
    Rules.update(state, step, {use = true})
end
assert(state.connected == 2, "both relays should connect")
state.x, state.z = Rules.exit, Rules.exitZ
Rules.update(state, step, {use = true})
assert(state.status == "escaped", "powered ferry should end the mission")
return true
