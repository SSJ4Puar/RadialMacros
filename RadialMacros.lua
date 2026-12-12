-- setup stuff for the addon and load the nui dll
-- nui dll compiled from https://github.com/jintawk/nui
local ws = windower.get_windower_settings()
package.cpath = windower.addon_path:gsub('\\', '/') .. 'libs/?.dll;' .. package.cpath
local radial = require('_RadialMacros')

local state = { active = 0, lb_held = false, rb_held }    
-- load in any unique settings the user has from the config.json
-- currently only supports
--   invert_ry true|false  - This is because I use inverted Y axis with 3rd person view games
local config = {}
local f = io.open(windower.addon_path .. 'config.json', 'r')
if f then
    local data = f:read('*a')
    f:close()
    -- Minimal JSON parse for a single boolean key
    if data:find('"invert_ry"%s*:%s*true') then
        config.invert_ry = true
    end
end

-- grab the screen res for later rendering
radial.screen(ws.x_res or ws.ui_x_res, ws.y_res or ws.ui_y_res)
local ok, msg, retry_ms = radial.start()

-- initialize the controller stuff
radial.pad_start()

if not ok then
    if retry_ms then return end
    error(msg)
end

-- setup the radial layout
local cx, cy, radius = 640, 360, 120
-- scales the Icons
-- active_size is the when your selecting an option for a zoom to let you know which icon
local base_size, active_size = 32, 48  

-- load a specific radial wheel setting
local wheel_stack = {}
local function load_wheel(path)
    local p = windower.addon_path .. path
    local slots = dofile(p)
    for _, s in ipairs(slots) do
        if s.img then
            local handle = radial.tex_load(windower.addon_path .. s.img, 64, 64)
            s.tex = handle
            s.tex_w = s.tex_w or 64  -- you can override per-slot if needed
            s.tex_h = s.tex_h or 64
        end
    end
    return { slots = slots, n = #slots, path = path }
end

-- tries to figure out what to change the top wheel to
-- should the player change jobs. Priorities for naming
-- are as follows:
-- 1. CharacterName_JOB_slots.lua
-- 2. JOB_slots.lua
-- 3. JOB.lua
-- 4. slots.lua
local function load_top_wheel()
    local player = windower.ffxi.get_player()
    if not player or not player.name then
        return load_wheel('slots.lua')
    end
    local name = player.name
    local job = player.main_job  -- e.g. "BLM", "WHM", "SMN"

    local candidates = {
        name .. '_' .. job .. '_slots.lua',
        job .. '_slots.lua',
        job .. '.lua',
        'slots.lua',
    }

    for _, candidate in ipairs(candidates) do
        local f = io.open(windower.addon_path .. candidate, 'r')
        if f then
            f:close()
            print('loaded: ' .. candidate)
            return load_wheel(candidate)
        end
    end

    error('No slots file found. Tried: ' .. table.concat(candidates, ', '))
end

-- initialize the base wheel
local wheel_stack = {}
table.insert(wheel_stack, load_top_wheel())

windower.register_event('job change', function()
    -- Give the game a beat to update player data
    coroutine.sleep(0.5)
    wheel_stack = { load_top_wheel() }
    state.active = 0
    radial.layer(1)
end)   
local function current() return wheel_stack[#wheel_stack] end

local deadzone = 0.3

-- draws the wheel
local function draw(active)
    local lines = {}
    local cur = current()
    for i = 1, cur.n do
        local angle = (i - 1) / cur.n * 2 * math.pi - math.pi / 2
        local size = (i == active) and active_size or base_size
        local x = math.floor(cx + radius * math.cos(angle) - size / 2)
        local y = math.floor(cy + radius * math.sin(angle) - size / 2)

        if cur.slots[i].item then
            table.insert(lines, string.format('I\t%d\t%d\t%d\t%d\tFFFFFFFF',
                x, y, size, cur.slots[i].item))
        elseif cur.slots[i].tex then
            local dx0, dy0 = x, y
            local dx1, dy1 = x + size, y + size
            local s = cur.slots[i]
            table.insert(lines, string.format('Q\t%d\t%d\t%d\t%d\t%d\t0\t0\t%d\t%d\tFFFFFFFF\t1',
                s.tex, dx0, dy0, dx1, dy1, s.tex_w, s.tex_h))
        elseif cur.slots[i].text then
            local color = (i == active) and 'FFFF00FF' or 'FFFFFFFF'
            local push = (i == active) and 8 or 0
            local px = math.floor(cx + (radius + push) * math.cos(angle) - size / 2)
            local py = math.floor(cy + (radius + push) * math.sin(angle) - size / 2)
            table.insert(lines, string.format('T\t%d\t%d\t%s\t%s',
                px, py, color, cur.slots[i].text))
        end
    end
    if #lines > 0 then
        radial.layer(1, 0, table.concat(lines, '\n'))
    else
        radial.layer(1)
    end
end   

local function draw_cursor(dx, dy)
    local mag = math.sqrt(dx * dx + dy * dy)
    if mag < 0.1 then
        radial.layer(2)  -- hide cursor when stick is centered
        return
    end
    local angle = math.atan2(dy, dx)
    local dot_r = 5  -- half-size of the square
    local px = math.floor(cx + radius * math.cos(angle))
    local py = math.floor(cy + radius * math.sin(angle))
    radial.layer(2, 1, string.format('R\t%d\t%d\t%d\t%d\tFF00FFFF',
        px - dot_r, py - dot_r, px + dot_r, py + dot_r))
end   

-- loop for handling everything
while true do
    -- get controller inputs
    local seq, buttons, lt, rt, lx, ly, rx, ry, index, holding = radial.pad()

    -- initialize some button inputs 
    -- note that buttons is a 4 or 5 byte unsigned int (i cant remember which)
    -- the are using various bitwise math stuff to track the button positions
    -- so we gotta get kinda fancy when decoding it with some annoying logic
    local is_rb = (index >= 0 and math.floor(buttons / 512) % 2 == 1)
    local is_lb = (index >= 0 and math.floor(buttons / 256) % 2 == 1)

    -- if either button is pushed 
    if is_lb or is_rb then
        --gather the pad state
        radial.pad_capture(true)
        if is_lb then
            if not state.lb_held then
                state.lb_held = true
                draw(0)
            end
        end
        -- get ready for some basic trig to figure out where the analog stick
        -- is pointing
        local dx, dy = rx / 32767, ry / 32767
        -- invert the y axis if that config option is enabled
        if config.invert_ry then dy = -dy end

        draw_cursor(dx, dy)
        -- so some math about arc lenghts apparently that is beyond me
        local mag = math.sqrt(dx * dx + dy * dy)
        -- if we are past the deadzone value
        if mag > deadzone then
            -- figure out where we are pointing
            local angle = math.atan2(dy, dx) + math.pi / 2
            if angle < 0 then angle = angle + 2 * math.pi end
            -- local new_active = math.floor(angle / (2 * math.pi) * current().n) + 1   
            local n = current().n
            local new_active = math.floor((angle + math.pi / n) / (2 * math.pi) * n) % n + 1
            -- set our active sector to be where we are pointing to
            if new_active ~= state.active then
                state.active = new_active
                -- pass the new active sector to the draw function
                draw(state.active)
            end
        end
    else
        if state.lb_held then
            state.lb_held = false
            radial.pad_capture(false)
            -- if we arent pressing down left or right bumper
            -- any sector is selected (the active sector is not 0)
            if state.active ~= 0 then
                -- load that slots data
                local slot = current().slots[state.active]
                -- if that slots data is a sub slot then load our new wheel
                if slot.sub then
                    table.insert(wheel_stack, load_wheel(slot.sub))
                elseif slot.wcmd then
                    windower.send_command(slot.wcmd)
                else
                  -- if its not a sub slot then execute the command
                  -- make the radial menu disappear
                  -- also set the selected sector back to 0
                  windower.send_command('input ' .. slot.cmd)
                end
            end
            state.active = 0
            radial.layer(1)
            radial.layer(2)
        end
    end

    if is_rb and not state.rb_held then
        state.rb_held = true
        if #wheel_stack > 1 then
            table.remove(wheel_stack)
            state.active = 0
            radial.layer(1)
        end
    end

    -- Reset rb_held when released (so you can tap again)
    if not is_rb then
        state.rb_held = false
    end
    coroutine.sleep(0.016)
end   
