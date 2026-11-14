local D = Dora
local Content, App, Keyboard = D.Content, D.App, D.Keyboard
local standalone = Content.appPath:match("DoraH2D[/\\]?$")
    and Content:exist(D.Path(Content.assetPath, "Play.cmd"))
if standalone then
    Content.writablePath = D.Path(Content.assetPath, ".runtime")
end

local Rules = require("Script/Rules")
local Scene = require("Script/Scene")
local replayFile = D.Path(Content.writablePath, "replay.flag")
local replay = standalone and Content:exist(replayFile) and require("Script/Replay") or nil
local state = Rules.new()

if standalone then App.winSize = D.Size(1440, 810) end
D.Director.clearColor = D.Color(0xff080d19)
if replay then assert(D.Director:beginGameCapture()) end
local frame, view = Scene.create()
if not replay then D.Audio:play("Assets/rain.wav", true) end
local function down(key)
    return Keyboard:isKeyPressed(key)
end

local accumulator, jump, use, retry = 0, false, false, false
local step = 1/120
D.threadLoop(function()
    local dt = math.min(D.App.deltaTime, .05)
    local move, depth, duck
    if replay then
        move, depth, duck, jump, use, retry = replay.input(state)
        dt = replay.freeze() and 0 or 4*step
    else
        if standalone and Keyboard:isKeyDown("Escape") then
            D.Audio:stopAll()
            D.thread(function()
                D.sleep(.15)
                App:shutdown()
            end)
            return true
        end
        local right, left = down("D") or down("Right"), down("A") or down("Left")
        local near, far = down("S") or down("Down"), down("W") or down("Up")
        move = (right and 1 or 0) - (left and 1 or 0)
        depth = (near and 1 or 0) - (far and 1 or 0)
        duck = down("LShift") or down("RShift")
        jump = jump or Keyboard:isKeyDown("Space")
        use = use or Keyboard:isKeyDown("E")
        retry = retry or Keyboard:isKeyDown("R")
    end
    accumulator = accumulator + dt
    while accumulator >= step do
        Rules.update(state, step, {move=move, depth=depth, duck=duck, jump=jump, use=use, retry=retry})
        if state.event and not replay then D.Audio:play("Assets/"..state.event..".wav") end
        jump, use, retry = false, false, false
        accumulator = accumulator-step
    end
    if replay then
        frame(state, replay.freeze() and 0 or dt, replay.mode())
        replay.afterFrame(state, view)
    else
        frame(state, dt)
    end
    return false
end)




