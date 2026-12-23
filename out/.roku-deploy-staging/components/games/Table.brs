' Table games against the TV, farmyard style: Cows and Pigs (four in a row), Black Sheep (reversi) and Foxy 21
' (blackjack). See GameHost.brs.

' ==================== Four in a Row ====================
function f4New() as Object
    return { title: "Cows and Pigs", hint: "Left / Right pick a column   ·   OK drops your cow   ·   Four in a row wins", start: f4Start, key: f4Key, tick: f4Tick, drop: f4Drop, wins: f4Wins, place: f4Place, think: f4Think, room: f4Room, rate: f4Rate }
end function

sub f4Start()
    m.g = gFill(42, 0)
    m.sz = 124 : m.x0 = 526 : m.y0 = 226
    gTile(m.canvas, m.x0 - 14, m.y0 - 14, 7 * m.sz + 28, 6 * m.sz + 28, "0xA83A30FF")
    m.nodes = []
    for i = 0 to 41
        m.nodes.Push(gPic(m.canvas, m.x0 + (i mod 7) * m.sz + 8, m.y0 + (i \ 7) * m.sz + 8, m.sz - 16, m.sz - 16, "disc", "0x3A1512FF"))
    end for
    m.hand = gPic(m.canvas, 0, 0, 80, 84, "farm-11", "0xFFFFFFFF")
    m.cx = 3 : m.cy = 0
    m.scoreText = "Your turn"
    m.place()
end sub

sub f4Place()
    m.hand.translation = [m.x0 + m.cx * m.sz + 22, 122]
end sub

function f4Room(c as Integer) as Integer
    for r = 5 to 0 step -1
        if m.g[r * 7 + c] = 0 then return r * 7 + c
    end for
    return -1
end function

' Did the disc at "at" make four?
function f4Wins(at as Integer) as Boolean
    who = m.g[at] : c0 = at mod 7 : r0 = at \ 7
    for each d in [[1, 0], [0, 1], [1, 1], [1, -1]]
        n = 1
        for each way in [1, -1]
            c = c0 + d[0] * way : r = r0 + d[1] * way
            while c >= 0 and c < 7 and r >= 0 and r < 6 and m.g[r * 7 + c] = who
                n = n + 1
                c = c + d[0] * way : r = r + d[1] * way
                if n > 7 then exit while
            end while
        end for
        if n >= 4 then return true
    end for
    return false
end function

function f4Drop(c as Integer, who as Integer) as Boolean
    at = m.room(c)
    if at < 0 then return false
    m.g[at] = who
    pt = m.nodes[at].translation
    gPic(m.canvas, pt[0] + 6, pt[1] + 6, 96, 96, ["", "farm-11", "farm-8"][who], "0xFFFFFFFF")
    m.nodes[at].blendColor = ["", "0x3F6B8FFF", "0x5C7A3AFF"][who]
    if m.wins(at) then
        m.over = true
        m.overText = ["", "You win!", "The TV wins this one"][who]
    else
        full = true
        for i = 0 to 6
            if m.g[i] = 0 then full = false
        end for
        if full then
            m.over = true
            m.overText = "A draw"
        end if
    end if
    return true
end function

' How good is the square "at" for "who": counts open lines of four through it
function f4Rate(at as Integer, who as Integer) as Integer
    score = 0 : c0 = at mod 7 : r0 = at \ 7
    for each d in [[1, 0], [0, 1], [1, 1], [1, -1]]
        for back = 0 to 3
            mine = 0 : ok = true
            for i = 0 to 3
                c = c0 + d[0] * (i - back) : r = r0 + d[1] * (i - back)
                if c < 0 or c > 6 or r < 0 or r > 5 then
                    ok = false
                else if m.g[r * 7 + c] = who then
                    mine = mine + 1
                else if m.g[r * 7 + c] <> 0 then
                    ok = false
                end if
            end for
            if ok then score = score + [1, 4, 14, 100][mine]
        end for
    end for
    return score
end function

function f4Think() as Integer
    best = -1 : top = -99999
    for each c in [3, 2, 4, 1, 5, 0, 6]
        at = m.room(c)
        if at >= 0 then
            v = m.rate(at, 2) * 2 + m.rate(at, 1) + Rnd(4)
            m.g[at] = 2
            if m.wins(at) then v = v + 50000
            m.g[at] = 1
            if m.wins(at) then v = v + 20000
            m.g[at] = 2
            ' what could the player do after this?
            for c2 = 0 to 6
                a2 = m.room(c2)
                if a2 >= 0 then
                    m.g[a2] = 1
                    if m.wins(a2) then v = v - 5000
                    m.g[a2] = 0
                end if
            end for
            m.g[at] = 0
            if v > top then
                top = v
                best = c
            end if
        end if
    end for
    return best
end function

sub f4Tick()
    m.speed = 0
    m.drop(m.think(), 2)
    m.scoreText = "Your turn"
end sub

sub f4Key(k as String)
    if k = "OK" or k = "down" then
        if m.speed > 0 then return
        if not m.drop(m.cx, 1) then return
        if not m.over then
            m.scoreText = "The TV is thinking"
            m.speed = 0.6
        end if
    else if k = "left" or k = "right" then
        gMove(m, k, 7, 1)
        m.place()
    end if
end sub

' ==================== Reversi ====================
function rvNew() as Object
    return { title: "Black Sheep", hint: "OK puts a sheep on a dot; trapped sheep join your flock", start: rvStart, key: rvKey, tick: rvTick, flips: rvFlips, play: rvPlay, paint: rvPaint, moves: rvMoves, after: rvAfter }
end function

sub rvStart()
    m.g = gFill(64, 0)
    m.g[27] = 2 : m.g[36] = 2 : m.g[28] = 1 : m.g[35] = 1
    m.sz = 104 : m.x0 = 544 : m.y0 = 134
    m.nodes = [] : m.dots = [] : m.shown = gFill(64, -1)
    for i = 0 to 63
        x = m.x0 + (i mod 8) * m.sz : y = m.y0 + (i \ 8) * m.sz
        gRect(m.canvas, x, y, m.sz - 3, m.sz - 3, "0x4C7A3AFF")
        m.nodes.Push(gPic(m.canvas, x + 8, y + 8, m.sz - 19, m.sz - 19, "farm-6", "0xFFFFFFFF"))
        m.dots.Push(gPic(m.canvas, x + 40, y + 40, 20, 20, "disc", "0xA6F0B4A0"))
    end for
    m.frame = gFrame(m.canvas, m.sz + 3, m.sz + 3, 7, "0xF2C94CFF")
    m.cx = 3 : m.cy = 2
    ' corners are gold, the squares next to them are traps
    m.worth = [90, -20, 10, 6, 6, 10, -20, 90, -20, -40, 1, 1, 1, 1, -40, -20, 10, 1, 4, 2, 2, 4, 1, 10, 6, 1, 2, 1, 1, 2, 1, 6]
    m.paint()
end sub

function rvFlips(at as Integer, who as Integer) as Object
    out = []
    if m.g[at] <> 0 then return out
    x0 = at mod 8 : y0 = at \ 8
    for dy = -1 to 1
        for dx = -1 to 1
            if dx <> 0 or dy <> 0 then
                x = x0 + dx : y = y0 + dy : run1 = []
                while x >= 0 and x < 8 and y >= 0 and y < 8 and m.g[y * 8 + x] = 3 - who
                    run1.Push(y * 8 + x)
                    x = x + dx : y = y + dy
                end while
                if run1.Count() > 0 and x >= 0 and x < 8 and y >= 0 and y < 8 and m.g[y * 8 + x] = who then out.Append(run1)
            end if
        end for
    end for
    return out
end function

function rvMoves(who as Integer) as Object
    out = []
    for i = 0 to 63
        if m.g[i] = 0 then
            f = m.flips(i, who)
            if f.Count() > 0 then out.Push({ at: i, f: f })
        end if
    end for
    return out
end function

sub rvPlay(mv as Object, who as Integer)
    m.g[mv.at] = who
    for each i in mv.f
        m.g[i] = who
    end for
end sub

sub rvPaint()
    can = {}
    if m.speed = 0 then
        for each mv in m.moves(1)
            can[mv.at.ToStr()] = true
        end for
    end if
    a = 0 : b = 0
    for i = 0 to 63
        v = m.g[i]
        if v = 1 then a = a + 1
        if v = 2 then b = b + 1
        if v <> m.shown[i] then
            m.shown[i] = v
            m.nodes[i].visible = (v > 0)
            c = "0xFFFFFFFF"
            if v = 2 then c = "0x5A5668FF"
            m.nodes[i].blendColor = c
        end if
        m.dots[i].visible = can.DoesExist(i.ToStr())
    end for
    m.a = a : m.b = b
    m.scoreText = "You (white) " + a.ToStr() + "   ·   TV (black) " + b.ToStr()
    m.frame.translation = [m.x0 + m.cx * m.sz - 3, m.y0 + m.cy * m.sz - 3]
end sub

' Whose turn is it after "who" played? Handles passes and the end.
sub rvAfter(who as Integer)
    mine = m.moves(1).Count() : tvs = m.moves(2).Count()
    m.speed = 0
    if mine = 0 and tvs = 0 then
        m.paint()
        m.over = true
        m.overText = "A draw"
        if m.a > m.b then m.overText = "You win  " + m.a.ToStr() + " to " + m.b.ToStr()
        if m.b > m.a then m.overText = "The TV wins  " + m.b.ToStr() + " to " + m.a.ToStr()
        return
    end if
    if (who = 1 and tvs > 0) or (who = 2 and mine = 0) then m.speed = 0.8
    m.paint()
end sub

sub rvTick()
    best = invalid : top = -99999
    for each mv in m.moves(2)
        i = mv.at
        k = i
        if k > 31 then k = 63 - k
        v = m.worth[k] * 4 + mv.f.Count() + Rnd(3)
        ' how many moves would this leave the player?
        old = []
        old.Append(m.g)
        m.play(mv, 2)
        for each r in m.moves(1)
            v = v - 2
            if r.at = 0 or r.at = 7 or r.at = 56 or r.at = 63 then v = v - 150
        end for
        m.g = old
        if v > top then
            top = v
            best = mv
        end if
    end for
    if best <> invalid then m.play(best, 2)
    m.after(2)
end sub

sub rvKey(k as String)
    if k = "OK" then
        if m.speed > 0 then return
        at = m.cy * 8 + m.cx
        f = m.flips(at, 1)
        if f.Count() = 0 then return
        m.play({ at: at, f: f }, 1)
        m.after(1)
    else
        gMove(m, k, 8, 8)
        m.paint()
    end if
end sub

' ==================== Blackjack (play chips only) ====================
function bjNew() as Object
    return { title: "Foxy 21", hint: "Left / Right choose, OK does it   ·   The fox stands on 17   ·   You bet eggs, not money", start: bjStart, key: bjKey, tick: bjTick, card: bjCard, total: bjTotal, show: bjShow, deal: bjDeal, finish: bjFinish, draw: bjDraw }
end function

sub bjStart()
    m.chips = 100 : m.bet = 10
    gRect(m.canvas, 0, 126, 1920, 850, "0x2F5A2EE8")
    m.hands = m.canvas.createChild("Group")
    m.dl = gText(m.canvas, 96, 150, 400, 50, "The fox", 34, "0xD6F5E0FF", "left")
    m.yl = gText(m.canvas, 96, 520, 400, 50, "You", 34, "0xD6F5E0FF", "left")
    m.say = gText(m.canvas, 1000, 440, 824, 80, "", 44, "0xF2C94CFF", "right")
    m.btn = []
    names = ["Hit", "Stand", "Double"]
    for i = 0 to 2
        b = gTile(m.canvas, 560 + i * 280, 872, 250, 84, "0x1C2A3AFF")
        l = gText(m.canvas, 560 + i * 280, 872, 250, 84, names[i], 36, "0xFFFFFFFF")
        m.btn.Push({ b: b, l: l })
    end for
    m.deck = []
    m.cx = 0 : m.cy = 0
    m.deal()
end sub

function bjDraw() as Object
    if m.deck.Count() = 0 then
        for su = 0 to 3
            for r = 1 to 13
                m.deck.Push({ su: su, r: r })
            end for
        end for
        gShuffle(m.deck)
    end if
    return m.deck.Pop()
end function

sub bjDeal()
    if m.deck.Count() < 15 then m.deck = []
    m.you = [m.draw(), m.draw()]
    m.tv = [m.draw(), m.draw()]
    m.playing = true : m.hidden = true
    m.cx = 0
    m.stake = m.bet
    m.say.text = ""
    m.show()
    if m.total(m.you) = 21 then m.finish()
end sub

function bjTotal(h as Object) as Integer
    t = 0 : aces = 0
    for each c in h
        v = c.r
        if v > 10 then v = 10
        if v = 1 then
            v = 11 : aces = aces + 1
        end if
        t = t + v
    end for
    while t > 21 and aces > 0
        t = t - 10 : aces = aces - 1
    end while
    return t
end function

sub bjCard(c as Object, x as Integer, y as Integer, back as Boolean)
    if back then
        gTile(m.hands, x, y, 190, 270, "0xA83A30FF")
        gPic(m.hands, x + 35, y + 80, 120, 108, "farm-3", "0xFFFFFFFF")
        return
    end if
    red = "0xD0312DFF"
    if c.su = 0 or c.su = 3 then red = "0x14181FFF"
    gTile(m.hands, x, y, 190, 270, "0xFAFAF5FF")
    names = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
    gText(m.hands, x + 14, y + 8, 100, 70, names[c.r - 1], 56, red, "left")
    gPic(m.hands, x + 45, y + 110, 100, 110, "suit-" + c.su.ToStr(), red)
end sub

sub bjShow()
    m.hands.removeChildrenIndex(m.hands.getChildCount(), 0)
    for i = 0 to m.tv.Count() - 1
        m.card(m.tv[i], 96 + i * 206, 206, m.hidden and i = 1)
    end for
    for i = 0 to m.you.Count() - 1
        m.card(m.you[i], 96 + i * 206, 576, false)
    end for
    d = "The fox"
    if not m.hidden then d = "The fox  " + m.total(m.tv).ToStr()
    m.dl.text = d
    m.yl.text = "You  " + m.total(m.you).ToStr()
    for i = 0 to 2
        on = (m.playing and i = m.cx)
        c = "0x1C2A3AFF"
        if on then c = "0xF2C94CFF"
        m.btn[i].b.blendColor = c
        t = "0xFFFFFFFF"
        if on then t = "0x14181FFF"
        m.btn[i].l.color = t
        m.btn[i].b.visible = m.playing : m.btn[i].l.visible = m.playing
    end for
    m.scoreText = "Eggs " + m.chips.ToStr() + "   ·   Bet " + m.stake.ToStr()
end sub

sub bjFinish()
    m.playing = false : m.hidden = false
    mine = m.total(m.you)
    natural = (mine = 21 and m.you.Count() = 2)
    if mine <= 21 and not natural then
        while m.total(m.tv) < 17
            m.tv.Push(m.draw())
        end while
    end if
    his = m.total(m.tv)
    if mine > 21 then
        win = -m.stake : t = "Bust"
    else if natural and not (his = 21 and m.tv.Count() = 2) then
        win = m.stake * 3 \ 2 : t = "Blackjack!"
    else if his > 21 then
        win = m.stake : t = "The fox busts"
    else if his > mine then
        win = -m.stake : t = "The fox wins"
    else if mine > his then
        win = m.stake : t = "You win"
    else
        win = 0 : t = "A tie"
    end if
    m.chips = m.chips + win
    m.show()
    m.say.text = t + "   ·   OK deals again"
    if m.chips < m.bet then
        m.over = true
        m.overText = "Out of eggs"
    end if
end sub

sub bjTick()
end sub

sub bjKey(k as String)
    if k = "OK" then
        if not m.playing then
            m.deal()
        else if m.cx = 1 then
            m.finish()
        else
            if m.cx = 2 then
                if m.you.Count() > 2 or m.chips < m.stake * 2 then return
                m.stake = m.stake * 2
            end if
            m.you.Push(m.draw())
            if m.cx = 2 or m.total(m.you) >= 21 then
                m.finish()
            else
                m.show()
            end if
        end if
    else if m.playing and (k = "left" or k = "right") then
        gMove(m, k, 3, 1)
        m.show()
    end if
end sub
