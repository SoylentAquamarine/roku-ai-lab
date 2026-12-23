' Puzzle games, farmyard style: 2048 Eggs, Skunk Patrol (mines), Bedtime in the Barn (lights
' out), Horse Power (boxes), Barn Pairs and Wise Owl Words. See GameHost.brs for how a game is built.

' ==================== 2048 ====================
function t48New() as Object
    return { title: "2048 Eggs", start: t48Start, key: t48Key, tick: t48Tick, paint: t48Paint, addTile: t48Add, canMove: t48CanMove }
end function

sub t48Start()
    m.g = gFill(16, 0)
    m.points = 0 : m.won = false
    m.cells = [] : m.labels = []
    sz = 196 : gap = 14
    x0 = 540 : y0 = 126
    gTile(m.canvas, x0 - gap, y0 - gap, 4 * (sz + gap) + gap, 4 * (sz + gap) + gap, "0x7A5433FF")
    for i = 0 to 15
        x = x0 + (i mod 4) * (sz + gap) : y = y0 + (i \ 4) * (sz + gap)
        gRect(m.canvas, x, y, sz, sz, "0x4A3524FF")
        m.cells.Push(gPic(m.canvas, x + 3, y + 3, sz - 6, sz - 6, "egg", "0x3A2A1CFF"))
        m.labels.Push(gText(m.canvas, x, y + 8, sz, sz, "", 58, "0x2A1A10FF"))
    end for
    m.addTile() : m.addTile()
    m.paint()
end sub

sub t48Tick()
end sub

sub t48Add()
    free = []
    for i = 0 to 15
        if m.g[i] = 0 then free.Push(i)
    end for
    if free.Count() = 0 then return
    v = 2
    if Rnd(10) = 1 then v = 4
    m.g[free[Rnd(free.Count()) - 1]] = v
end sub

sub t48Paint()
    cols = { "0": "0x3A2A1CFF", "2": "0xFFF6E0FF", "4": "0xF3DDB3FF", "8": "0xE08A3CFF", "16": "0xE8743BFF", "32": "0xEB5E45FF", "64": "0xE5402FFF", "128": "0xE0B93CFF", "256": "0xE3BE2EFF", "512": "0xD9A514FF", "1024": "0x46B36BFF", "2048": "0x23A55AFF" }
    for i = 0 to 15
        v = m.g[i]
        c = cols[v.ToStr()]
        if c = invalid then c = "0x9B59E0FF"
        m.cells[i].blendColor = c
        t = ""
        if v > 0 then t = v.ToStr()
        m.labels[i].text = t
    end for
    m.scoreText = "Score " + m.points.ToStr()
end sub

sub t48Key(k as String)
    if k = "left" then
        first = 0 : inLine = 1 : between = 4
    else if k = "right" then
        first = 3 : inLine = -1 : between = 4
    else if k = "up" then
        first = 0 : inLine = 4 : between = 1
    else if k = "down" then
        first = 12 : inLine = -4 : between = 1
    else
        return
    end if
    moved = false : merged = false
    for ln = 0 to 3
        vals = []
        for j = 0 to 3
            v = m.g[first + ln * between + j * inLine]
            if v > 0 then vals.Push(v)
        end for
        out = []
        j = 0
        while j < vals.Count()
            if j + 1 < vals.Count() and vals[j] = vals[j + 1] then
                out.Push(vals[j] * 2)
                m.points = m.points + vals[j] * 2
                merged = true
                if vals[j] * 2 = 2048 then m.won = true
                j = j + 2
            else
                out.Push(vals[j])
                j = j + 1
            end if
        end while
        for j = 0 to 3
            v = 0
            if j < out.Count() then v = out[j]
            at = first + ln * between + j * inLine
            if m.g[at] <> v then moved = true
            m.g[at] = v
        end for
    end for
    if not moved then return
    if merged then m.noise.Push("merge") else m.noise.Push("push")
    m.addTile()
    m.paint()
    if m.won then m.scoreText = m.scoreText + "   ·   2048!"
    if not m.canMove() then
        m.over = true
        m.overText = "No moves left  ·  " + m.points.ToStr() + " points"
    end if
end sub

function t48CanMove() as Boolean
    for i = 0 to 15
        if m.g[i] = 0 then return true
        if (i mod 4) < 3 and m.g[i] = m.g[i + 1] then return true
        if i < 12 and m.g[i] = m.g[i + 4] then return true
    end for
    return false
end function

' ==================== Mines ====================
function mnNew() as Object
    return { title: "Skunk Patrol", start: mnStart, key: mnKey, tick: t48Tick, near: mnNear, lay: mnLay, dig: mnDig, show: mnShow, place: mnPlace, around: mnAround, lost: mnLost, check: mnCheck }
end function

sub mnStart()
    m.w = 16 : m.h = 10 : m.count = 24
    m.mine = gFill(160, false) : m.open = gFill(160, false) : m.flag = gFill(160, false)
    m.laid = false : m.left = 160 - m.count : m.flags = 0
    m.sz = 80 : m.x0 = 320 : m.y0 = 136
    m.cells = [] : m.labels = [] : m.pics = gFill(160, invalid)
    for i = 0 to 159
        x = m.x0 + (i mod m.w) * m.sz : y = m.y0 + (i \ m.w) * m.sz
        m.cells.Push(gRect(m.canvas, x, y, m.sz - 4, m.sz - 4, "0x4C8A3FFF"))
        m.labels.Push(gText(m.canvas, x, y, m.sz - 4, m.sz - 4, "", 42, "0xFFFFFFFF"))
    end for
    m.frame = gFrame(m.canvas, m.sz + 4, m.sz + 4, 6, "0xF2C94CFF")
    m.cx = 8 : m.cy = 5
    m.place()
end sub

sub mnPlace()
    m.frame.translation = [m.x0 + m.cx * m.sz - 4, m.y0 + m.cy * m.sz - 4]
    m.scoreText = "Skunks left " + (m.count - m.flags).ToStr()
end sub

function mnNear(i as Integer) as Object
    out = []
    x = i mod m.w : y = i \ m.w
    for dy = -1 to 1
        for dx = -1 to 1
            nx = x + dx : ny = y + dy
            if (dx <> 0 or dy <> 0) and nx >= 0 and nx < m.w and ny >= 0 and ny < m.h then out.Push(ny * m.w + nx)
        end for
    end for
    return out
end function

' The mines are laid after the first dig, so the first dig is always safe
sub mnLay(safe as Integer)
    keep = {}
    keep[safe.ToStr()] = true
    for each n in m.near(safe)
        keep[n.ToStr()] = true
    end for
    todo = m.count
    while todo > 0
        i = Rnd(160) - 1
        if not m.mine[i] and not keep.DoesExist(i.ToStr()) then
            m.mine[i] = true
            todo = todo - 1
        end if
    end while
    m.laid = true
end sub

sub mnDig(at as Integer)
    nums = ["", "0x7CC0FFFF", "0x5FD07AFF", "0xFF8A80FF", "0xC9A0FFFF", "0xFFB066FF", "0x5FE0D5FF", "0xFFFFFFFF", "0xBBBBBBFF"]
    todo = [at]
    while todo.Count() > 0
        i = todo.Pop()
        if not m.open[i] and not m.flag[i] then
            m.open[i] = true
            m.left = m.left - 1
            m.cells[i].color = "0x33261AFF"
            ns = m.near(i)
            c = 0
            for each n in ns
                if m.mine[n] then c = c + 1
            end for
            if c > 0 then
                m.labels[i].text = c.ToStr()
                m.labels[i].color = nums[c]
            else
                for each n in ns
                    if not m.open[n] then todo.Push(n)
                end for
            end if
        end if
    end while
end sub

sub mnShow()
    for i = 0 to 159
        if m.mine[i] then
            m.cells[i].color = "0x33261AFF"
            gPic(m.canvas, m.x0 + (i mod m.w) * m.sz + 8, m.y0 + (i \ m.w) * m.sz + 8, 60, 60, "skunk", "0xFFFFFFFF")
        end if
    end for
end sub

sub mnLost()
    m.show()
    m.over = true
    m.overText = "Phew! You woke a skunk"
    m.noise.Push("spray")
end sub

sub mnCheck()
    if m.left = 0 then
        m.over = true
        m.won = true
        m.overText = "All clear! Every skunk is still asleep"
    end if
end sub

' OK on an open number that already has that many flags around it: dig all the other squares around it.
' A flag in the wrong place wakes a skunk, as it should.
sub mnAround(i as Integer)
    ns = m.near(i)
    mines = 0 : flags = 0
    for each n in ns
        if m.mine[n] then mines = mines + 1
        if m.flag[n] then flags = flags + 1
    end for
    if mines = 0 or flags <> mines then return
    for each n in ns
        if not m.flag[n] and not m.open[n] and m.mine[n] then
            m.lost()
            return
        end if
    end for
    for each n in ns
        if not m.flag[n] and not m.open[n] then m.dig(n)
    end for
    m.check()
end sub

sub mnKey(k as String)
    i = m.cy * m.w + m.cx
    if k = "OK" then
        if m.flag[i] then return
        if m.open[i] then
            m.around(i)
            return
        end if
        if not m.laid then m.lay(i)
        if m.mine[i] then
            m.lost()
            return
        end if
        m.dig(i)
        m.noise.Push("dig")
        m.check()
    else if k = "options" or k = "fastforward" then
        if m.open[i] then return
        m.flag[i] = not m.flag[i]
        if m.flag[i] then
            m.pics[i] = gPic(m.canvas, m.x0 + m.cx * m.sz + 14, m.y0 + m.cy * m.sz + 14, 48, 48, "flag", "0xF85149FF")
            m.flags = m.flags + 1
        else
            m.canvas.removeChild(m.pics[i])
            m.pics[i] = invalid
            m.flags = m.flags - 1
        end if
        m.place()
    else
        gMove(m, k, m.w, m.h)
        m.place()
    end if
end sub

' ==================== Lights Out ====================
function loNew() as Object
    return { title: "Bedtime in the Barn", start: loStart, key: loKey, tick: t48Tick, flip: loFlip, paint: loPaint }
end function

sub loStart()
    m.lit = gFill(25, false)
    m.moves = 0 : m.cx = 2 : m.cy = 2
    ' start from "all off" and press at random, so it can always be solved
    presses = 3 + m.level
    if presses > 15 then presses = 15
    order = []
    for i = 0 to 24
        order.Push(i)
    end for
    gShuffle(order)
    for i = 0 to presses - 1
        m.flip(order[i])
    end for
    m.sz = 160 : m.x0 = 560 : m.y0 = 136
    m.cells = [] : m.hens = []
    for i = 0 to 24
        m.cells.Push(gTile(m.canvas, m.x0 + (i mod 5) * m.sz, m.y0 + (i \ 5) * m.sz, m.sz - 12, m.sz - 12, "0x26364AFF"))
        m.hens.Push(gPic(m.canvas, m.x0 + (i mod 5) * m.sz + 28, m.y0 + (i \ 5) * m.sz + 28, 92, 92, "farm-11", "0xFFFFFFFF"))
    end for
    m.frame = gFrame(m.canvas, m.sz - 4, m.sz - 4, 7, "0xFFFFFFFF")
    m.paint()
end sub

sub loFlip(i as Integer)
    m.lit[i] = not m.lit[i]
    if (i mod 5) > 0 then m.lit[i - 1] = not m.lit[i - 1]
    if (i mod 5) < 4 then m.lit[i + 1] = not m.lit[i + 1]
    if i > 4 then m.lit[i - 5] = not m.lit[i - 5]
    if i < 20 then m.lit[i + 5] = not m.lit[i + 5]
end sub

sub loPaint()
    for i = 0 to 24
        c = "0x2B2030FF"
        if m.lit[i] then c = "0xE0A93AFF"
        m.hens[i].visible = m.lit[i]
        m.cells[i].blendColor = c
    end for
    m.frame.translation = [m.x0 + m.cx * m.sz - 4, m.y0 + m.cy * m.sz - 4]
    m.scoreText = "Level " + m.level.ToStr() + "   ·   Moves " + m.moves.ToStr()
end sub

sub loKey(k as String)
    if k = "OK" then
        m.flip(m.cy * 5 + m.cx)
        m.moves = m.moves + 1
    else
        gMove(m, k, 5, 5)
    end if
    m.paint()
    for i = 0 to 24
        if m.lit[i] then return
    end for
    m.over = true
    m.overText = "Good night! Lights out in " + m.moves.ToStr() + " moves"
    m.nextLevel = m.level + 1
end sub

' ==================== Box Pusher (made-up levels: boxes start on their spots and are pulled away) ====================
function bxNew() as Object
    return { title: "Horse Power", start: bxStart, key: bxKey, tick: t48Tick, make: bxMake, paint: bxPaint }
end function

function bxMake(n as Integer) as Object
    w = 12 : h = 8
    best = invalid : bestScore = -1
    dirs = [1, -1, w, -w]
    for attempt = 1 to 12
        wall = gFill(w * h, false)
        for i = 0 to w * h - 1
            x = i mod w : y = i \ w
            if x = 0 or y = 0 or x = w - 1 or y = h - 1 then wall[i] = true
        end for
        for i = 1 to 12
            wall[(1 + Rnd(h - 2) - 1) * w + 1 + Rnd(w - 2) - 1] = true
        end for
        boxAt = gFill(w * h, -1) : boxes = [] : goals = []
        guard = 0
        while boxes.Count() < n and guard < 400
            guard = guard + 1
            p = (1 + Rnd(h - 2)) * w + Rnd(w - 2)
            if p < w * h and not wall[p] and boxAt[p] < 0 then
                boxAt[p] = boxes.Count()
                boxes.Push(p) : goals.Push(p)
            end if
        end while
        if boxes.Count() = n then
            me = -1
            for t = 1 to 200
                p = Rnd(w * h) - 1
                if me < 0 and not wall[p] and boxAt[p] < 0 then me = p
            end for
            if me >= 0 then
                d = dirs[0]
                for t = 1 to 600
                    if Rnd(3) = 1 then d = dirs[Rnd(4) - 1]
                    nx = me + d
                    if wall[nx] or boxAt[nx] >= 0 then
                        d = dirs[Rnd(4) - 1]
                    else
                        behind = me - d
                        b = boxAt[behind]
                        if b >= 0 and Rnd(5) > 1 then
                            boxAt[behind] = -1
                            boxAt[me] = b
                            boxes[b] = me
                        end if
                        me = nx
                    end if
                end for
                score = 0
                for i = 0 to n - 1
                    a = boxes[i] : g = goals[i]
                    far = gAbs((a mod w) - (g mod w)) + gAbs((a \ w) - (g \ w))
                    if far = 0 then far = -4
                    score = score + far
                    for j = 0 to n - 1
                        if boxes[i] = goals[j] then score = score - 3
                    end for
                end for
                if score > bestScore then
                    bestScore = score
                    best = { wall: wall, boxes: boxes, goals: goals, me: me }
                end if
            end if
        end if
    end for
    return best
end function

sub bxStart()
    n = 2 + (m.level - 1) \ 2
    if n > 5 then n = 5
    lv = invalid
    while lv = invalid
        lv = m.make(n)
    end while
    m.wall = lv.wall : m.boxes = lv.boxes : m.goals = lv.goals : m.me = lv.me
    m.w = 12 : m.sz = 104 : m.x0 = 336 : m.y0 = 134
    m.undo = [] : m.steps = 0
    for i = 0 to m.wall.Count() - 1
        c = "0x33402AFF"
        if m.wall[i] then c = "0x7A5433FF"
        gRect(m.canvas, m.x0 + (i mod m.w) * m.sz, m.y0 + (i \ m.w) * m.sz, m.sz - 2, m.sz - 2, c)
    end for
    m.spots = {}
    for each g in m.goals
        m.spots[g.ToStr()] = true
        gPic(m.canvas, m.x0 + (g mod m.w) * m.sz + 32, m.y0 + (g \ m.w) * m.sz + 32, 38, 38, "disc", "0x3FB950FF")
    end for
    m.nodes = []
    for each b in m.boxes
        m.nodes.Push(gPic(m.canvas, 0, 0, m.sz - 18, m.sz - 18, "hay", "0xFFFFFFFF"))
    end for
    m.meNode = gPic(m.canvas, 0, 0, m.sz - 22, m.sz - 22, "farm-1", "0xFFFFFFFF")
    m.paint()
end sub

sub bxPaint()
    home = 0
    for i = 0 to m.boxes.Count() - 1
        b = m.boxes[i]
        m.nodes[i].translation = [m.x0 + (b mod m.w) * m.sz + 8, m.y0 + (b \ m.w) * m.sz + 8]
        c = "0xFFFFFFFF"
        if m.spots.DoesExist(b.ToStr()) then
            c = "0x8CFF9AFF"
            home = home + 1
        end if
        m.nodes[i].blendColor = c
    end for
    m.meNode.translation = [m.x0 + (m.me mod m.w) * m.sz + 10, m.y0 + (m.me \ m.w) * m.sz + 10]
    m.scoreText = "Level " + m.level.ToStr() + "   ·   Steps " + m.steps.ToStr()
    if home = m.boxes.Count() then
        m.over = true
        m.overText = "Level " + m.level.ToStr() + " done in " + m.steps.ToStr() + " steps"
        m.nextLevel = m.level + 1
    end if
end sub

sub bxKey(k as String)
    if k = "OK" then
        if m.undo.Count() = 0 then return
        u = m.undo.Pop()
        m.me = u.me
        if u.box >= 0 then m.boxes[u.box] = u.was
        m.steps = m.steps - 1
        m.paint()
        return
    end if
    d = 0
    if k = "left" then d = -1
    if k = "right" then d = 1
    if k = "up" then d = -m.w
    if k = "down" then d = m.w
    if d = 0 then return
    nx = m.me + d
    if m.wall[nx] then return
    hit = -1
    for i = 0 to m.boxes.Count() - 1
        if m.boxes[i] = nx then hit = i
    end for
    was = nx
    if hit >= 0 then
        far = nx + d
        if m.wall[far] then return
        for each b in m.boxes
            if b = far then return
        end for
        m.boxes[hit] = far
        m.noise.Push("push")
    end if
    m.undo.Push({ me: m.me, box: hit, was: was })
    m.me = nx
    m.steps = m.steps + 1
    if hit < 0 then m.noise.Push("step")
    m.paint()
end sub

' ==================== Pairs ====================
function prNew() as Object
    return { title: "Barn Pairs", start: prStart, key: prKey, tick: prTick, place: prPlace, turn: prTurn }
end function

sub prStart()
    m.cards = []
    for i = 0 to 11
        m.cards.Push(i) : m.cards.Push(i)
    end for
    gShuffle(m.cards)
    m.state = gFill(24, 0)      ' 0 face down, 1 turned, 2 matched
    m.up = [] : m.tries = 0 : m.found = 0
    m.cx = 0 : m.cy = 0
    m.sz = 200 : m.x0 = 360 : m.y0 = 134
    m.faces = [] : m.pics = []
    m.backs = []
    for i = 0 to 23
        x = m.x0 + (i mod 6) * m.sz : y = m.y0 + (i \ 6) * m.sz
        m.faces.Push(gTile(m.canvas, x, y, m.sz - 16, m.sz - 16, "0xA83A30FF"))
        m.backs.Push(gPic(m.canvas, x + 47, y + 42, 90, 100, "egg", "0xE7A39BFF"))
        c = m.cards[i]
        p = gPic(m.canvas, x + 32, y + 32, 120, 120, "farm-" + c.ToStr(), "0xFFFFFFFF")
        p.visible = false
        m.pics.Push(p)
    end for
    m.frame = gFrame(m.canvas, m.sz - 4, m.sz - 4, 7, "0xF2C94CFF")
    m.place()
end sub

sub prPlace()
    m.frame.translation = [m.x0 + m.cx * m.sz - 6, m.y0 + m.cy * m.sz - 6]
    m.scoreText = "Pairs " + m.found.ToStr() + " of 12   ·   Tries " + m.tries.ToStr()
end sub

sub prTurn(i as Integer, st as Integer)
    m.state[i] = st
    m.pics[i].visible = (st > 0)
    m.backs[i].visible = (st = 0)
    c = "0xA83A30FF"
    if st = 1 then c = "0x3E5A78FF"
    if st = 2 then c = "0x2F6B3CFF"
    m.faces[i].blendColor = c
end sub

sub prTick()
    ' two different cards were showing: turn them back
    m.speed = 0
    for each i in m.up
        m.turn(i, 0)
    end for
    m.up = []
end sub

sub prKey(k as String)
    if k <> "OK" then
        gMove(m, k, 6, 4)
        m.place()
        return
    end if
    if m.speed > 0 then m.tick()
    i = m.cy * 6 + m.cx
    if m.state[i] <> 0 then return
    m.turn(i, 1)
    m.up.Push(i)
    m.noise.Push("flip")
    if m.up.Count() < 2 then return
    m.tries = m.tries + 1
    a = m.up[0]
    if m.cards[a] = m.cards[i] then
        m.turn(a, 2) : m.turn(i, 2)
        m.up = []
        m.found = m.found + 1
        m.noise.Push("right")
        if m.found = 12 then
            m.over = true
            m.won = true
            m.overText = "All 12 pairs in " + m.tries.ToStr() + " tries"
        end if
    else
        m.speed = 1.0
    end if
    m.place()
end sub

' ==================== Word Guess ====================
function wgNew() as Object
    return { title: "Wise Owl Words", start: wgStart, key: wgKey, tick: t48Tick, place: wgPlace, enter: wgEnter }
end function

function wgWords() as Object
    w = "ABOUT ABOVE ACTOR ADULT AGENT ALARM ALBUM ALIEN ANGLE ANGRY APPLE ARENA ARROW ASIDE BACON BADGE BAKER BASIC BEACH BEARD BEAST BENCH BERRY BIRTH BLACK BLADE BLAME BLANK BLAZE BLOCK BLOOD BOARD BRAIN BRAND BRAVE BREAD BREAK BRICK BRIDE BRING BROOM BROWN BRUSH BUILD CABIN CABLE CANDY CARRY CHAIN CHAIR CHALK CHART CHEAP CHESS CHEST CHIEF CHILD CLEAN CLIMB CLOCK CLOUD COACH COAST COUCH COUNT COVER CRANE CREAM CROWD CROWN CURVE DAILY DANCE DEPTH DIRTY DOUBT DREAM DRESS DRINK DRIVE EAGLE EARLY EARTH EIGHT EMPTY ENJOY EQUAL EVERY EXTRA FAITH FANCY FAULT FENCE FEVER FIELD FIGHT FINAL FLAME FLASH FLOOR FLOUR FLUTE FORCE FRAME FRESH FRONT FROST FRUIT GHOST GIANT GLASS GLOBE GLOVE GRAPE GRASS GREEN GUARD GUEST GUIDE HAPPY HEART HEAVY HONEY HORSE HOTEL HOUSE HUMAN IDEAL IMAGE JELLY JEWEL JOINT JUDGE JUICE KNIFE LAUGH LAYER LEARN LEMON LEVEL LIGHT LOCAL LUCKY LUNCH MAGIC MAPLE MARCH MATCH METAL MODEL MONEY MONTH MOTOR MOUNT MOUSE MOUTH MOVIE MUSIC NERVE NIGHT NOISE NORTH NURSE OCEAN OFFER OLIVE ONION ORBIT ORDER OTHER PAINT PANEL PAPER PARTY PEACH PEARL PHONE PIANO PILOT PIZZA PLACE PLANE PLANT PLATE POINT POWER PRICE PRIDE PRINT PRIZE PROUD QUEEN QUICK QUIET RADIO RANCH REACH RIVER ROBOT ROUND ROYAL SALAD SCALE SCENE SHADE SHARK SHARP SHEEP SHELF SHELL SHINE SHIRT SHORE SKILL SLEEP SMALL SMART SMILE SMOKE SNAKE SOLID SOUND SOUTH SPACE SPARK SPEED SPICE SPOON SPORT STAGE STAIR STAND STEAM STEEL STONE STORM STORY SUGAR SWEET TABLE TEACH THUMB TIGER TITLE TOAST TOOTH TORCH TOWER TRACK TRADE TRAIN TREAT TRUCK TRUST UNCLE UNDER VALUE VIDEO VOICE WATCH WATER WHALE WHEAT WHEEL WHITE WOMAN WORLD WORRY YOUNG ZEBRA"
    return w.Split(" ")
end function

sub wgStart()
    list = wgWords()
    m.word = list[Rnd(list.Count()) - 1]
    m.row = 0 : m.typed = ""
    m.cx = 0 : m.cy = 0
    m.cells = [] : m.labels = []
    sz = 92
    for i = 0 to 29
        x = 720 + (i mod 5) * (sz + 6) : y = 126 + (i \ 5) * (sz + 6)
        m.cells.Push(gRect(m.canvas, x, y, sz, sz, "0x5A4029FF"))
        m.labels.Push(gText(m.canvas, x, y, sz, sz, "", 56, "0xFFFFFFFF"))
    end for
    gPic(m.canvas, 350, 230, 340, 306, "owl", "0xFFFFFFFF")
    m.rows = ["QWERTYUIOP", "ASDFGHJKL<", "ZXCVBNM>>>"]    ' "<" deletes, ">" enters
    m.kn = {} : m.rank = {}
    for r = 0 to 2
        for c = 0 to 9
            ch = Mid(m.rows[r], c + 1, 1)
            if ch <> ">" or c = 7 then
                w = 94
                if ch = ">" then w = 294
                n = gRect(m.canvas, 462 + c * 100, 732 + r * 80, w, 74, "0x7A5433FF")
                t = ch
                if ch = "<" then t = "DEL"
                if ch = ">" then t = "ENTER"
                gText(m.canvas, 462 + c * 100, 732 + r * 80, w, 74, t, 34, "0xFFFFFFFF")
                m.kn[ch] = n
            end if
        end for
    end for
    m.frame = gFrame(m.canvas, 102, 82, 6, "0xF2C94CFF")
    m.wide = gFrame(m.canvas, 302, 82, 6, "0xF2C94CFF")
    m.place()
end sub

sub wgPlace()
    isWide = (m.cy = 2 and m.cx >= 7)
    m.frame.visible = not isWide
    m.wide.visible = isWide
    m.frame.translation = [458 + m.cx * 100, 728 + m.cy * 80]
    m.wide.translation = [1158, 888]
    for i = 0 to 4
        m.labels[m.row * 5 + i].text = Mid(m.typed, i + 1, 1)
    end for
    m.scoreText = "Guess " + (m.row + 1).ToStr() + " of 6"
end sub

sub wgEnter()
    if Len(m.typed) < 5 then return
    cols = ["0x18222FFF", "0xB88A16FF", "0x2C8A44FF"]
    mark = gFill(5, 0) : spare = {}
    for i = 1 to 5
        w = Mid(m.word, i, 1)
        if Mid(m.typed, i, 1) = w then
            mark[i - 1] = 2
        else
            if spare[w] = invalid then spare[w] = 0
            spare[w] = spare[w] + 1
        end if
    end for
    for i = 1 to 5
        ch = Mid(m.typed, i, 1)
        if mark[i - 1] = 0 and spare[ch] <> invalid and spare[ch] > 0 then
            mark[i - 1] = 1
            spare[ch] = spare[ch] - 1
        end if
        m.cells[m.row * 5 + i - 1].color = cols[mark[i - 1]]
        if m.rank[ch] = invalid or m.rank[ch] < mark[i - 1] then
            m.rank[ch] = mark[i - 1]
            m.kn[ch].color = cols[mark[i - 1]]
        end if
    end for
    if m.typed = m.word then
        m.over = true
        m.won = true
        m.overText = m.word + "! Got it in " + (m.row + 1).ToStr()
    else if m.row = 5 then
        m.over = true
        m.overText = "The word was " + m.word
    else
        m.row = m.row + 1
        m.typed = ""
    end if
end sub

sub wgKey(k as String)
    if k = "OK" then
        ch = Mid(m.rows[m.cy], m.cx + 1, 1)
        if ch = "<" then
            if Len(m.typed) > 0 then m.typed = Left(m.typed, Len(m.typed) - 1)
        else if ch = ">" then
            m.enter()
            if m.over then return
        else if Len(m.typed) < 5 then
            m.typed = m.typed + ch
            if Len(m.typed) = 5 then
                m.cy = 2 : m.cx = 7          ' a full word: jump to ENTER
            end if
        end if
    else if k = "rewind" then
        if Len(m.typed) > 0 then m.typed = Left(m.typed, Len(m.typed) - 1)
    else
        if m.cy = 2 and m.cx >= 7 then       ' the ENTER key is three wide
            if k = "left" then m.cx = 7
            if k = "right" then m.cx = 9
        end if
        gMove(m, k, 10, 3)
    end if
    m.place()
end sub
