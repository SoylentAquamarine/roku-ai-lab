sub init()
    m.themes = {
        day:   { bg: "0x0E1621FF", text: "0xFFFFFFFF", soft: "0x9AD0FFFF", dim: "0x667788FF", card: "0x1C2A3AFF",
                 tile: "0x1B2A3EFF", card2: "0x23395AFF", focus: "0x2D4E78FF", ring: "0x7CC0FFFF", rule: "0x4A9EFFB0" },
        night: { bg: "0x000000FF", text: "0xB0453AFF", soft: "0x8A3A30FF", dim: "0x4A2420FF", card: "0x140808FF",
                 tile: "0x140808FF", card2: "0x2A0C0AFF", focus: "0x341210FF", ring: "0xB0453AFF", rule: "0x8A3A30A0" }
    }
    m.stateColors = { ok: "0x3FB950FF", warn: "0xD29922FF", bad: "0xF85149FF" }
    ' Inside the app this screen is a Group. Every mode puts focus on an invisible focusable node, so remote keys
    ' bubble up to onKeyEvent here; on the dashboard the arrows move a highlight around the tile grid.
    m.keys = m.top.findNode("keyCatcher")
    m.focusTimer = m.top.findNode("focusTimer")
    m.focusTimer.observeField("fire", "refocusButtons")
    m.deck = "barnyard"   ' the deck every card game uses (chosen under Games > Cards, kept on the hub)
    m.debug = false       ' turned on from the hub's setup page (config "debug"); sends a log line per step
    m.dbgTasks = []
    m.theme = "day"
    m.tiles = []          ' [{id, label, detail, accent}] in grid order
    m.tileNodes = []
    m.focus = 0           ' index of the highlighted tile
    m.cols = 4
    m.focusStack = []     ' highlighted tile on each screen in the menu history
    m.zone = "grid"       ' "grid" (the tiles) or "strip" (the status shelf above them)
    m.stripItems = []
    m.stripNodes = []
    m.stripFocus = 0
    m.ctlItems = []       ' the controls bar on the right: commands like Day / Night mode
    m.ctlNodes = []
    m.ctlFocus = 0
    m.bodyW = 1728        ' width of the shelf and tiles (narrower when the controls bar is showing)
    m.refreshTimer = m.top.findNode("refreshTimer")
    m.refreshTimer.observeField("fire", "fetchScreen")
    m.clockTimer = m.top.findNode("clockTimer")
    m.clockTimer.observeField("fire", "updateClock")
    m.clockTimer.control = "start"
    m.mode = "dashboard"
    m.previewGroup = m.top.findNode("preview")
    m.pagePoster = m.top.findNode("page")
    m.previewInfo = m.top.findNode("previewInfo")
    m.previewInfo.color = "0xFFFFFFFF"
    m.previewTimer = m.top.findNode("previewTimer")
    m.previewTimer.observeField("fire", "pollPreview")
    m.detailGroup = m.top.findNode("detail")
    m.detailTimer = m.top.findNode("detailTimer")
    m.detailTimer.observeField("fire", "fetchDetail")
    m.stack = []          ' menu history: Back returns to the previous screen
    m.current = ""
    m.bookmarks = []
    initBrowser()
    initGames()
    initDoom()
    applyTheme()
    updateClock()
    setText("title", "Roku AI Hub")
    setText("status", "Starting...")
end sub

sub onSettings()
    if m.top.server = "" then
        setText("status", "No home server set yet. From a computer: POST http://ROKU_IP:8060/launch/dev?server=http://SERVER:8090&screen=living-room")
        return
    end if
    m.current = m.top.screenName
    m.stack = []
    m.focusStack = []
    m.focus = 0 : m.stripFocus = 0 : m.zone = "grid"
    m.keys.setFocus(true)
    fetchScreen()
    m.refreshTimer.control = "start"
end sub

sub fetchScreen()
    if m.top.server = invalid or m.top.server = "" then return
    m.fetch = newNode("HubHttpTask")
    if m.current = "" then m.current = m.top.screenName
    m.fetch.url = m.top.server + "/roku/" + m.current + ".json"
    m.fetch.fallbackUrl = m.top.server + "/roku/default.json"
    m.fetch.observeField("result", "onScreen")
    m.fetch.control = "run"
end sub

sub onScreen()
    r = m.fetch.result
    if r = invalid then return
    if not r.ok then
        setText("status", "Can't load the screen from " + m.top.server + ": " + r.error + ". Retrying.")
        return
    end if
    render(r.data)
end sub

sub render(d as Object)
    if d.theme <> invalid and m.themes[d.theme] <> invalid and d.theme <> m.theme then
        m.theme = d.theme
        applyTheme()
    end if
    title = s(d.title)
    if s(d.room) <> "" then title = title + "  ·  " + s(d.room)
    setText("title", title)
    if d.weather <> invalid then
        now = s(d.weather.now)
        if s(d.weather.place) <> "" then now = now + "  ·  " + s(d.weather.place)
        setText("wxNow", now)
        setText("wxDetail", s(d.weather.detail))
    end if
    if d.bookmarks <> invalid then m.bookmarks = d.bookmarks
    m.debug = (d.debug = true)
    if s(d.deck) <> "" then m.deck = s(d.deck)
    setText("message", firstLine(s(d.message)))
    setText("lastAction", s(d.last_action))
    layout(d.cards, d.buttons, d.controls)
    if d.refresh_seconds <> invalid and d.refresh_seconds >= 5 then m.refreshTimer.duration = d.refresh_seconds
    setText("status", "Updated " + s(d.updated) + "  ·  " + m.top.server + "  ·  screen: " + m.current)
end sub

' Splits the screen's cards and buttons into a read-only status strip and a grid of tiles you can press.
' A card with an "id" becomes a tile: merged into the button with the same id (the tile shows the card's value
' and its green / yellow / red bar), or a tile of its own if no button has that id.
sub layout(cards as Dynamic, buttons as Dynamic, controls as Dynamic)
    if cards = invalid then cards = []
    if buttons = invalid then buttons = []
    byId = {}
    strip = []
    loose = []
    for each c in cards
        id = s(c.id)
        if id = "" then
            strip.Push(c)
        else
            byId[id] = c
            loose.Push(c)
        end if
    end for
    tiles = []
    used = {}
    for each b in buttons
        id = s(b.id)
        t = { id: id, label: s(b.label), detail: s(b.detail), accent: colorOf(s(b.color)), pics: b.pics, tint: s(b.tint) }
        c = byId[id]
        if c <> invalid then
            used[id] = true
            if t.detail = "" then t.detail = s(c.value)
            if t.accent = "" then t.accent = colorOf(s(c.state))
        end if
        if t.detail = "" then t.detail = hintFor(id)
        tiles.Push(t)
    end for
    ' cards that no button claims stay in the status shelf (and are pressable when they have an id)
    shelf = []
    for each c in cards
        if s(c.id) = "" or not used.DoesExist(s(c.id)) then shelf.Push(c)
    end for
    if controls = invalid then controls = []
    m.bodyW = 1728
    if controls.Count() > 0 then m.bodyW = 1384
    drawControls(controls)
    drawStrip(shelf)
    y0 = 232
    if shelf.Count() > 0 then y0 = 400
    m.top.findNode("tiles").translation = [96, y0]
    drawTiles(tiles, 930 - y0)
    if m.stripFocus > m.stripItems.Count() - 1 then m.stripFocus = m.stripItems.Count() - 1
    if m.stripFocus < 0 then m.stripFocus = 0
    if m.ctlFocus > m.ctlItems.Count() - 1 then m.ctlFocus = m.ctlItems.Count() - 1
    if m.ctlFocus < 0 then m.ctlFocus = 0
    if m.zone = "controls" and m.ctlItems.Count() = 0 then m.zone = "grid"
    if m.zone = "strip" and m.stripItems.Count() = 0 then m.zone = "grid"
    if m.zone = "grid" and m.tiles.Count() = 0 and m.stripItems.Count() > 0 then m.zone = "strip"
    paintFocus()
    if m.mode = "dashboard" then m.keys.setFocus(true)
end sub

' The controls bar: commands (not places to go) in a column on the right, under the header, e.g. Day mode,
' Night mode, VM mode. The same on every screen. Right from the tiles reaches it; Left goes back.
' JSON "controls": [{id, label, detail, color, active}] - "active" marks the one that's on now.
sub drawControls(items as Object)
    g = m.top.findNode("controls")
    g.removeChildrenIndex(g.getChildCount(), 0)
    m.ctlItems = []
    m.ctlNodes = []
    if items.Count() = 0 then return
    t = m.themes[m.theme]
    w = 312 : h = 104 : gap = 18
    head = g.createChild("Label")
    head.text = "CONTROLS" : head.color = t.dim : head.font = font("font:BoldSystemFontFile", 20)
    head.translation = [4, 0]
    for i = 0 to items.Count() - 1
        it = items[i]
        cell = g.createChild("Group")
        cell.translation = [0, 40 + i * (h + gap)]
        cell.scaleRotateCenter = [w / 2, h / 2]
        ring = glowNode(cell, w, h, t)
        base = t.card
        isActive = (s(it.active) = "true")
        if isActive then base = t.card2
        panel = panelNode(cell, w, h, base)
        accent = colorOf(s(it.color))
        if isActive and accent = "" then accent = m.stateColors.ok
        if accent <> "" then
            dot = cell.createChild("Rectangle")
            dot.translation = [24, 18] : dot.width = 36 : dot.height = 5 : dot.color = accent
        end if
        lbl = cell.createChild("Label")
        lbl.translation = [24, 30] : lbl.width = w - 48
        lbl.text = s(it.label) : lbl.color = t.text : lbl.font = font("font:BoldSystemFontFile", 28)
        sub1 = cell.createChild("Label")
        sub1.translation = [24, 66] : sub1.width = w - 48
        sub1.text = s(it.detail) : sub1.color = t.soft : sub1.font = font("font:SystemFontFile", 20)
        m.ctlItems.Push({ id: s(it.id), label: s(it.label) })
        m.ctlNodes.Push({ cell: cell, ring: ring, panel: panel, base: base })
    end for
end sub

' The status shelf: up to six small cards in one row under the header. Up from the top row of tiles reaches it;
' OK on a card opens what its "id" points to (e.g. Websites -> the websites page).
sub drawStrip(cards as Object)
    g = m.top.findNode("strip")
    g.removeChildrenIndex(g.getChildCount(), 0)
    m.stripItems = []
    m.stripNodes = []
    n = cards.Count()
    if n = 0 then return
    if n > 6 then n = 6
    t = m.themes[m.theme]
    gap = 20 : h = 128
    w = Int((m.bodyW - gap * (n - 1)) / n)
    for i = 0 to n - 1
        c = cards[i]
        cell = g.createChild("Group")
        cell.translation = [i * (w + gap), 0]
        cell.scaleRotateCenter = [w / 2, h / 2]
        ring = glowNode(cell, w, h, t)
        panel = panelNode(cell, w, h, t.card)
        bar = cell.createChild("Rectangle")
        bar.translation = [22, 16] : bar.width = 36 : bar.height = 5
        accent = colorOf(s(c.state))
        if accent = "" then accent = t.dim
        bar.color = accent
        lbl = cell.createChild("Label")
        lbl.translation = [22, 30] : lbl.width = w - 44
        lbl.text = UCase(s(c.label)) : lbl.color = t.soft : lbl.font = font("font:SystemFontFile", 20)
        v = cell.createChild("Label")
        v.translation = [22, 58] : v.width = w - 44 : v.height = 64
        v.wrap = true : v.maxLines = 2
        v.text = s(c.value) : v.color = t.text : v.font = font("font:BoldSystemFontFile", 24)
        m.stripItems.Push({ id: s(c.id), label: s(c.label) })
        m.stripNodes.Push({ cell: cell, ring: ring, panel: panel, base: t.card })
    end for
end sub

' Big tiles in a grid, four across (three when there are few). Rows shrink to fit the space.
sub drawTiles(tiles as Object, avail as Integer)
    g = m.top.findNode("tiles")
    g.removeChildrenIndex(g.getChildCount(), 0)
    m.tiles = tiles
    m.tileNodes = []
    n = tiles.Count()
    if n = 0 then return
    t = m.themes[m.theme]
    m.cols = 4
    if n <= 6 then m.cols = 3
    pictures = 0
    for each tile in tiles
        if tile.pics <> invalid then pictures = pictures + 1
    end for
    if pictures = n and n <= 9 then m.cols = 3      ' picture tiles need more room
    gap = 24
    rows = Int((n + m.cols - 1) / m.cols)
    w = Int((m.bodyW - gap * (m.cols - 1)) / m.cols)
    h = Int((avail - gap * (rows - 1)) / rows)
    if h > 190 then h = 190
    if h < 96 then h = 96
    for i = 0 to n - 1
        tile = tiles[i]
        cell = g.createChild("Group")
        cell.translation = [(i mod m.cols) * (w + gap), Int(i / m.cols) * (h + gap)]
        cell.scaleRotateCenter = [w / 2, h / 2]
        ring = glowNode(cell, w, h, t)
        face = t.tile : hot = t.focus
        if tile.tint <> "" and m.theme <> "night" then
            face = tile.tint : hot = tile.tint
        end if
        panel = panelNode(cell, w, h, face)
        textW = w - 64
        if tile.pics <> invalid and tile.pics.Count() > 0 then textW = w - 64 - tilePics(cell, tile.pics, w, h)
        if tile.accent <> "" then
            bar = cell.createChild("Rectangle")
            bar.translation = [32, 20] : bar.width = 44 : bar.height = 6 : bar.color = tile.accent
        end if
        lbl = cell.createChild("Label")
        lbl.width = textW : lbl.color = t.text
        lbl.font = font("font:BoldSystemFontFile", 34)
        if textW < w - 64 then
            ' a picture tile: the name on up to two lines, the detail at the bottom
            lbl.font = font("font:BoldSystemFontFile", 31)
            lbl.translation = [28, 14] : lbl.height = h - 66 : lbl.vertAlign = "center"
            lbl.wrap = true : lbl.maxLines = 2
            det = cell.createChild("Label")
            det.translation = [28, h - 50] : det.width = textW + 20
            det.text = tile.detail : det.color = "0xF7E9C8FF" : det.font = font("font:SystemFontFile", 24)
            if m.theme = "night" then det.color = t.soft
        else if tile.detail <> "" and h < 140 and Len(tile.detail) < 26 then
            ' a short tile: name and detail on one line each
            lbl.font = font("font:BoldSystemFontFile", 27)
            lbl.translation = [24, Int(h / 2) - 38] : lbl.width = w - 40
            det = cell.createChild("Label")
            det.translation = [24, Int(h / 2) + 4] : det.width = w - 40
            det.text = tile.detail : det.color = t.soft : det.font = font("font:SystemFontFile", 24)
        else if tile.detail = "" or h < 140 then
            lbl.translation = [32, 0] : lbl.height = h : lbl.vertAlign = "center"
            lbl.wrap = true : lbl.maxLines = 2
        else
            lbl.translation = [32, 38]
            det = cell.createChild("Label")
            det.translation = [32, 90] : det.width = w - 64 : det.height = h - 100
            det.wrap = true : det.maxLines = 2
            det.text = tile.detail : det.color = t.soft : det.font = font("font:SystemFontFile", 26)
        end if
        lbl.text = tile.label
        m.tileNodes.Push({ cell: cell, ring: ring, panel: panel, base: face, hot: hot })
    end for
    if m.focus >= n then m.focus = n - 1
    if m.focus < 0 then m.focus = 0
end sub

' The pictures on a tile, from the screens' images: a big one on the right and, if there's a second, a small one in
' front of it. Returns how much room they take.
function tilePics(cell as Object, pics as Object, w as Integer, h as Integer) as Integer
    big = h - 34
    if big > Int(w * 0.42) then big = Int(w * 0.42)
    places = [[w - big - 14, h - big - 14, big], [w - big - 44, h - Int(big * 0.52) - 10, Int(big * 0.52)]]
    for i = 0 to pics.Count() - 1
        if i < 2 then
            p = cell.createChild("Poster")
            p.uri = "libpkg:/images/" + pics[i] + ".png"
            p.loadDisplayMode = "scaleToFit"
            p.translation = [places[i][0], places[i][1]] : p.width = places[i][2] : p.height = places[i][2]
            if m.theme = "night" then p.opacity = 0.45
        end if
    end for
    if pics.Count() > 1 then return big + 6
    return big - 14
end function

' The highlighted item grows a little and gets a bright ring and a lighter face; the rest stay flat.
sub paintFocus()
    t = m.themes[m.theme]
    for i = 0 to m.tileNodes.Count() - 1
        markFocus(m.tileNodes[i], m.zone = "grid" and i = m.focus, t)
    end for
    for i = 0 to m.stripNodes.Count() - 1
        markFocus(m.stripNodes[i], m.zone = "strip" and i = m.stripFocus, t)
    end for
    for i = 0 to m.ctlNodes.Count() - 1
        markFocus(m.ctlNodes[i], m.zone = "controls" and i = m.ctlFocus, t)
    end for
end sub

'  A rounded tile face: tools/make_images.py draws tile.9.png white; blendColor tints it.
function panelNode(parent as Object, w as Integer, h as Integer, color as String) as Object
    p = parent.createChild("Poster")
    p.uri = "libpkg:/images/tile.9.png"
    p.width = w : p.height = h : p.blendColor = color
    return p
end function

' The soft halo behind the highlighted tile (16 px of glow on every side).
function glowNode(parent as Object, w as Integer, h as Integer, t as Object) as Object
    g = parent.createChild("Poster")
    g.uri = "libpkg:/images/glow.9.png"
    g.translation = [-16, -16] : g.width = w + 32 : g.height = h + 32
    g.blendColor = t.ring : g.visible = false
    return g
end function

sub markFocus(nd as Object, isOn as Boolean, t as Object)
    nd.ring.visible = isOn
    if isOn then
        nd.panel.blendColor = t.focus
        if nd.hot <> invalid then nd.panel.blendColor = nd.hot
        nd.cell.scale = [1.05, 1.05]
    else
        nd.panel.blendColor = nd.base
        nd.cell.scale = [1.0, 1.0]
    end if
end sub

' Arrow keys on the dashboard: around the tile grid, and up into the status shelf above it.
' Moving between the two keeps roughly the same left-right position.
function moveFocus(key as String) as Boolean
    sn = m.stripItems.Count()
    n = m.tiles.Count()
    cn = m.ctlItems.Count()
    if m.zone = "controls" then
        k = m.ctlFocus
        if key = "down" and k < cn - 1 then k = k + 1
        if key = "up" and k > 0 then k = k - 1
        m.ctlFocus = k
        if key = "left" then
            if n > 0 then
                m.zone = "grid"
                rows = Int((n - 1) / m.cols) + 1
                r = Int((k + 0.5) * rows / cn)
                if r > rows - 1 then r = rows - 1
                m.focus = r * m.cols + m.cols - 1
                if m.focus > n - 1 then m.focus = n - 1
            else if sn > 0 then
                m.zone = "strip" : m.stripFocus = sn - 1
            end if
        end if
        paintFocus()
        return true
    end if
    if m.zone = "strip" then
        j = m.stripFocus
        if key = "right" and j = sn - 1 and cn > 0 then
            m.zone = "controls" : m.ctlFocus = 0
            paintFocus()
            return true
        end if
        if key = "right" and j < sn - 1 then j = j + 1
        if key = "left" and j > 0 then j = j - 1
        if key = "down" and n > 0 then
            m.zone = "grid"
            m.focus = Int((j + 0.5) * m.cols / sn)
            if m.focus > n - 1 then m.focus = n - 1
        end if
        m.stripFocus = j
        paintFocus()
        return true
    end if
    if n = 0 then return true
    i = m.focus : c = m.cols
    if key = "right" then
        if (i mod c) < c - 1 and i + 1 < n then
            i = i + 1
        else if cn > 0 then
            m.zone = "controls"
            rows = Int((n - 1) / c) + 1
            m.ctlFocus = Int((Int(i / c) + 0.5) * cn / rows)
            if m.ctlFocus > cn - 1 then m.ctlFocus = cn - 1
        end if
    else if key = "left" then
        if (i mod c) > 0 then i = i - 1
    else if key = "down" then
        if i + c < n then
            i = i + c
        else if Int(i / c) < Int((n - 1) / c) then
            i = n - 1
        end if
    else if key = "up" then
        if i - c >= 0 then
            i = i - c
        else if sn > 0 then
            m.zone = "strip"
            m.stripFocus = Int(((i mod c) + 0.5) * sn / c)
            if m.stripFocus > sn - 1 then m.stripFocus = sn - 1
        end if
    end if
    m.focus = i
    paintFocus()
    return true
end function

function colorOf(c as String) as String
    if c = "" then return ""
    if m.stateColors[c] <> invalid then return m.stateColors[c]
    if Left(c, 2) = "0x" then return c
    return ""
end function

' A short line under a tile's name when the hub sends none: where the tile goes.
function hintFor(id as String) as String
    if Left(id, 8) = "browser:" then
        u = Mid(id, 9)
        if u = "" then return "Open the web browser"
        p = Instr(1, u, "://")
        if p > 0 then u = Mid(u, p + 3)
        if Right(u, 1) = "/" then u = Left(u, Len(u) - 1)
        return u
    end if
    if Left(id, 5) = "menu:" then return "Open  ›"
    if Left(id, 7) = "screen:" then return "Details  ›"
    if Left(id, 8) = "preview:" then return "Live preview"
    return ""
end function

function firstLine(x as String) as String
    p = Instr(1, x, Chr(10))
    if p > 0 then return Left(x, p - 1)
    return x
end function

sub refocusButtons()
    if m.mode = "dashboard" then m.keys.setFocus(true)
end sub

sub onButton()
    if m.zone = "controls" then
        if m.ctlFocus >= m.ctlItems.Count() then return
        item = m.ctlItems[m.ctlFocus]
    else if m.zone = "strip" then
        if m.stripFocus >= m.stripItems.Count() then return
        item = m.stripItems[m.stripFocus]
    else
        if m.focus < 0 or m.focus >= m.tiles.Count() then return
        item = m.tiles[m.focus]
    end if
    id = item.id
    if id = "" then return
    dbg("tile " + id + " on screen " + m.current)
    if Left(id, 8) = "preview:" then
        startPreview(Mid(id, 9))
        return
    end if
    if Left(id, 7) = "screen:" then
        startDetail(Mid(id, 8))
        return
    end if
    if Left(id, 5) = "menu:" then
        openMenu("menu-" + Mid(id, 6))
        return
    end if
    if id = "setup:" then
        m.top.requestSetup = true
        return
    end if
    if id = "doom:" then
        startDoom()
        return
    end if
    if Left(id, 5) = "game:" then
        startGame(Mid(id, 6))
        return
    end if
    if Left(id, 8) = "browser:" then
        startBrowser(Mid(id, 9))
        return
    end if
    setText("lastAction", "Sending " + item.label + "...")
    m.action = newNode("HubHttpTask")
    m.action.method = "POST"
    m.action.url = m.top.server + "/api/action/" + id
    m.action.observeField("result", "onActionDone")
    m.action.control = "run"
end sub

sub onActionDone()
    r = m.action.result
    if r <> invalid and not r.ok then setText("lastAction", "That didn't work: " + r.error)
    fetchScreen()
end sub

sub updateClock()
    dt = CreateObject("roDateTime")
    dt.ToLocalTime()
    hr = dt.GetHours() : ampm = "AM"
    if hr >= 12 then ampm = "PM"
    hr = hr mod 12
    if hr = 0 then hr = 12
    setText("clock", hr.ToStr() + ":" + Right("0" + dt.GetMinutes().ToStr(), 2) + " " + ampm)
    setText("date", dt.AsDateString("long-date"))
end sub

sub applyTheme()
    t = m.themes[m.theme]
    m.top.findNode("bg").color = t.bg
    for each id in ["clock", "wxNow", "title", "message"]
        m.top.findNode(id).color = t.text
    end for
    for each id in ["date", "wxDetail", "wxPlace", "lastAction"]
        m.top.findNode(id).color = t.soft
    end for
    m.top.findNode("status").color = t.dim
    m.top.findNode("rule").blendColor = t.rule
    m.top.findNode("bgArt").visible = (m.theme = "day")
    m.top.findNode("headerBand").visible = (m.theme = "day")
end sub

sub setText(id as String, text as String)
    n = m.top.findNode(id)
    if n <> invalid then n.text = text
end sub

function font(uri as String, size as Integer) as Object
    f = CreateObject("roSGNode", "Font")
    f.uri = uri : f.size = size
    return f
end function

function s(x as Dynamic) as String
    if x = invalid then return ""
    if GetInterface(x, "ifString") <> invalid then return x
    if GetInterface(x, "ifToStr") <> invalid then return x.ToStr()
    return FormatJson(x)
end function

' ---------- website preview (the Roku has no browser, so the hub sends screenshots) ----------

sub startPreview(site as String)
    m.mode = "preview"
    m.site = site
    m.pageIndex = 0
    m.pageCount = 0
    m.version = ""
    m.pagePoster.uri = ""
    m.previewGroup.visible = true
    m.keys.setFocus(true)
    m.previewInfo.text = "Loading " + site + "...  (taking a fresh screenshot)"
    m.capture = newNode("HubHttpTask")
    m.capture.method = "POST"
    m.capture.url = m.top.server + "/api/preview/" + site
    m.capture.observeField("result", "onPreviewIndex")
    m.capture.control = "run"
end sub

sub pollPreview()
    if m.mode <> "preview" then return
    m.poll = newNode("HubHttpTask")
    m.poll.url = m.top.server + "/preview/" + m.site + "/index.json"
    m.poll.observeField("result", "onPollIndex")
    m.poll.control = "run"
end sub

sub onPreviewIndex()
    applyIndex(m.capture.result)
    m.previewTimer.control = "start"
end sub

sub onPollIndex()
    applyIndex(m.poll.result)
end sub

sub applyIndex(r as Dynamic)
    if m.mode <> "preview" or r = invalid then return
    if not r.ok then
        m.previewInfo.text = m.site + ": " + r.error + "  ·  Back to return"
        return
    end if
    v = s(r.data.version)
    if v = m.version then return
    m.version = v
    m.pageCount = r.data.pages
    if m.pageIndex >= m.pageCount then m.pageIndex = m.pageCount - 1
    if m.pageIndex < 0 then m.pageIndex = 0
    showPage()
end sub

sub showPage()
    m.pagePoster.uri = m.top.server + "/preview/" + m.site + "/page-" + m.pageIndex.ToStr() + ".jpg?v=" + m.version
    info = m.site + "  ·  page " + (m.pageIndex + 1).ToStr() + " of " + m.pageCount.ToStr()
    info = info + "  ·  live, updates by itself  ·  Up/Down to scroll, Back to return"
    m.previewInfo.text = info
end sub

sub stopPreview()
    m.mode = "dashboard"
    m.previewTimer.control = "stop"
    m.previewGroup.visible = false
    m.pagePoster.uri = ""
    m.keys.setFocus(true)
end sub

' ---------- detail screens: a button with id "screen:<name>" opens /roku/<name>.json ----------
' JSON: { title, subtitle, updated, columns: [ { heading, state: ok|warn|bad, lines: [..] } ], footer }

sub startDetail(name as String)
    m.mode = "detail"
    m.detailName = name
    t = m.themes[m.theme]
    m.top.findNode("detailBg").color = t.bg
    for each id in ["detailTitle"]
        m.top.findNode(id).color = t.text
    end for
    for each id in ["detailSub", "detailFooter"]
        m.top.findNode(id).color = t.soft
    end for
    for each id in ["detailUpdated", "detailHint"]
        m.top.findNode(id).color = t.dim
    end for
    setText("detailTitle", "Loading...")
    setText("detailSub", "") : setText("detailUpdated", "") : setText("detailFooter", "")
    g = m.top.findNode("detailCols")
    g.removeChildrenIndex(g.getChildCount(), 0)
    m.detailGroup.visible = true
    m.keys.setFocus(true)
    fetchDetail()
    m.detailTimer.control = "start"
end sub

sub fetchDetail()
    if m.mode <> "detail" then return
    m.detailFetch = newNode("HubHttpTask")
    m.detailFetch.url = m.top.server + "/roku/" + m.detailName + ".json"
    m.detailFetch.observeField("result", "onDetail")
    m.detailFetch.control = "run"
end sub

sub onDetail()
    r = m.detailFetch.result
    if m.mode <> "detail" or r = invalid then return
    if not r.ok then
        setText("detailSub", "Can't load " + m.detailName + ": " + r.error + ". Retrying.")
        return
    end if
    d = r.data
    setText("detailTitle", s(d.title))
    setText("detailSub", s(d.subtitle))
    setText("detailUpdated", "Updated " + s(d.updated))
    setText("detailFooter", s(d.footer))
    drawColumns(d.columns)
end sub

sub drawColumns(cols as Dynamic)
    g = m.top.findNode("detailCols")
    g.removeChildrenIndex(g.getChildCount(), 0)
    if cols = invalid or cols.Count() = 0 then return
    t = m.themes[m.theme]
    n = cols.Count()
    if n > 3 then n = 3
    gap = 30 : h = 770
    w = Int((1760 - gap * (n - 1)) / n)
    for i = 0 to n - 1
        c = cols[i]
        panel = panelNode(g, w, h, t.card)
        panel.translation = [i * (w + gap), 0]
        bar = panel.createChild("Rectangle")
        bar.translation = [30, 18] : bar.width = 48 : bar.height = 6
        accent = m.stateColors[s(c.state)]
        if accent = invalid then accent = t.dim
        bar.color = accent
        head = panel.createChild("Label")
        head.translation = [30, 38] : head.width = w - 60
        head.text = s(c.heading) : head.color = t.text : head.font = font("font:BoldSystemFontFile", 38)
        body = panel.createChild("Label")
        body.translation = [30, 104] : body.width = w - 60 : body.height = h - 120
        body.wrap = true : body.maxLines = 21 : body.lineSpacing = 4
        lines = []
        if c.lines <> invalid then
            for each ln in c.lines
                lines.Push(s(ln))
            end for
        end if
        body.text = lines.Join(Chr(10)) : body.color = t.soft : body.font = font("font:SystemFontFile", 26)
    end for
end sub

sub stopDetail()
    m.mode = "dashboard"
    m.detailTimer.control = "stop"
    m.detailGroup.visible = false
    m.keys.setFocus(true)
end sub

' ---------- menus: a button with id "menu:<name>" shows /roku/menu-<name>.json; Back returns ----------

sub openMenu(name as String)
    m.stack.Push(m.current)
    m.focusStack.Push({ zone: m.zone, focus: m.focus, strip: m.stripFocus })
    m.current = name
    m.focus = 0 : m.stripFocus = 0 : m.zone = "grid"
    setText("message", "") : setText("lastAction", "")
    fetchScreen()
end sub

function closeMenu() as Boolean
    if m.stack.Count() = 0 then return false
    m.current = m.stack.Pop()
    m.focus = 0 : m.stripFocus = 0 : m.zone = "grid"
    if m.focusStack.Count() > 0 then
        f = m.focusStack.Pop()
        m.zone = f.zone : m.focus = f.focus : m.stripFocus = f.strip
    end if
    setText("message", "") : setText("lastAction", "")
    fetchScreen()
    return true
end function

function onKeyEvent(key as String, press as Boolean) as Boolean
    if m.mode = "browser" then return browserKey(key, press)
    if m.mode = "game" then return gameKey(key, press)
    if m.mode = "doom" then return doomKey(key, press)
    if m.mode = "dashboard" then
        if not press then return false
        if key = "back" then return closeMenu()
        if key = "OK" then
            onButton()
            return true
        end if
        if key = "up" or key = "down" or key = "left" or key = "right" then return moveFocus(key)
        return false
    end if
    if m.mode = "detail" and press then
        if key = "back" then stopDetail()
        return true
    end if
    if m.mode <> "preview" or not press then return false
    if key = "back" then
        stopPreview()
        return true
    else if key = "down" or key = "fastforward" then
        if m.pageIndex < m.pageCount - 1 then
            m.pageIndex = m.pageIndex + 1
            showPage()
        end if
        return true
    else if key = "up" or key = "rewind" then
        if m.pageIndex > 0 then
            m.pageIndex = m.pageIndex - 1
            showPage()
        end if
        return true
    end if
    return true
end function

' Components from this library may need the library prefix when created from code.
function newNode(name as String) as Object
    n = CreateObject("roSGNode", name)
    if n = invalid then n = CreateObject("roSGNode", "RokuAiUi:" + name)
    return n
end function

' Debug log: when the hub's config has "debug": true, each step is sent to the hub (GET /api/tvlog?m=...),
' which writes it to its tvlog file. Nothing is sent when debug is off.
sub dbg(text as String)
    print "[roku-ai-ui] "; text
    if not m.debug or m.top.server = "" then return
    t = newNode("HubHttpTask")
    t.url = m.top.server + "/api/tvlog"
    t.note = text
    t.control = "run"
    m.dbgTasks.Push(t)
    if m.dbgTasks.Count() > 20 then m.dbgTasks.Shift()
end sub

function yesNo(b as Boolean) as String
    if b then return "yes"
    return "no"
end function