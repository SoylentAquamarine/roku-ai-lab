sub init()
    m.themes = {
        day:   { bg: "0x0E1621FF", text: "0xFFFFFFFF", soft: "0x9AD0FFFF", dim: "0x667788FF", card: "0x1C2A3AFF" },
        night: { bg: "0x000000FF", text: "0xB0453AFF", soft: "0x8A3A30FF", dim: "0x4A2420FF", card: "0x140808FF" }
    }
    m.stateColors = { ok: "0x3FB950FF", warn: "0xD29922FF", bad: "0xF85149FF" }
    ' Inside the app this screen is a Group. Full-screen modes (browser, detail, preview) put focus on an invisible
    ' focusable node, so remote keys bubble up to onKeyEvent here; the dashboard keeps focus on its buttons.
    m.keys = m.top.findNode("keyCatcher")
    m.focusTimer = m.top.findNode("focusTimer")
    m.focusTimer.observeField("fire", "refocusButtons")
    m.debug = false       ' turned on from the hub's setup page (config "debug"); sends a log line per step
    m.dbgTasks = []
    m.buttonIds = []
    m.buttonLabels = ""
    m.theme = "day"
    m.btns = m.top.findNode("buttons")
    m.btns.observeField("buttonSelected", "onButton")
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
        setText("wxNow", s(d.weather.now))
        setText("wxDetail", s(d.weather.detail))
        setText("wxPlace", s(d.weather.place))
    end if
    if d.bookmarks <> invalid then m.bookmarks = d.bookmarks
    m.debug = (d.debug = true)
    drawCards(d.cards)
    setText("message", s(d.message))
    setText("lastAction", s(d.last_action))
    setButtons(d.buttons)
    if d.refresh_seconds <> invalid and d.refresh_seconds >= 5 then m.refreshTimer.duration = d.refresh_seconds
    setText("status", "Updated " + s(d.updated) + "  ·  " + m.top.server + "  ·  screen: " + m.current)
end sub

sub drawCards(cards as Dynamic)
    g = m.top.findNode("cards")
    g.removeChildrenIndex(g.getChildCount(), 0)
    if cards = invalid then return
    t = m.themes[m.theme]
    w = 610 : h = 150 : gap = 20     ' two columns, up to three rows
    for i = 0 to cards.Count() - 1
        if i >= 6 then exit for
        c = cards[i]
        panel = g.createChild("Rectangle")
        panel.width = w : panel.height = h : panel.color = t.card
        panel.translation = [(i mod 2) * (w + gap), Int(i / 2) * (h + gap)]
        bar = panel.createChild("Rectangle")
        bar.width = 8 : bar.height = h
        accent = m.stateColors[s(c.state)]
        if accent = invalid then accent = t.dim
        bar.color = accent
        lbl = panel.createChild("Label")
        lbl.translation = [32, 16] : lbl.width = w - 56
        lbl.text = s(c.label) : lbl.color = t.soft : lbl.font = font("font:SystemFontFile", 26)
        valueLabel = panel.createChild("Label")
        valueLabel.translation = [32, 56] : valueLabel.width = w - 56 : valueLabel.height = h - 66
        valueLabel.wrap = true : valueLabel.maxLines = 2
        valueLabel.text = s(c.value) : valueLabel.color = t.text : valueLabel.font = font("font:BoldSystemFontFile", 32)
    end for
end sub

sub setButtons(buttons as Dynamic)
    if buttons = invalid then return
    labels = [] : ids = [] : colors = []
    for each b in buttons
        labels.Push(s(b.label)) : ids.Push(s(b.id))
        ' optional "color": ok / warn / bad (green, yellow, red) or a Roku color like 0xFF0000FF
        c = s(b.color)
        if m.stateColors[c] <> invalid then c = m.stateColors[c]
        colors.Push(c)
    end for
    joined = labels.Join("|") + "#" + colors.Join("|")
    if joined = m.buttonLabels then return
    m.buttonLabels = joined
    m.buttonIds = ids
    m.btnColors = colors
    m.btns.buttons = labels
    applyButtonColors()
    m.btns.setFocus(true)
    m.focusTimer.control = "start"   ' and again once the new buttons exist
end sub

sub applyButtonColors()
    if m.btnColors = invalid then return
    for i = 0 to m.btns.getChildCount() - 1
        b = m.btns.getChild(i)
        if i < m.btnColors.Count() and m.btnColors[i] <> "" and b <> invalid then
            b.textColor = m.btnColors[i]
            b.focusedTextColor = m.btnColors[i]
        end if
    end for
end sub

sub refocusButtons()
    applyButtonColors()
    if m.mode = "dashboard" then m.btns.setFocus(true)
end sub

sub onButton()
    i = m.btns.buttonSelected
    if i < 0 or i >= m.buttonIds.Count() then return
    id = m.buttonIds[i]
    dbg("button " + id + " on screen " + m.current)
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
    if Left(id, 8) = "browser:" then
        startBrowser(Mid(id, 9))
        return
    end if
    setText("lastAction", "Sending " + m.btns.buttons[i] + "...")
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
    setText("date", dt.GetWeekday() + ", " + dt.AsDateString("long-date"))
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
    m.btns.setFocus(true)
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
        panel = g.createChild("Rectangle")
        panel.width = w : panel.height = h : panel.color = t.card
        panel.translation = [i * (w + gap), 0]
        bar = panel.createChild("Rectangle")
        bar.width = w : bar.height = 8
        accent = m.stateColors[s(c.state)]
        if accent = invalid then accent = t.dim
        bar.color = accent
        head = panel.createChild("Label")
        head.translation = [30, 28] : head.width = w - 60
        head.text = s(c.heading) : head.color = t.text : head.font = font("font:BoldSystemFontFile", 38)
        body = panel.createChild("Label")
        body.translation = [30, 92] : body.width = w - 60 : body.height = h - 110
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
    m.btns.setFocus(true)
end sub

' ---------- menus: a button with id "menu:<name>" shows /roku/menu-<name>.json; Back returns ----------

sub openMenu(name as String)
    m.stack.Push(m.current)
    m.current = name
    m.buttonLabels = ""   ' force the new buttons to draw and take focus
    setText("message", "") : setText("lastAction", "")
    fetchScreen()
end sub

function closeMenu() as Boolean
    if m.stack.Count() = 0 then return false
    m.current = m.stack.Pop()
    m.buttonLabels = ""
    setText("message", "") : setText("lastAction", "")
    fetchScreen()
    return true
end function

function onKeyEvent(key as String, press as Boolean) as Boolean
    if m.mode = "browser" then return browserKey(key, press)
    if m.mode = "dashboard" then
        if press and key = "back" then return closeMenu()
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