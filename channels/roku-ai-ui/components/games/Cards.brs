' Card games: High Hen Low Hen, Barn Poker, Haystack Solitaire, Crazy Goats (on the hub, for several TVs) and the deck
' picker. (Foxy 21 is in Table.brs.) A card is a name like "AS" or "10H"; its picture comes from the hub:
' m.cards + name + ".png", where m.cards is the address of the deck picked under Games > Cards > Choose the deck.

function cdDeck() as Object
    out = []
    for each su in ["S", "H", "D", "C"]
        for each r in ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
            out.Push(r + su)
        end for
    end for
    gShuffle(out)
    return out
end function

function cdSuit(c as String) as String
    return Right(c, 1)
end function

' 1 (ace) to 13 (king)
function cdRank(c as String) as Integer
    r = Left(c, Len(c) - 1)
    if r = "A" then return 1
    if r = "J" then return 11
    if r = "Q" then return 12
    if r = "K" then return 13
    return Val(r)
end function

function cdRed(c as String) as Boolean
    su = Right(c, 1)
    return su = "H" or su = "D"
end function

function gCard(p as Object, x as Float, y as Float, w as Float, h as Float, deck as String, c as String) as Object
    n = p.createChild("Poster")
    n.loadDisplayMode = "scaleToFill"
    n.translation = [x, y] : n.width = w : n.height = h
    n.uri = deck + c + ".png"
    return n
end function

' ==================== High Hen, Low Hen ====================
function hlNew() as Object
    return { title: "High Hen, Low Hen", start: hlStart, key: hlKey, tick: hlTick, deal: hlDeal }
end function

sub hlStart()
    m.deck = cdDeck()
    m.run = 0 : m.busy = false
    gTile(m.canvas, 420, 190, 1080, 700, "0x2F5A2EE8")
    m.table = m.canvas.createChild("Group")
    m.say = gText(m.canvas, 460, 790, 1000, 80, "Higher or lower?", 44, "0xF2C94CFF")
    m.now = m.deck.Pop()
    m.deal()
end sub

sub hlDeal()
    m.table.removeChildrenIndex(m.table.getChildCount(), 0)
    m.left1 = gCard(m.table, 560, 250, 350, 500, m.cards, m.now)
    m.right1 = gCard(m.table, 1010, 250, 350, 500, m.cards, "back")
    m.scoreText = "In a row " + m.run.ToStr() + "   ·   Cards left " + m.deck.Count().ToStr()
end sub

sub hlKey(k as String)
    if m.busy or (k <> "up" and k <> "down") then return
    m.noise.Push("flip")
    m.coming = m.deck.Pop()
    m.right1.uri = m.cards + m.coming + ".png"
    a = cdRank(m.now) : b = cdRank(m.coming)
    good = (a = b) or (k = "up" and b > a) or (k = "down" and b < a)
    if not good then
        m.over = true
        m.overText = "Wrong!  " + m.run.ToStr() + " in a row"
        return
    end if
    m.run = m.run + 1
    m.scoreText = "In a row " + m.run.ToStr() + "   ·   Cards left " + m.deck.Count().ToStr()
    m.say.text = "Right!"
    m.noise.Push("right")
    if m.deck.Count() = 0 then
        m.over = true
        m.won = true
        m.overText = "The whole deck!  You're a wise old hen"
        return
    end if
    m.busy = true
    m.speed = 0.9
end sub

sub hlTick()
    m.speed = 0 : m.busy = false
    m.now = m.coming
    m.say.text = "Higher or lower?"
    m.deal()
end sub

' ==================== Barn Poker ====================
function pkNew() as Object
    return { title: "Barn Poker", start: pkStart, key: pkKey, tick: t48Tick, show: pkShow, deal: pkDeal, value: pkValue }
end function

sub pkStart()
    m.eggs = 100 : m.bet = 5
    gRect(m.canvas, 0, 126, 1920, 850, "0x2F5A2EE8")
    names = ["Royal flush", "Straight flush", "Four of a kind", "Full house", "Flush", "Straight", "Three of a kind", "Two pair", "Jacks or better"]
    m.pays = [250, 50, 25, 9, 6, 4, 3, 2, 1]
    m.names = names : m.lines = []
    for i = 0 to 8
        x = 96 + (i \ 3) * 590 : y = 150 + (i mod 3) * 54
        m.lines.Push(gText(m.canvas, x, y, 540, 50, names[i] + "  " + (m.pays[i] * m.bet).ToStr(), 32, "0xD6F5E0FF", "left"))
    end for
    m.nodes = [] : m.keep = [false, false, false, false, false] : m.tags = []
    for i = 0 to 4
        m.nodes.Push(gCard(m.canvas, 206 + i * 306, 380, 280, 400, m.cards, "back"))
        m.tags.Push(gText(m.canvas, 206 + i * 306, 328, 280, 48, "KEEP", 34, "0xF2C94CFF"))
    end for
    m.frame = gFrame(m.canvas, 296, 416, 8, "0xF2C94CFF")
    m.btn = gTile(m.canvas, 760, 850, 400, 96, "0x1C2A3AFF")
    m.btnText = gText(m.canvas, 760, 850, 400, 96, "Draw", 42, "0xFFFFFFFF")
    m.say = gText(m.canvas, 1180, 850, 640, 96, "", 40, "0xF2C94CFF", "right")
    m.cx = 0 : m.cy = 0
    m.deal()
end sub

sub pkDeal()
    m.deck = cdDeck()
    m.hand = []
    for i = 0 to 4
        m.hand.Push(m.deck.Pop())
        m.keep[i] = false
    end for
    m.eggs = m.eggs - m.bet
    m.drawing = true
    m.cx = 0
    m.say.text = ""
    m.show()
end sub

sub pkShow()
    for i = 0 to 4
        m.nodes[i].uri = m.cards + m.hand[i] + ".png"
        m.tags[i].visible = m.keep[i]
    end for
    onBtn = (m.cx = 5)
    m.frame.visible = not onBtn
    if not onBtn then m.frame.translation = [198 + m.cx * 306, 372]
    c = "0x1C2A3AFF" : t = "0xFFFFFFFF"
    if onBtn then
        c = "0xF2C94CFF" : t = "0x14181FFF"
    end if
    m.btn.blendColor = c : m.btnText.color = t
    if m.drawing then m.btnText.text = "Draw" else m.btnText.text = "Deal"
    best = m.value()
    for i = 0 to 8
        c = "0xD6F5E0FF"
        if i = best then c = "0xF2C94CFF"
        m.lines[i].color = c
    end for
    m.scoreText = "Eggs " + m.eggs.ToStr() + "   ·   Bet " + m.bet.ToStr()
end sub

' Which line of the pay table is this hand? -1 = nothing
function pkValue() as Integer
    counts = gFill(15, 0) : flush = true
    low = 99 : high = 0
    for each c in m.hand
        r = cdRank(c)
        if r = 1 then r = 14
        counts[r] = counts[r] + 1
        if r < low then low = r
        if r > high then high = r
        if cdSuit(c) <> cdSuit(m.hand[0]) then flush = false
    end for
    pairs = 0 : trips = 0 : quads = 0 : faces = 0 : kinds = 0
    for r = 2 to 14
        if counts[r] > 0 then kinds = kinds + 1
        if counts[r] = 2 then
            pairs = pairs + 1
            if r > 10 then faces = faces + 1
        end if
        if counts[r] = 3 then trips = trips + 1
        if counts[r] = 4 then quads = quads + 1
    end for
    straight = (kinds = 5 and high - low = 4)
    if kinds = 5 and counts[14] = 1 and counts[2] = 1 and counts[3] = 1 and counts[4] = 1 and counts[5] = 1 then straight = true
    if straight and flush and low = 10 then return 0
    if straight and flush then return 1
    if quads = 1 then return 2
    if trips = 1 and pairs = 1 then return 3
    if flush then return 4
    if straight then return 5
    if trips = 1 then return 6
    if pairs = 2 then return 7
    if faces = 1 then return 8
    return -1
end function

sub pkKey(k as String)
    if k = "OK" then
        if not m.drawing then
            if m.eggs < m.bet then
                m.over = true
                m.overText = "Out of eggs"
                return
            end if
            m.deal()
            m.noise.Push("shuffle")
            return
        end if
        if m.cx < 5 then
            m.keep[m.cx] = not m.keep[m.cx]
            m.noise.Push("flip")
            m.show()
            return
        end if
        for i = 0 to 4
            if not m.keep[i] then m.hand[i] = m.deck.Pop()
        end for
        m.drawing = false
        v = m.value()
        m.say.text = "Nothing this time"
        if v >= 0 then m.noise.Push("right") else m.noise.Push("flip")
        if v >= 0 then
            m.eggs = m.eggs + m.pays[v] * m.bet
            m.say.text = m.names[v] + "!  +" + (m.pays[v] * m.bet).ToStr()
        end if
        m.show()
    else if m.drawing then
        if k = "left" and m.cx > 0 then m.cx = m.cx - 1
        if k = "right" and m.cx < 5 then m.cx = m.cx + 1
        if k = "down" then m.cx = 5
        if k = "up" and m.cx = 5 then m.cx = 2
        m.show()
    end if
end sub

' ==================== Haystack Solitaire (Klondike, one card at a time) ====================
function slNew() as Object
    return { title: "Haystack Solitaire", start: slStart, key: slKey, tick: t48Tick, paint: slPaint, deal: slDeal, take: slTake, fits: slFits, move: slMove, auto: slAuto, here: slHere, clean: slClean }
end function

sub slStart()
    m.cw = 150 : m.ch = 214
    m.x0 = 250 : m.step = 212
    for i = 0 to 6
        if i <> 2 then gTile(m.canvas, m.x0 + i * m.step, 126, m.cw, m.ch, "0x33402AC0")
        gTile(m.canvas, m.x0 + i * m.step, 360, m.cw, m.ch, "0x33402A80")
    end for
    for i = 0 to 3
        gPic(m.canvas, m.x0 + (i + 3) * m.step + 45, 126 + 70, 60, 70, "suit-" + i.ToStr(), "0x5C6E4AFF")
    end for
    m.pile = m.canvas.createChild("Group")
    m.nodes = {} : m.shown = {}
    d = cdDeck()
    for each c in d
        m.nodes[c] = gCard(m.pile, m.x0, 126, m.cw, m.ch, m.cards, "back")
        m.shown[c] = "back"
    end for
    m.tab = [] : m.down = []          ' cards in each column, and how many of them are face down
    for i = 0 to 6
        col = []
        for j = 0 to i
            col.Push(d.Pop())
        end for
        m.tab.Push(col)
        m.down.Push(i)
    end for
    m.stock = d : m.waste = []
    m.home = [[], [], [], []]
    m.moves = 0
    m.frame = m.canvas.createChild("Group")
    m.top4 = gRect(m.frame, 0, 0, 10, 8, "0xF2C94CFF") : m.bot4 = gRect(m.frame, 0, 0, 10, 8, "0xF2C94CFF")
    m.lef4 = gRect(m.frame, 0, 0, 8, 10, "0xF2C94CFF") : m.rig4 = gRect(m.frame, 0, 0, 8, 10, "0xF2C94CFF")
    m.cx = 3 : m.cy = 1 : m.depth = 3 ' cy 0 = top row, 1 = columns; depth = which card of the column
    m.held1 = invalid                 ' what's picked up: { from: "waste" / "tab" / "home", col, at }
    m.paint()
end sub

' Distance between the cards of a column: smaller when it's long
function slGap(col as Object, down as Integer) as Object
    ups = col.Count() - down
    g = 40
    room = 610 - 214 - down * 16
    if ups > 1 and g * (ups - 1) > room then g = room \ (ups - 1)
    return [16, g]
end function

sub slPaint()
    order = []
    place = {}
    if m.stock.Count() > 0 then
        for each c in m.stock
            order.Push(c) : place[c] = [m.x0, 126, "back"]
        end for
    end if
    for each c in m.waste
        order.Push(c) : place[c] = [m.x0 + m.step, 126, c]
    end for
    for i = 0 to 3
        for each c in m.home[i]
            order.Push(c) : place[c] = [m.x0 + (i + 3) * m.step, 126, c]
        end for
    end for
    fx = m.x0 + m.cx * m.step : fy = 126 : fh = m.ch
    for i = 0 to 6
        col = m.tab[i] : g = slGap(col, m.down[i])
        y = 360
        for j = 0 to col.Count() - 1
            face = col[j]
            if j < m.down[i] then face = "back"
            order.Push(col[j]) : place[col[j]] = [m.x0 + i * m.step, y, face]
            if m.cy = 1 and i = m.cx and j = m.depth then
                fy = y
                fh = m.ch + (col.Count() - 1 - j) * g[1]
            end if
            if j < m.down[i] then y = y + g[0] else y = y + g[1]
        end for
        if m.cy = 1 and i = m.cx and col.Count() = 0 then fy = 360
    end for
    lifted = {}
    if m.held1 <> invalid then
        for each c in m.take(m.held1)
            lifted[c] = true
        end for
    end if
    for each c in order
        n = m.nodes[c] : p = place[c]
        m.pile.appendChild(n)          ' moves it to the top of the drawing order
        n.translation = [p[0], p[1]]
        if m.shown[c] <> p[2] then
            m.shown[c] = p[2]
            n.uri = m.cards + p[2] + ".png"
        end if
        tint = "0xFFFFFFFF"
        if lifted.DoesExist(c) then tint = "0xF2C94CFF"
        n.blendColor = tint
    end for
    m.frame.translation = [fx - 8, fy - 8]
    m.top4.width = m.cw + 16 : m.bot4.width = m.cw + 16 : m.bot4.translation = [0, fh + 8]
    m.lef4.height = fh + 16 : m.rig4.height = fh + 16 : m.rig4.translation = [m.cw + 8, 0]
    n = 0
    for i = 0 to 3
        n = n + m.home[i].Count()
    end for
    m.scoreText = "Home " + n.ToStr() + " of 52   ·   Moves " + m.moves.ToStr()
    if n = 52 then
        m.over = true
        m.won = true
        m.overText = "All home in " + m.moves.ToStr() + " moves!"
    end if
end sub

sub slDeal()
    m.noise.Push("flip")
    if m.stock.Count() > 0 then
        m.waste.Push(m.stock.Pop())
    else
        while m.waste.Count() > 0
            m.stock.Push(m.waste.Pop())
        end while
    end if
    m.moves = m.moves + 1
    m.held1 = invalid
end sub

' What the cursor is on: { from, col, at } or invalid (an empty place)
function slHere() as Dynamic
    if m.cy = 0 then
        if m.cx = 1 and m.waste.Count() > 0 then return { from: "waste", col: 0, at: m.waste.Count() - 1 }
        if m.cx > 2 and m.home[m.cx - 3].Count() > 0 then return { from: "home", col: m.cx - 3, at: m.home[m.cx - 3].Count() - 1 }
        return invalid
    end if
    if m.tab[m.cx].Count() = 0 then return invalid
    return { from: "tab", col: m.cx, at: m.depth }
end function

' The cards of a pick-up, bottom one first
function slTake(h as Object) as Object
    if h.from = "waste" then return [m.waste[h.at]]
    if h.from = "home" then return [m.home[h.col][h.at]]
    out = []
    for j = h.at to m.tab[h.col].Count() - 1
        out.Push(m.tab[h.col][j])
    end for
    return out
end function

' May these cards go to column "col" (to = "tab") or to the home pile "col" (to = "home")?
function slFits(cards as Object, dest as String, col as Integer) as Boolean
    c = cards[0]
    if dest = "home" then
        if cards.Count() > 1 or cdSuit(c) <> Mid("SHDC", col + 1, 1) then return false
        return cdRank(c) = m.home[col].Count() + 1
    end if
    n = m.tab[col].Count()
    if n = 0 then return cdRank(c) = 13
    t = m.tab[col][n - 1]
    return cdRed(t) <> cdRed(c) and cdRank(t) = cdRank(c) + 1
end function

sub slMove(h as Object, dest as String, col as Integer)
    m.noise.Push("flip")
    cards = m.take(h)
    if h.from = "waste" then m.waste.Pop()
    if h.from = "home" then m.home[h.col].Pop()
    if h.from = "tab" then
        for each c in cards
            m.tab[h.col].Pop()
        end for
        n = m.tab[h.col].Count()
        if m.down[h.col] >= n and n > 0 then m.down[h.col] = n - 1     ' turn the next card up
    end if
    for each c in cards
        if dest = "home" then m.home[col].Push(c) else m.tab[col].Push(c)
    end for
    m.moves = m.moves + 1
    m.held1 = invalid
end sub

' Sends a pick-up to the first place it fits: home first, then a column
function slAuto(h as Object) as Boolean
    cards = m.take(h)
    if h.from <> "home" then
        for i = 0 to 3
            if m.fits(cards, "home", i) then
                m.move(h, "home", i)
                return true
            end if
        end for
    end if
    for i = 0 to 6
        if not (h.from = "tab" and h.col = i) and m.fits(cards, "tab", i) then
            if not (m.tab[i].Count() = 0 and h.from = "tab" and h.at = 0) then
                m.move(h, "tab", i)
                return true
            end if
        end if
    end for
    return false
end function

' Keeps the cursor on a real card
sub slClean()
    if m.cy = 1 then
        n = m.tab[m.cx].Count()
        if m.depth > n - 1 then m.depth = n - 1
        if m.depth < m.down[m.cx] then m.depth = m.down[m.cx]
        if n = 0 then m.depth = 0
    end if
end sub

sub slKey(k as String)
    if k = "fastforward" or k = "options" then
        m.deal()
    else if k = "OK" then
        if m.cy = 0 and m.cx = 0 then
            m.deal()
        else if m.held1 = invalid then
            m.held1 = m.here()
        else
            h = m.here()
            same = (h <> invalid and h.from = m.held1.from and h.col = m.held1.col)
            if same then
                if h.at <> m.held1.at then
                    m.held1 = h                      ' another card of the same column
                else if not m.auto(m.held1) then
                    m.held1 = invalid
                end if
            else
                dest = "tab" : col = m.cx
                if m.cy = 0 then
                    dest = "home" : col = m.cx - 3
                end if
                if col >= 0 and m.fits(m.take(m.held1), dest, col) then
                    m.move(m.held1, dest, col)
                    if m.cy = 1 then m.depth = 99
                else
                    m.held1 = h
                end if
            end if
        end if
    else if k = "left" or k = "right" then
        d = 1
        if k = "left" then d = -1
        m.cx = (m.cx + d + 7) mod 7
        if m.cy = 0 and m.cx = 2 then m.cx = m.cx + d
        m.depth = 99
    else if k = "up" then
        if m.cy = 1 then
            if m.tab[m.cx].Count() > 0 and m.depth > m.down[m.cx] then
                m.depth = m.depth - 1
            else
                m.cy = 0
                if m.cx = 2 then m.cx = 1
            end if
        end if
    else if k = "down" then
        if m.cy = 0 then
            m.cy = 1 : m.depth = m.down[m.cx]
            if m.held1 <> invalid then m.depth = 99
        else
            m.depth = m.depth + 1
        end if
    end if
    m.clean()
    m.paint()
end sub

' ==================== Choose the deck (one choice for every card game, kept on the hub) ====================
function dkNew() as Object
    return { title: "Choose the deck", online: true, start: dkStart, key: dkKey, tick: t48Tick, data: dkData, paint: dkPaint }
end function

sub dkStart()
    m.say = gText(m.canvas, 96, 126, 1728, 60, "Asking the hub...", 36, "0xF3DDB3FF")
    m.group = m.canvas.createChild("Group")
    m.decks = [] : m.sel = 0 : m.using = "" : m.tiles = []
    m.ask = { cmd: "join", args: {} }
end sub

sub dkData(d as Object)
    if d.error <> invalid then
        m.say.text = "The hub didn't answer: " + d.error
        return
    end if
    m.using = d.deck
    if m.decks.Count() = 0 then
        m.decks = d.decks
        for i = 0 to m.decks.Count() - 1
            k = m.decks[i]
            if k.id = m.using then m.sel = i
            x = 96 + i * 440
            m.tiles.Push(gTile(m.group, x, 210, 408, 730, "0x4A3524FF"))
            gText(m.group, x, 224, 408, 56, k.name, 38, "0xFFFFFFFF")
            gCard(m.group, x + 26, 296, 168, 240, d.base + k.id + "/", "KH")
            gCard(m.group, x + 214, 296, 168, 240, d.base + k.id + "/", "7S")
            gCard(m.group, x + 26, 556, 168, 240, d.base + k.id + "/", "AD")
            gCard(m.group, x + 214, 556, 168, 240, d.base + k.id + "/", "back")
            t = gText(m.group, x + 20, 806, 368, 120, k.about, 26, "0xF3DDB3FF")
            t.wrap = true
        end for
    end if
    m.paint()
end sub

sub dkPaint()
    for i = 0 to m.tiles.Count() - 1
        c = "0x4A3524FF"
        if m.decks[i].id = m.using then
            c = "0x2F6B3CFF"
            m.say.text = "Playing with: " + m.decks[i].name
        end if
        if i = m.sel then c = "0xB5322AFF"
        if i = m.sel and m.decks[i].id = m.using then c = "0x3FA050FF"
        m.tiles[i].blendColor = c
    end for
end sub

sub dkKey(k as String)
    n = m.decks.Count()
    if n = 0 then return
    if k = "OK" then m.ask = { cmd: "act", args: { choice: m.decks[m.sel].id, key: "" } }
    if k = "left" and m.sel > 0 then m.sel = m.sel - 1
    if k = "right" and m.sel < n - 1 then m.sel = m.sel + 1
    m.paint()
end sub

' ==================== Card table on the hub (Crazy Goats) ====================
' View: { status, table: ["7H"], stock, players: [{name, pic, count, points, turn, you}], hand: ["AS", ...],
'   play: [indexes you may play], choices: [{id, label}], key, log, base (address of the decks) }
function tbNew(title as String) as Object
    return { title: title, online: true, start: tbStart, key: tbKey, tick: stTick, data: tbData, seats: tbSeats, hold: tbHold, focus: tbFocus }
end function

sub tbStart()
    gRect(m.canvas, 0, 126, 1920, 850, "0x2F5A2EE8")
    m.status = gText(m.canvas, 96, 130, 1728, 50, "Connecting to the hub...", 34, "0xF2C94CFF")
    m.people = m.canvas.createChild("Group")
    m.mid = m.canvas.createChild("Group")
    m.log = gText(m.canvas, 1120, 340, 704, 240, "", 28, "0xD6F5E0FF", "left")
    m.log.wrap = true
    m.fan = m.canvas.createChild("Group")
    m.opts = m.canvas.createChild("Group")
    m.sel = 0 : m.shownKey = "" : m.sidePic = "" : m.midPic = "" : m.handPic = ""
    m.hand = [] : m.play = [] : m.choices = [] : m.cardNodes = [] : m.tiles = [] : m.sent = false
    m.speed = 0.8
    m.ask = { cmd: "join", args: {} }
end sub

sub tbData(d as Object)
    if d.error <> invalid then
        m.status.text = "The hub didn't answer: " + d.error
        return
    end if
    m.sent = false
    m.status.text = d.status
    m.log.text = d.log
    m.seats(d.players)
    pic = FormatJson(d.table) + d.stock.ToStr()
    if pic <> m.midPic then
        m.midPic = pic
        m.noise.Push("flip")
        m.mid.removeChildrenIndex(m.mid.getChildCount(), 0)
        if d.stock > 0 then
            gCard(m.mid, 640, 330, 168, 240, m.cards, "back")
            gText(m.mid, 640, 572, 168, 36, d.stock.ToStr(), 26, "0xD6F5E0FF")
        end if
        if d.table.Count() > 0 then gCard(m.mid, 850, 330, 168, 240, m.cards, d.table[0])
    end if
    if d.key <> m.shownKey then
        m.shownKey = d.key
        m.hand = d.hand : m.play = d.play : m.choices = d.choices
        m.hold()
    end if
end sub

sub tbSeats(list as Object)
    pic = FormatJson(list)
    if pic = m.sidePic then return
    m.sidePic = pic
    m.people.removeChildrenIndex(m.people.getChildCount(), 0)
    w = 420
    x = (1920 - list.Count() * (w + 12)) \ 2
    for each p in list
        c = "0x4A3524FF"
        if p.turn = true then c = "0xB5322AFF"
        gTile(m.people, x, 196, w, 104, c)
        gPic(m.people, x + 14, 206, 92, 84, p.pic, "0xFFFFFFFF")
        gText(m.people, x + 118, 204, w - 130, 44, p.name, 30, "0xFFFFFFFF", "left")
        gText(m.people, x + 118, 250, w - 130, 40, p.count.ToStr() + " cards   ·   " + p.points.ToStr() + " points", 24, "0xF3DDB3FF", "left")
        x = x + w + 12
    end for
end sub

sub tbHold()
    m.fan.removeChildrenIndex(m.fan.getChildCount(), 0)
    m.opts.removeChildrenIndex(m.opts.getChildCount(), 0)
    m.cardNodes = [] : m.tiles = []
    n = m.hand.Count()
    gap = 176
    if n * gap > 1500 then gap = 1500 \ n
    x = (1920 - (gap * (n - 1) + 168)) \ 2
    y = 720
    if m.choices.Count() = 0 then y = 690
    m.fanY = y
    for i = 0 to n - 1
        m.cardNodes.Push(gCard(m.fan, x + i * gap, y, 168, 240, m.cards, m.hand[i]))
    end for
    k = m.choices.Count()
    w = 400
    x = (1920 - k * (w + 20)) \ 2
    for i = 0 to k - 1
        m.tiles.Push(gTile(m.opts, x + i * (w + 20), 612, w, 70, "0x6B4A2FFF"))
        gText(m.opts, x + i * (w + 20), 612, w, 70, m.choices[i].label, 30, "0xFFFFFFFF")
    end for
    ' start on a card that can be played, else on the first choice
    m.sel = n
    if m.play.Count() > 0 then m.sel = m.play[0]
    if k = 0 and m.play.Count() = 0 then m.sel = 0
    m.focus()
end sub

' Items are the cards, then the choices
sub tbFocus()
    can = {}
    for each i in m.play
        can[i.ToStr()] = true
    end for
    for i = 0 to m.cardNodes.Count() - 1
        nd = m.cardNodes[i]
        y = m.fanY
        if i = m.sel then y = y - 34
        nd.translation = [nd.translation[0], y]
        tint = "0xFFFFFFFF"
        if m.play.Count() > 0 and not can.DoesExist(i.ToStr()) then tint = "0x8C8C8CFF"
        if i = m.sel and can.DoesExist(i.ToStr()) then tint = "0xFFF0B0FF"
        nd.blendColor = tint
    end for
    for i = 0 to m.tiles.Count() - 1
        c = "0x6B4A2FFF"
        if i + m.cardNodes.Count() = m.sel then c = "0xB5322AFF"
        m.tiles[i].blendColor = c
    end for
end sub

sub tbKey(k as String)
    n = m.cardNodes.Count() : t = m.tiles.Count()
    if n + t = 0 then return
    if k = "OK" then
        if m.sent then return
        what = ""
        if m.sel < n then
            for each i in m.play
                if i = m.sel then what = "card" + i.ToStr()
            end for
        else if m.sel < n + t then
            what = m.choices[m.sel - n].id
        end if
        if what = "" then return
        m.sent = true
        m.ask = { cmd: "act", args: { choice: what, key: m.shownKey } }
        return
    end if
    if m.sel < n then
        if k = "left" and m.sel > 0 then m.sel = m.sel - 1
        if k = "right" and m.sel < n - 1 then m.sel = m.sel + 1
        if k = "up" and t > 0 then m.sel = n
    else
        if k = "left" and m.sel > n then m.sel = m.sel - 1
        if k = "right" and m.sel < n + t - 1 then m.sel = m.sel + 1
        if k = "down" and n > 0 then
            m.sel = n \ 2
            if m.play.Count() > 0 then m.sel = m.play[0]
        end if
    end if
    m.focus()
end sub
