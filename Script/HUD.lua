local D = Dora
local Rules = require("Script/Rules")
local HUD = {}
local W,H = 480,270
local font = "Assets/sarasa-mono-sc-regular.ttf"
local mint, text, muted = 0x92ded6, 0xf5e6df, 0x9caabb

function HUD.create()
    local root, screen = D.Node(), D.Node()
    D.Director.ui:addChild(root)
    screen.x, screen.y = -W/2,H/2
    root:addChild(screen)
    local draw = D.DrawNode()
    screen:addChild(draw)

    local function box(x,y,w,h,rgb,alpha)
        local V = D.Vec2
        draw:drawPolygon({V(x,-y),V(x,-y-h),V(x+w,-y-h),V(x+w,-y)},
            D.Color(alpha*0x1000000+rgb))
    end
    local function label(size,value,x,y,color,anchor)
        local node = assert(D.Label(font,size*2))
        node.scaleX, node.scaleY = .5,.5
        node.anchor = D.Vec2(anchor or 0,.5)
        node.x, node.y = x,-y
        node.text, node.color3 = value,D.Color3(color)
        screen:addChild(node)
        return node
    end
    label(10,"末 班 信 号",15,12,text)
    label(7,"/  LAST SIGNAL",77,12,muted)
    label(8,"WASD / 方向键 移动   SPACE 跳跃   SHIFT 蹲行   E 交互   R 重试",15,257,muted)
    local objective = label(8,"",465,12,mint,1)
    local area = label(8,"",465,257,muted,1)
    local prompt = label(10,"",240,229,text,.5)
    local title = label(20,"",240,119,text,.5)
    local hint = label(9,"",240,145,mint,.5)

    return function(state)
        local size = D.View.size
        local scale = math.min(size.width/W,size.height/H)
        root.scaleX,root.scaleY = scale,scale
        local xPad = math.max(0,(size.width/scale-W)/2)
        local yPad = math.max(0,(size.height/scale-H)/2)
        draw:clear()
        box(-xPad,-yPad,W+2*xPad,23+yPad,0x090e19,242)
        box(-xPad,23,W+2*xPad,1,0x66748b,116)
        box(-xPad,246,W+2*xPad,24+yPad,0x090e19,242)
        box(-xPad,246,W+2*xPad,1,0x66748b,116)
        box(7,8,2,8,mint,255)
        objective.text = "中继  "..state.connected.."/2   ·   04 号码头"
        area.text = state.x < 510 and "01 / 夜市" or (state.x < 1000 and "02 / 巡检区" or "03 / 渡口")
        local running = state.status == "running"
        title.visible, hint.visible = not running, not running
        if running then
            local message = state.prompt
            if not message and state.x < 152 then message = "前往 04 号码头 · 沿途接通两台中继" end
            if not message and state.x > 270 and state.x < 327 then message = "SPACE 越过路障 · 也可绕行" end
            if not message and state.x > 380 and state.x < 473 and not state.linked[1] then
                message = "W / ↑ 到店面接通一号中继"
            end
            if not message and state.x > 478 and state.x < 566 then message = "按住 SHIFT 蹲行穿过巡逻灯" end
            if not message and state.x > 866 and state.x < 970 and not state.linked[2] then
                message = "S / ↓ 到维修区接通二号中继"
            end
            if not message and state.x > 1280 and state.connected == #Rules.relays then
                message = "W / ↑ 靠近登船口"
            end
            prompt.visible = message ~= nil
            if message then
                prompt.text = message
                local width = math.max(78,utf8.len(message)*9)
                box(240-width/2,219,width,20,0x0b1322,225)
            end
            if state.exposure > 0 then
                box(182,34,116,4,0x331d2a,255)
                box(182,34,116*state.exposure/Rules.detectionTime,4,0xf36d71,255)
            end
        else
            prompt.visible = false
            box(-xPad,24,W+xPad*2,222,0x090d18,184)
            box(217,95,46,1,mint,200)
            title.text = state.status == "escaped" and "已登上末班船" or "巡逻锁定"
            hint.text = state.status == "escaped" and "信号已送达     R  再走一程" or "按 R 重试   ·   蹲行可以躲过巡逻灯"
        end
    end
end

return HUD
