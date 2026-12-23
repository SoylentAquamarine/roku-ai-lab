' Arcade games, farmyard style: Duck Parade (snake), Egg Crate (falling blocks), Barn Buster (bricks), Coop Invaders,
' When Pigs Fly (one button), Corn Maze (3D) and Farmer Says (echo). See GameHost.brs.

' ==================== Snake ====================
function snNew() as Object
    return { title: "Duck Parade", start: snStart, key: snKey, tick: snTick, food: snFood, spot: snSpot }
end function

sub snStart()
    m.w = 26 : m.h = 17 : m.sz = 48 : m.x0 = 336 : m.y0 = 138
    gRect(m.canvas, m.x0 - 8, m.y0 - 8, m.w * m.sz + 16, m.h * m.sz + 16, "0x7A5433FF")
    gRect(m.canvas, m.x0, m.y0, m.w * m.sz, m.h * m.sz, "0x33502CFF")
    m.used = {}
    m.body = []            ' oldest (tail) first: { at, node }
    for i = 0 to 3
        at = 8 * m.w + 6 + i
        pic = "chick"
        if i = 3 then pic = "farm-10"
        n = gPic(m.canvas, 0, 0, m.sz - 4, m.sz - 4, pic, "0xFFFFFFFF")
        m.spot(n, at)
        m.body.Push({ at: at, node: n })
        m.used[at.ToStr()] = true
    end for
    m.apple = gPic(m.canvas, 0, 0, m.sz - 4, m.sz - 4, "farm-4", "0xFFFFFFFF")
    m.dir = "right" : m.turns = []
    m.eaten = 0
    m.food()
    m.speed = 0.15
end sub

sub snSpot(n as Object, at as Integer)
    n.translation = [m.x0 + (at mod m.w) * m.sz + 2, m.y0 + (at \ m.w) * m.sz + 2]
end sub

sub snFood()
    at = Rnd(m.w * m.h) - 1
    while m.used.DoesExist(at.ToStr())
        at = Rnd(m.w * m.h) - 1
    end while
    m.foodAt = at
    m.spot(m.apple, at)
    m.scoreText = "Ducklings " + (m.eaten + 3).ToStr()
end sub

sub snKey(k as String)
    if k <> "left" and k <> "right" and k <> "up" and k <> "down" then return
    if m.turns.Count() < 3 then m.turns.Push(k)
end sub

sub snTick()
    opp = { left: "right", right: "left", up: "down", down: "up" }
    while m.turns.Count() > 0
        t = m.turns.Shift()
        if t <> m.dir and opp[t] <> m.dir then
            m.dir = t
            exit while
        end if
    end while
    head = m.body[m.body.Count() - 1]
    x = head.at mod m.w : y = head.at \ m.w
    if m.dir = "left" then x = x - 1
    if m.dir = "right" then x = x + 1
    if m.dir = "up" then y = y - 1
    if m.dir = "down" then y = y + 1
    at = y * m.w + x
    grow = (at = m.foodAt)
    if not grow then
        tail = m.body.Shift()
        m.used.Delete(tail.at.ToStr())
    end if
    if x < 0 or y < 0 or x >= m.w or y >= m.h or m.used.DoesExist(at.ToStr()) then
        m.over = true
        m.overText = "Crash!  " + (m.eaten + 3).ToStr() + " ducklings in the parade"
        return
    end if
    ' the last duckling (or a new one) takes the duck's old place, and the duck steps forward
    if grow then
        c = gPic(m.canvas, 0, 0, m.sz - 4, m.sz - 4, "chick", "0xFFFFFFFF")
    else
        c = tail.node
    end if
    n = head.node
    head.node = c
    m.spot(c, head.at)
    m.spot(n, at)
    m.body.Push({ at: at, node: n })
    m.used[at.ToStr()] = true
    if grow then
        m.eaten = m.eaten + 1
        m.noise.Push("quack")
        m.speed = 0.15 - m.eaten * 0.002
        if m.speed < 0.07 then m.speed = 0.07
        m.food()
    end if
end sub

' ==================== Falling Blocks ====================
function blNew() as Object
    return { title: "Egg Crate", start: blStart, key: blKey, tick: blTick, paint: blPaint, fits: blFits, spawn: blSpawn, land: blLand, spots: blSpots }
end function

sub blStart()
    m.w = 10 : m.h = 20 : m.sz = 41
    x0 = 755 : y0 = 134
    gRect(m.canvas, x0 - 8, y0 - 8, m.w * m.sz + 16, m.h * m.sz + 16, "0x7A5433FF")
    gRect(m.canvas, x0, y0, m.w * m.sz, m.h * m.sz, "0x4A3524FF")
    m.g = gFill(200, 0) : m.shown = gFill(200, 0) : m.cells = []
    for i = 0 to 199
        m.cells.Push(gPic(m.canvas, x0 + (i mod 10) * m.sz + 1, y0 + (i \ 10) * m.sz + 1, m.sz - 2, m.sz - 2, "egg", "0x3A2A1CFF"))
    end for
    gText(m.canvas, 1220, 140, 260, 50, "NEXT", 32, "0x9AD0FFFF")
    m.nx = []
    for i = 0 to 15
        m.nx.Push(gPic(m.canvas, 1266 + (i mod 4) * 42, 200 + (i \ 4) * 42, 40, 40, "egg", "0xFFFFFFFF"))
    end for
    ' each piece: a list of [x, y] in a box of side n; turning is done with arithmetic
    m.shapes = [
        { n: 4, c: [[0, 1], [1, 1], [2, 1], [3, 1]] },
        { n: 2, c: [[0, 0], [1, 0], [0, 1], [1, 1]] },
        { n: 3, c: [[1, 0], [0, 1], [1, 1], [2, 1]] },
        { n: 3, c: [[0, 0], [0, 1], [1, 1], [2, 1]] },
        { n: 3, c: [[2, 0], [0, 1], [1, 1], [2, 1]] },
        { n: 3, c: [[1, 0], [2, 0], [0, 1], [1, 1]] },
        { n: 3, c: [[0, 0], [1, 0], [1, 1], [2, 1]] }
    ]
    m.pal = ["0x3A2A1CFF", "0x2ED3C6FF", "0xF2C94CFF", "0xB57BFFFF", "0x4A9EFFFF", "0xFF9F43FF", "0x3FB950FF", "0xF85149FF"]
    m.lines = 0 : m.points = 0 : m.ticks = 0 : m.heldFor = 0
    m.bag = []
    m.coming = 0
    m.spawn()
    m.speed = 0.05
end sub

sub blSpawn()
    if m.bag.Count() < 2 then
        more = [1, 2, 3, 4, 5, 6, 7]
        gShuffle(more)
        m.bag.Append(more)
    end if
    if m.coming = 0 then m.coming = m.bag.Shift()
    m.kind = m.coming
    m.coming = m.bag.Shift()
    sh = m.shapes[m.kind - 1]
    m.side = sh.n
    m.piece = sh.c
    m.px = 3 : m.py = 0
    if m.side = 2 then m.px = 4
    for i = 0 to 15
        m.nx[i].visible = false
    end for
    for each c in m.shapes[m.coming - 1].c
        m.nx[c[1] * 4 + c[0]].blendColor = m.pal[m.coming]
        m.nx[c[1] * 4 + c[0]].visible = true
    end for
    m.scoreText = "Score " + m.points.ToStr() + "   ·   Rows " + m.lines.ToStr()
    if not m.fits(m.piece, m.px, m.py) then
        m.over = true
        m.overText = "The crate is full!  Score " + m.points.ToStr()
    end if
    m.paint()
end sub

function blFits(p as Object, x as Integer, y as Integer) as Boolean
    for each c in p
        cx = x + c[0] : cy = y + c[1]
        if cx < 0 or cx > 9 or cy < 0 or cy > 19 then return false
        if m.g[cy * 10 + cx] <> 0 then return false
    end for
    return true
end function

function blSpots(y as Integer) as Object
    out = {}
    for each c in m.piece
        out[((y + c[1]) * 10 + m.px + c[0]).ToStr()] = true
    end for
    return out
end function

' Only squares whose colour changed are touched. -1 is the shadow showing where the piece will land.
sub blPaint()
    gy = m.py
    while m.fits(m.piece, m.px, gy + 1)
        gy = gy + 1
    end while
    now = m.spots(m.py) : ghost = m.spots(gy)
    for i = 0 to 199
        v = m.g[i]
        if v = 0 then
            k = i.ToStr()
            if now.DoesExist(k) then
                v = m.kind
            else if ghost.DoesExist(k) then
                v = -1
            end if
        end if
        if v <> m.shown[i] then
            m.shown[i] = v
            if v < 0 then
                m.cells[i].blendColor = "0x8A6B4AFF"
            else
                m.cells[i].blendColor = m.pal[v]
            end if
        end if
    end for
end sub

sub blLand()
    for each c in m.piece
        m.g[(m.py + c[1]) * 10 + m.px + c[0]] = m.kind
    end for
    gone = 0
    y = 19
    while y >= 0
        full = true
        for x = 0 to 9
            if m.g[y * 10 + x] = 0 then full = false
        end for
        if full then
            gone = gone + 1
            for i = y * 10 + 9 to 10 step -1
                m.g[i] = m.g[i - 10]
            end for
            for i = 0 to 9
                m.g[i] = 0
            end for
        else
            y = y - 1
        end if
    end while
    m.lines = m.lines + gone
    if gone > 0 then m.noise.Push("lines") else m.noise.Push("land")
    m.points = m.points + [0, 100, 300, 500, 800][gone] * (1 + m.lines \ 10)
    m.ticks = 0
    m.held = ""
    m.spawn()
end sub

sub blKey(k as String)
    m.heldFor = 0
    if k = "left" and m.fits(m.piece, m.px - 1, m.py) then m.px = m.px - 1
    if k = "right" and m.fits(m.piece, m.px + 1, m.py) then m.px = m.px + 1
    if k = "up" and m.side > 2 then
        turned = []
        for each c in m.piece
            turned.Push([m.side - 1 - c[1], c[0]])
        end for
        for each shift in [0, 1, -1, 2, -2]
            if m.fits(turned, m.px + shift, m.py) then
                m.piece = turned
                m.px = m.px + shift
                exit for
            end if
        end for
    end if
    if k = "OK" then
        while m.fits(m.piece, m.px, m.py + 1)
            m.py = m.py + 1
            m.points = m.points + 2
        end while
        m.paint()
        m.land()
        return
    end if
    m.paint()
end sub

sub blTick()
    m.ticks = m.ticks + 1
    if m.held = "left" or m.held = "right" then
        m.heldFor = m.heldFor + 1
        if m.heldFor > 4 then
            d = 1
            if m.held = "left" then d = -1
            if m.fits(m.piece, m.px + d, m.py) then
                m.px = m.px + d
                m.paint()
            end if
        end if
    end if
    every = 16 - m.lines \ 6
    if every < 3 then every = 3
    if m.held = "down" then every = 1
    if m.ticks < every then return
    m.ticks = 0
    if m.fits(m.piece, m.px, m.py + 1) then
        m.py = m.py + 1
        m.paint()
    else
        m.land()
    end if
end sub

' ==================== Brick Breaker ====================
function brNew() as Object
    return { title: "Barn Buster", start: brStart, key: brKey, tick: brTick, status: brStatus }
end function

sub brStart()
    gRect(m.canvas, 180, 126, 1560, 850, "0x141A26E0")
    pal = ["0xB5322AFF", "0xC2473BFF", "0xD0604CFF", "0xF7EFE2FF", "0xA9713CFF", "0xC08A4EFF", "0xE8C04AFF", "0x8A231DFF"]
    m.bricks = []
    rows = 4 + m.level
    if rows > 8 then rows = 8
    for r = 0 to rows - 1
        for c = 0 to 11
            m.bricks.Push({ x: 192 + c * 128, y: 170 + r * 44, node: gRect(m.canvas, 192 + c * 128, 170 + r * 44, 122, 38, pal[r mod 8]) })
        end for
    end for
    m.bat = 860 : m.batW = 220
    m.batNode = gPic(m.canvas, m.bat, 924, m.batW, 44, "nest", "0xFFFFFFFF")
    m.ballNode = gPic(m.canvas, 0, 0, 52, 48, "farm-9", "0xFFFFFFFF")
    m.lives = 3 : m.points = 0
    if m.carry <> invalid then
        m.lives = m.carry.lives : m.points = m.carry.points
    end if
    m.stuck = true
    m.vx = 7.0 : m.vy = -13.0
    m.status()
    m.speed = 0.03
end sub

sub brStatus()
    m.scoreText = "Level " + m.level.ToStr() + "   ·   Score " + m.points.ToStr() + "   ·   Goats " + m.lives.ToStr()
end sub

sub brKey(k as String)
    if k = "OK" and m.stuck then
        m.stuck = false
        m.vx = (Rnd(100) - 50) / 8.0
        m.vy = -13.0 - m.level
    end if
end sub

sub brTick()
    if m.held = "left" then m.bat = m.bat - 26
    if m.held = "right" then m.bat = m.bat + 26
    if m.bat < 180 then m.bat = 180
    if m.bat > 1740 - m.batW then m.bat = 1740 - m.batW
    m.batNode.translation = [m.bat, 924]
    if m.stuck then
        m.bx = m.bat + m.batW / 2 - 14 : m.by = 900
        m.ballNode.translation = [m.bx - 12, m.by - 12]
        return
    end if
    m.bx = m.bx + m.vx : m.by = m.by + m.vy
    if m.bx < 180 then
        m.bx = 180 : m.vx = gAbs(m.vx)
    end if
    if m.bx > 1712 then
        m.bx = 1712 : m.vx = -gAbs(m.vx)
    end if
    if m.by < 126 then
        m.by = 126 : m.vy = gAbs(m.vy)
    end if
    if m.vy > 0 and m.by > 902 and m.by < 950 and m.bx + 28 > m.bat and m.bx < m.bat + m.batW then
        ' where the ball meets the bat decides its new direction
        m.vx = (m.bx + 14 - m.bat - m.batW / 2) / (m.batW / 2) * 13
        m.vy = -gAbs(m.vy)
        m.by = 902
        m.noise.Push("bounce")
    end if
    hit = -1
    for i = 0 to m.bricks.Count() - 1
        b = m.bricks[i]
        if m.bx + 28 > b.x and m.bx < b.x + 122 and m.by + 28 > b.y and m.by < b.y + 38 then
            hit = i
            exit for
        end if
    end for
    if hit >= 0 then
        b = m.bricks[hit]
        mid = m.bx + 14 - m.vx          ' came from the side or from above / below?
        if mid < b.x or mid > b.x + 122 then
            m.vx = -m.vx
        else
            m.vy = -m.vy
        end if
        m.canvas.removeChild(b.node)
        m.bricks.Delete(hit)
        m.points = m.points + 10
        m.noise.Push("crack")
        m.status()
        if m.bricks.Count() = 0 then
            m.over = true
            m.overText = "Level " + m.level.ToStr() + " cleared"
            m.carry = { lives: m.lives, points: m.points }
            m.nextLevel = m.level + 1
            return
        end if
    end if
    m.ballNode.translation = [m.bx - 12, m.by - 12]
    if m.by > 980 then
        m.lives = m.lives - 1
        m.noise.Push("baa")
        m.status()
        m.stuck = true
        if m.lives = 0 then
            m.over = true
            m.overText = "Out of goats  ·  Score " + m.points.ToStr()
        end if
    end if
end sub

' ==================== Coop Invaders ====================
' The classic rules: 55 hens march side to side and step down at each edge, and speed up as there are fewer of them.
' One shot at a time, hay barricades that crumble under eggs and corn, a flying pig worth bonus points, an extra
' tractor at 1500. Every wave is SPEEDUP times faster than the one before and starts a step lower.
function alNew() as Object
    return { title: "Coop Invaders", start: alStart, key: alKey, tick: alTick, status: alStatus, turn: alTurn, shoot: alShoot, wave: alWave, hay: alHay, crumble: alCrumble, score: alScore, lose: alLose }
end function

sub alStart()
    ' ----- the difficulty curve: change these to taste -----
    m.CRAWL = 0.7          ' speed of a full flock in wave 1 (pixels per tick, 25 ticks a second)
    m.TOP = 4.5            ' the fastest it gets in wave 1
    m.SPEEDUP = 1.12       ' each wave is this much faster
    gRect(m.canvas, 0, 120, 1920, 860, "0x0B1020A0")
    gRect(m.canvas, 0, 966, 1920, 14, "0x4C8A3FFF")
    m.lives = 3 : m.points = 0 : m.bonus = false : m.wait = 0
    m.ship = 920
    m.shipNode = gPic(m.canvas, m.ship, 900, 84, 66, "tractor", "0xFFFFFFFF")
    m.pig = gPic(m.canvas, -200, 126, 96, 72, "fly-up", "0xFFFFFFFF")
    m.pigX = -999 : m.pigDir = 1 : m.pigWait = 500
    ' a pig that's been hit goes to heaven, with a halo and a harp
    m.angel = gPic(m.canvas, 0, 0, 132, 119, "pig-angel", "0xFFFFFFFF")
    m.prize = gText(m.canvas, 0, 0, 200, 60, "", 40, "0xF2C94CFF")
    m.angel.visible = false : m.prize.visible = false : m.angelT = 0
    m.big = gText(m.canvas, 460, 640, 1000, 90, "", 64, "0xF2C94CFF")
    m.stack = m.canvas.createChild("Group")
    m.shots = [] : m.bombs = []
    m.wave()
    m.speed = 0.04
end sub

' A new wave: hens back in five rows, fresh barricades, the score and tractors stay
sub alWave()
    if m.gang <> invalid then m.canvas.removeChild(m.gang)
    m.gang = m.canvas.createChild("Group")
    for each b in m.bombs
        m.canvas.removeChild(b.node)
    end for
    for each b in m.shots
        m.canvas.removeChild(b.node)
    end for
    m.bombs = [] : m.shots = [] : m.aliens = []
    pics = [0, 1, 1, 2, 3]
    worth = [30, 20, 20, 10, 10]
    for r = 0 to 4
        for c = 0 to 10
            pic = "hen-" + ((pics[r] + m.level - 1) mod 4).ToStr()
            hen = m.gang.createChild("Group")
            hen.translation = [c * 104 - 6, r * 78 - 6]
            right = gPic(hen, 0, 0, 84, 76, pic, "0xFFFFFFFF")
            left = gPic(hen, 0, 0, 84, 76, pic + "-l", "0xFFFFFFFF")
            left.visible = false
            m.aliens.Push({ x: c * 104, y: r * 78, worth: worth[r], node: hen, left: left, right: right })
        end for
    end for
    low = m.level - 1
    if low > 5 then low = 5
    m.gx = 120.0 : m.gy = 204.0 + low * 26 : m.gdir = 1
    m.gang.translation = [m.gx, m.gy]
    m.faster = 1.0
    for i = 2 to m.level
        m.faster = m.faster * m.SPEEDUP
    end for
    m.hay()
    m.safe = 0
    m.rest = 40
    m.big.text = "Wave " + m.level.ToStr()
    m.noise.Push("crow")
    m.status()
end sub

' Four barricades, each a stack of small hay blocks with a doorway underneath
sub alHay()
    m.stack.removeChildrenIndex(m.stack.getChildCount(), 0)
    m.blocks = {}
    shape = [".XXXXXX.", "XXXXXXXX", "XXXXXXXX", "XXX..XXX", "XX....XX"]
    tones = ["0xE8C04AFF", "0xD9AE3BFF", "0xF0CE62FF"]
    for n = 0 to 3
        for r = 0 to 4
            for c = 0 to 7
                if Mid(shape[r], c + 1, 1) = "X" then
                    x = 262 + n * 400 + c * 24 : y = 744 + r * 24
                    m.blocks[(x \ 24).ToStr() + "," + (y \ 24).ToStr()] = gRect(m.stack, (x \ 24) * 24, (y \ 24) * 24, 23, 23, tones[(r * 5 + c * 3) mod 3])
                end if
            end for
        end for
    end for
end sub

' Something at (x, y) hits the hay? Knocks out that block and, usually, one beside it.
function alCrumble(x as Float, y as Float) as Boolean
    c = Int(x / 24) : r = Int(y / 24)
    k = c.ToStr() + "," + r.ToStr()
    if not m.blocks.DoesExist(k) then return false
    m.stack.removeChild(m.blocks[k])
    m.blocks.Delete(k)
    side = [[1, 0], [-1, 0], [0, 1], [0, -1]][Rnd(4) - 1]
    k = (c + side[0]).ToStr() + "," + (r + side[1]).ToStr()
    if m.blocks.DoesExist(k) then
        m.stack.removeChild(m.blocks[k])
        m.blocks.Delete(k)
    end if
    return true
end function

sub alStatus()
    m.scoreText = "Wave " + m.level.ToStr() + "   ·   Score " + m.points.ToStr() + "   ·   Tractors " + m.lives.ToStr()
end sub

' The hens look where they're going
sub alTurn()
    for each a in m.aliens
        a.left.visible = (m.gdir < 0) : a.right.visible = (m.gdir > 0)
    end for
end sub

sub alScore(n as Integer)
    m.points = m.points + n
    if m.points >= 1500 and not m.bonus then
        m.bonus = true
        m.lives = m.lives + 1
    end if
    m.status()
end sub

sub alShoot()
    if m.wait > 0 or m.rest > 0 or m.shots.Count() > 0 then return
    m.wait = 5
    m.noise.Push("pop")
    m.shots.Push({ x: m.ship + 39, y: 880, node: gRect(m.canvas, m.ship + 39, 880, 6, 26, "0xF2C94CFF") })
end sub

sub alKey(k as String)
    if k = "OK" then m.shoot()
end sub

sub alLose()
    m.lives = m.lives - 1
    m.noise.Push("crash")
    m.safe = 50
    m.status()
    if m.lives <= 0 then
        m.over = true
        m.overText = "Out of tractors  ·  Score " + m.points.ToStr()
    end if
end sub

sub alTick()
    if m.wait > 0 then m.wait = m.wait - 1
    if m.safe > 0 then
        m.safe = m.safe - 1
        m.shipNode.visible = ((m.safe mod 6) < 3)
    end if
    if m.held = "OK" then m.shoot()
    if m.held = "left" then m.ship = m.ship - 20
    if m.held = "right" then m.ship = m.ship + 20
    if m.ship < 40 then m.ship = 40
    if m.ship > 1796 then m.ship = 1796
    m.shipNode.translation = [m.ship, 900]
    if m.rest > 0 then                       ' a breath before each wave
        m.rest = m.rest - 1
        if m.rest = 0 then m.big.text = ""
        return
    end if
    ' ----- the flock -----
    n = m.aliens.Count()
    lo = 9999 : hi = -1 : low = 0
    for each a in m.aliens
        if a.x < lo then lo = a.x
        if a.x > hi then hi = a.x
        if a.y > low then low = a.y
    end for
    v = m.CRAWL * 55 / n                     ' fewer hens, faster hens
    if v > m.TOP then v = m.TOP
    v = v * m.faster
    m.gx = m.gx + m.gdir * v
    if m.gx + hi + 72 > 1860 and m.gdir > 0 then
        m.gdir = -1 : m.gy = m.gy + 26 : m.turn()
    else if m.gx + lo < 60 and m.gdir < 0 then
        m.gdir = 1 : m.gy = m.gy + 26 : m.turn()
    end if
    m.gang.translation = [m.gx, m.gy]
    if m.gy + low + 64 > 890 then
        m.over = true
        m.overText = "They landed!  Score " + m.points.ToStr()
        return
    end if
    if m.gy + low + 64 > 744 then            ' hens trample the hay they walk through
        for each a in m.aliens
            if m.gy + a.y + 64 > 744 then
                m.crumble(m.gx + a.x + 36, m.gy + a.y + 50)
                m.crumble(m.gx + a.x + 12, m.gy + a.y + 50)
                m.crumble(m.gx + a.x + 60, m.gy + a.y + 50)
            end if
        end for
    end if
    ' ----- eggs: at most three, from the lowest hen of a column; every third one is laid right above the tractor -----
    if m.bombs.Count() < 3 and Rnd(Int(34 / m.faster) + 4) = 1 then
        aim = m.aliens[Rnd(n) - 1]
        if Rnd(3) = 1 then
            near = 9999
            for each a in m.aliens
                d = gAbs(m.gx + a.x - m.ship)
                if d < near then
                    near = d
                    aim = a
                end if
            end for
        end if
        for each a in m.aliens
            if a.x = aim.x and a.y > aim.y then aim = a
        end for
        ex = m.gx + aim.x + 24 : ey = m.gy + aim.y + 60
        m.bombs.Push({ x: ex + 10, y: ey, node: gPic(m.canvas, ex, ey, 28, 32, "egg", "0xFFF6E0FF") })
    end if
    ' ----- the flying pig -----
    if m.pigX < -500 then
        m.pigWait = m.pigWait - 1
        if m.pigWait <= 0 and n > 7 then
            m.pigDir = 1 : m.pigX = -100
            if Rnd(2) = 1 then
                m.pigDir = -1 : m.pigX = 1930
            end if
            look = "fly-up"
            if m.pigDir < 0 then look = "fly-up-l"
            m.pig.uri = "libpkg:/images/" + look + ".png"
            m.noise.Push("oink")
        end if
    else
        m.pigX = m.pigX + m.pigDir * 6
        if m.pigX < -110 or m.pigX > 1940 then
            m.pigX = -999 : m.pigWait = 500 + Rnd(250)
        end if
        m.pig.translation = [m.pigX, 126]
    end if
    if m.angelT > 0 then
        m.angelT = m.angelT - 1
        t = 55 - m.angelT
        x = m.angelX + 14 * Sin(t / 6.0) : y = 120 - t * 3
        m.angel.translation = [x, y] : m.prize.translation = [x + 126, y + 30]
        fade = 1.0
        if m.angelT < 22 then fade = m.angelT / 22.0
        m.angel.opacity = fade : m.prize.opacity = fade
        if m.angelT = 0 then
            m.angel.visible = false : m.prize.visible = false
        end if
    end if
    ' ----- corn -----
    if m.shots.Count() > 0 then
        sh = m.shots[0]
        sh.y = sh.y - 36
        sh.node.translation = [sh.x, sh.y]
        gone = (sh.y < 120)
        if not gone and sh.y < 880 then gone = m.crumble(sh.x + 3, sh.y + 24)
        if not gone then gone = m.crumble(sh.x + 3, sh.y + 6)
        if not gone and m.pigX > -500 and sh.y < 196 and sh.x > m.pigX and sh.x < m.pigX + 96 then
            gone = true
            prize = [50, 100, 150, 300][Rnd(4) - 1]
            m.score(prize)
            m.noise.Push("harp")
            m.angelT = 55 : m.angelX = m.pigX - 18
            m.prize.text = "+" + prize.ToStr()
            m.angel.visible = true : m.prize.visible = true
            m.pigX = -999 : m.pigWait = 500 + Rnd(250)
            m.pig.translation = [-200, 126]
        end if
        if not gone then
            for j = n - 1 to 0 step -1
                a = m.aliens[j]
                ax = m.gx + a.x : ay = m.gy + a.y
                if sh.x + 6 > ax and sh.x < ax + 72 and sh.y < ay + 64 and sh.y + 36 > ay then
                    gone = true
                    m.gang.removeChild(a.node)
                    m.aliens.Delete(j)
                    m.score(a.worth)
                    m.noise.Push("squawk")
                    exit for
                end if
            end for
        end if
        if gone then
            m.canvas.removeChild(sh.node)
            m.shots = []
        end if
    end if
    if m.aliens.Count() = 0 then
        m.level = m.level + 1
        m.wave()
        return
    end if
    ' ----- falling eggs -----
    drop = 7 * m.faster
    if n < 9 then drop = drop * 1.25
    if drop > 16 then drop = 16
    for i = m.bombs.Count() - 1 to 0 step -1
        b = m.bombs[i]
        b.y = b.y + drop
        b.node.translation = [b.x - 10, b.y]
        gone = (b.y > 940) or m.crumble(b.x + 4, b.y + 28)
        if gone then m.noise.Push("splat")
        if m.safe = 0 and b.y > 880 and b.y < 960 and b.x + 12 > m.ship + 8 and b.x < m.ship + 76 then
            gone = true
            m.lose()
        end if
        if gone then
            m.canvas.removeChild(b.node)
            m.bombs.Delete(i)
        end if
    end for
end sub

' ==================== When Pigs Fly (one button) ====================
' The posts are tall farm things (post-low-N stand on the ground, post-high-N hang from the sky). Every level has two or
' three kinds of each, picked at random; the first posts of a level still mix in the last level's, so it changes slowly.
function rkNew() as Object
    return { title: "When Pigs Fly", start: rkStart, key: rkKey, tick: rkTick, kinds: rkKinds, dress: rkDress, status: rkStatus }
end function

sub rkStart()
    m.LEVEL = 10           ' posts in a level
    m.KINDS_OF = 8         ' pictures there are of each sort
    ' how wide each kind is (half of it) further than 190 pixels from its tip: the pig only bonks on what's there
    m.THICK = { low: [49, 42, 45, 45, 49, 45, 10, 30], high: [49, 35, 48, 47, 48, 47, 45, 12] }
    gRect(m.canvas, 0, 120, 1920, 860, "0x0B102060")
    m.field = m.canvas.createChild("Group")
    m.field.clippingRect = [0, 120, 1920, 860]
    m.y = 480.0 : m.vy = 0.0 : m.points = 0 : m.going = false : m.made = 0
    m.old = invalid
    m.now = m.kinds(invalid)
    m.gates = []
    for i = 0 to 3
        g = { x: 1100 + i * 520, gap: 0, done: false, fresh: true, low: gPic(m.field, 0, 0, 110, 760, "post-low-0", "0xFFFFFFFF"), high: gPic(m.field, 0, 0, 110, 760, "post-high-0", "0xFFFFFFFF") }
        m.gates.Push(g)
    end for
    gRect(m.canvas, 0, 966, 1920, 14, "0x4C8A3FFF")
    m.ship = m.canvas.createChild("Group")
    m.ship.translation = [400, m.y]
    m.wingUp = gPic(m.ship, 0, -10, 96, 86, "fly-up", "0xFFFFFFFF")
    m.wingDown = gPic(m.ship, 0, -10, 96, 86, "fly-down", "0xFFFFFFFF")
    m.wingDown.visible = false
    m.scoreText = "OK to start"
    m.speed = 0.033
end sub

' Two or three kinds of each sort for a level, not the ones it had before
function rkKinds(before as Dynamic) as Object
    out = { low: [], high: [] }
    for each sort in ["low", "high"]
        all = []
        for i = 0 to m.KINDS_OF - 1
            seen = false
            if before <> invalid then
                for each b in before[sort]
                    if b = i then seen = true
                end for
            end if
            if not seen then all.Push(i)
        end for
        gShuffle(all)
        n = 1 + Rnd(2)
        for i = 0 to n - 1
            out[sort].Push(all[i])
        end for
    end for
    return out
end function

' New pictures for a post that comes in on the right
sub rkDress(g as Object)
    at = m.made mod m.LEVEL
    if at = 0 and m.made > 0 then
        m.old = m.now
        m.now = m.kinds(m.old)
    end if
    m.made = m.made + 1
    for each sort in ["low", "high"]
        from = m.now
        if m.old <> invalid and Rnd(6) > at + 1 then from = m.old      ' post 1 of a level: mostly old ones; from post 6 on: all new
        k = from[sort][Rnd(from[sort].Count()) - 1]
        if sort = "low" then g.lowThick = m.THICK.low[k] else g.highThick = m.THICK.high[k]
        g[sort].uri = "libpkg:/images/post-" + sort + "-" + k.ToStr() + ".png"
    end for
end sub

sub rkStatus()
    m.scoreText = "Level " + (m.points \ m.LEVEL + 1).ToStr() + "   ·   Posts " + m.points.ToStr()
end sub

sub rkKey(k as String)
    if k = "OK" or k = "up" then
        if not m.going then
            m.going = true
            m.status()
        end if
        m.vy = -13.5
        m.noise.Push("flap")
    end if
end sub

sub rkTick()
    size = 330 - m.points * 4
    if size < 210 then size = 210
    fast = 10 + m.points / 6
    if fast > 18 then fast = 18
    for each g in m.gates
        if m.going then g.x = g.x - fast
        if g.x < -120 then
            g.x = g.x + 2080 : g.fresh = true : g.done = false
        end if
        if g.fresh then
            g.fresh = false
            g.gap = 180 + Rnd(720 - size)
            g.size = size
            m.dress(g)
        end if
        g.high.translation = [g.x, g.gap - 760]
        g.low.translation = [g.x, g.gap + g.size]
        if not g.done and g.x + 110 < 400 then
            g.done = true
            m.points = m.points + 1
            if m.points mod m.LEVEL = 0 then m.noise.Push("crow") else m.noise.Push("pass")
            m.status()
        end if
        off = gAbs(g.x + 55 - 448) - 38          ' from the post's middle to the pig's near side
        above = g.gap - m.y - 8 : below = m.y + 56 - g.gap - g.size
        if above > 0 then
            thick = 49
            if above > 238 then thick = g.highThick
            if off < thick then m.over = true
        else if below > 0 then
            thick = 49
            if below > 238 then thick = g.lowThick
            if off < thick then m.over = true
        end if
    end for
    if not m.going then return
    m.vy = m.vy + 1.15
    m.y = m.y + m.vy
    if m.y < 120 then
        m.y = 120 : m.vy = 0
    end if
    m.ship.translation = [400, m.y]
    m.wingDown.visible = (m.vy < -4) : m.wingUp.visible = (m.vy >= -4)
    if m.y > 916 then m.over = true
    if m.over then
        m.noise.Push("bonk")
        m.overText = "Bonk!  Posts passed: " + m.points.ToStr()
    end if
end sub

' ==================== Corn Maze (walls drawn as columns, the way early-90s games did it) ====================
function mzNew() as Object
    return { title: "Corn Maze", start: mzStart, key: mzKey, tick: mzTick, build: mzBuild, draw: mzDraw, free: mzFree }
end function

' Carves a maze into a w x w grid of blocks (1 = corn, 0 = open, 2 = the barn)
sub mzBuild()
    m.w = 7 + 2 * m.level
    if m.w > 21 then m.w = 21
    w = m.w
    m.g = gFill(w * w, 1)
    trail = [w + 1]
    m.g[w + 1] = 0
    far = w + 1 : farLen = 0
    while trail.Count() > 0
        c = trail[trail.Count() - 1]
        opts = []
        x = c mod w : y = c \ w
        if x > 2 and m.g[c - 2] = 1 then opts.Push(-1)
        if x < w - 3 and m.g[c + 2] = 1 then opts.Push(1)
        if y > 2 and m.g[c - 2 * w] = 1 then opts.Push(-w)
        if y < w - 3 and m.g[c + 2 * w] = 1 then opts.Push(w)
        if opts.Count() = 0 then
            trail.Pop()
        else
            d = opts[Rnd(opts.Count()) - 1]
            m.g[c + d] = 0 : m.g[c + 2 * d] = 0
            trail.Push(c + 2 * d)
            if trail.Count() > farLen then
                farLen = trail.Count()
                far = c + 2 * d
            end if
        end if
    end while
    m.goal = far
    ' the far end is a dead end: the red barn stands in it
    m.g[far] = 2
end sub

sub mzStart()
    m.build()
    m.x = 1.5 : m.y = 1.5
    m.ang = 0.0
    if m.g[m.w + 2] <> 0 then m.ang = 1.5708
    gRect(m.canvas, 0, 126, 1920, 425, "0x27305CFF")
    gRect(m.canvas, 0, 551, 1920, 425, "0x3A2A1CFF")
    m.n = 80
    m.col = []
    for i = 0 to m.n - 1
        m.col.Push(gRect(m.canvas, i * 24, 551, 24, 2, "0x000000FF"))
    end for
    ' the map (OK shows it)
    m.map = m.canvas.createChild("Group")
    sz = 560 \ m.w
    m.ms = sz
    m.map.translation = [1900 - sz * m.w, 136]
    gRect(m.map, -8, -8, sz * m.w + 16, sz * m.w + 16, "0x0A121BE8")
    for i = 0 to m.w * m.w - 1
        if m.g[i] > 0 then
            c = "0x6E8F3CFF"
            if m.g[i] = 2 then c = "0xD9372CFF"
            gRect(m.map, (i mod m.w) * sz, (i \ m.w) * sz, sz - 1, sz - 1, c)
        end if
    end for
    m.me = gPic(m.map, 0, 0, sz, sz, "farm-11", "0xFFFFFFFF")
    m.map.visible = false
    ' wall shades: near = bright, far = dark; two sets so corners stand out
    m.shade = []
    hexd = "0123456789ABCDEF"
    for side = 0 to 3
        list = []
        for i = 0 to 31
            f = (1.0 - i / 36.0)
            if side mod 2 = 1 then f = f * 0.72
            r = Int(150 * f) : g = Int(165 * f) : b = Int(58 * f)
            if side > 1 then
                r = Int(225 * f) : g = Int(55 * f) : b = Int(45 * f)
            end if
            t = "0x"
            for each v in [r, g, b]
                t = t + Mid(hexd, v \ 16 + 1, 1) + Mid(hexd, (v mod 16) + 1, 1)
            end for
            list.Push(t + "FF")
        end for
        m.shade.Push(list)
    end for
    m.steps = 0
    m.draw()
    m.scoreText = "Maze " + m.level.ToStr()
    m.speed = 0.05
end sub

function mzFree(x as Float, y as Float) as Boolean
    r = 0.22
    for each c in [[x - r, y - r], [x + r, y - r], [x - r, y + r], [x + r, y + r]]
        if m.g[Int(c[1]) * m.w + Int(c[0])] > 0 then return false
    end for
    return true
end function

sub mzKey(k as String)
    if k = "OK" then m.map.visible = not m.map.visible
    m.pressed = k                   ' a quick tap still moves a little
end sub

sub mzTick()
    k = m.held
    if k = "" and m.pressed <> invalid then k = m.pressed
    m.pressed = invalid
    if k = "" then return
    turned = false
    if k = "left" then
        m.ang = m.ang - 0.11 : turned = true
    else if k = "right" then
        m.ang = m.ang + 0.11 : turned = true
    else if k = "up" or k = "down" then
        d = 0.14
        if k = "down" then d = -0.1
        dx = Cos(m.ang) * d : dy = Sin(m.ang) * d
        if m.free(m.x + dx, m.y) then m.x = m.x + dx    ' slide along walls
        if m.free(m.x, m.y + dy) then m.y = m.y + dy
        turned = true
    end if
    if not turned then return
    m.draw()
    if Abs(m.x - (m.goal mod m.w) - 0.5) + Abs(m.y - (m.goal \ m.w) - 0.5) < 1.0 then
        m.over = true
        m.overText = "You found the barn in maze " + m.level.ToStr()
        m.nextLevel = m.level + 1
    end if
end sub

' One ray per column: step from grid line to grid line until a wall, then draw a bar as tall as the wall is near
sub mzDraw()
    g = m.g : w = m.w : px = m.x : py = m.y
    ca = Cos(m.ang) : sa = Sin(m.ang)
    n = m.n : cols = m.col : shade = m.shade
    for i = 0 to n - 1
        cam = (2.0 * i / n - 1.0) * 0.8
        rx = ca - sa * cam : ry = sa + ca * cam
        if rx = 0 then rx = 0.0001
        if ry = 0 then ry = 0.0001
        mx = Int(px) : my = Int(py)
        ex = Abs(1.0 / rx) : ey = Abs(1.0 / ry)
        if rx < 0 then
            stx = -1 : tx = (px - mx) * ex
        else
            stx = 1 : tx = (mx + 1.0 - px) * ex
        end if
        if ry < 0 then
            sty = -1 : ty = (py - my) * ey
        else
            sty = 1 : ty = (my + 1.0 - py) * ey
        end if
        v = 0
        while v = 0
            if tx < ty then
                far = tx : tx = tx + ex : mx = mx + stx : side = 0
            else
                far = ty : ty = ty + ey : my = my + sty : side = 1
            end if
            v = g[my * w + mx]
        end while
        if far < 0.1 then far = 0.1
        h = Int(720 / far)
        if h > 850 then h = 850
        sh = Int(far * 3)
        if sh > 31 then sh = 31
        if v = 2 then side = side + 2
        c = cols[i]
        c.height = h
        c.translation = [i * 24, 551 - h \ 2]
        c.color = shade[side][sh]
    end for
    m.me.translation = [Int((px - 0.5) * m.ms), Int((py - 0.5) * m.ms)]
end sub

' ==================== Echo ====================
function ecNew() as Object
    return { title: "Farmer Says", start: ecStart, key: ecKey, tick: ecTick, light: ecLight, more: ecMore }
end function

sub ecStart()
    m.names = ["up", "right", "down", "left"]
    m.voices = ["quack", "oink", "moo", "baa"]
    m.dim = ["0x1E5530FF", "0x20456FFF", "0x6E5A1FFF", "0x702A27FF"]
    m.lit = ["0x5BFF8CFF", "0x6CB8FFFF", "0xFFE36BFF", "0xFF6B62FF"]
    at = [[800, 134], [1090, 394], [800, 654], [510, 394]]
    m.pads = []
    for i = 0 to 3
        m.pads.Push(gTile(m.canvas, at[i][0], at[i][1], 320, 300, m.dim[i]))
        gPic(m.canvas, at[i][0] + 70, at[i][1] + 60, 180, 170, ["farm-10", "farm-8", "farm-11", "farm-6"][i], "0xFFFFFFFF")
    end for
    m.say = gText(m.canvas, 830, 454, 260, 180, "", 44, "0xFFFFFFFF")
    m.seq = []
    m.more()
end sub

sub ecMore()
    m.seq.Push(Rnd(4) - 1)
    m.at = 0 : m.showing = true : m.phase = 0
    if m.seq.Count() = 1 then m.phase = -3     ' give the pictures time to load before the very first flash
    m.say.text = "Watch"
    m.scoreText = "Round " + m.seq.Count().ToStr()
    m.light(-1)
    m.speed = 0.4
end sub

sub ecLight(n as Integer)
    for i = 0 to 3
        c = m.dim[i]
        if i = n then c = m.lit[i]
        m.pads[i].blendColor = c
    end for
end sub

sub ecTick()
    if not m.showing then
        m.light(-1)
        m.speed = 0
        if m.at >= m.seq.Count() then m.more()
        return
    end if
    m.phase = m.phase + 1
    if m.phase < 3 then return              ' a short breath first
    if (m.phase mod 2) = 1 then
        if m.at < m.seq.Count() then
            m.light(m.seq[m.at])
            m.noise.Push(m.voices[m.seq[m.at]])
            m.at = m.at + 1
        else
            m.showing = false : m.at = 0
            m.say.text = "Your turn"
            m.speed = 0
        end if
    else
        m.light(-1)
    end if
end sub

sub ecKey(k as String)
    if m.showing or m.at >= m.seq.Count() then return
    n = -1
    for i = 0 to 3
        if m.names[i] = k then n = i
    end for
    if n < 0 then return
    m.light(n)
    m.noise.Push(m.voices[n])
    if n <> m.seq[m.at] then
        m.over = true
        m.overText = "Missed it  ·  You remembered " + (m.seq.Count() - 1).ToStr()
        return
    end if
    m.at = m.at + 1
    m.speed = 0.36 + (m.at mod 2) * 0.01      ' a new number restarts the timer that puts the light out
end sub
