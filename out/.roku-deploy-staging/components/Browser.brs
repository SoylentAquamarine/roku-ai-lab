' Remote web browser. The hub runs a headless Chromium; this shows its screenshots full screen.
' Remote: arrows move the cursor (hold to speed up), OK clicks, << >> scroll, Instant Replay goes back a page,
' * opens the menu (bookmarks, type text, open address, reload), Back leaves the browser.
' Hub API: GET /api/browser/state, GET /browser/frame.jpg?v=<version>, POST /api/browser/<cmd> with JSON.

sub initBrowser()
    m.bGroup = m.top.findNode("browser")
    m.bPages = [m.top.findNode("bPageA"), m.top.findNode("bPageB")]
    m.bFront = 0
    for each p in m.bPages
        p.observeField("loadStatus", "onBrowserFrame")
    end for
    m.bCursor = m.top.findNode("bCursor")
    m.bInfo = m.top.findNode("bInfo")
    m.bInfo.color = "0xFFFFFFFF"
    m.bMenu = m.top.findNode("bMenu")
    m.bMenuList = m.top.findNode("bMenuList")
    m.bMenuList.observeField("itemSelected", "onBrowserMenu")
    m.top.findNode("bMenuTitle").color = "0xFFFFFFFF"
    m.bPoll = m.top.findNode("bPollTimer")
    m.bPoll.observeField("fire", "pollBrowser")
    m.bMove = m.top.findNode("bMoveTimer")
    m.bMove.observeField("fire", "moveCursor")
    m.cx = 960 : m.cy = 540
    m.held = "" : m.heldTicks = 0
    m.bVersion = -1
    m.bW = 1280 : m.bH = 720
    m.bUrl = "" : m.bBusy = false
end sub

sub startBrowser(url as String)
    m.mode = "browser"
    m.bGroup.visible = true
    m.bMenu.visible = false
    m.keys.setFocus(true)
    dbg("browser open (" + url + "), focus on browser: " + yesNo(m.keys.hasFocus()))
    placeCursor()
    m.bInfo.text = "Opening the browser..."
    if url <> "" then
        browserCmd("open", { url: url })
    else
        browserCmd("start", {})
    end if
    m.bPoll.control = "start"
end sub

sub stopBrowser()
    m.mode = "dashboard"
    m.bPoll.control = "stop"
    m.bMove.control = "stop"
    m.held = ""
    m.bGroup.visible = false
    m.bMenu.visible = false
    m.keys.setFocus(true)
end sub

' Send one command to the hub's browser. Commands queue up behind each other so clicks stay in order.
sub browserCmd(cmd as String, args as Object)
    if m.bBusy then
        if m.bQueue = invalid then m.bQueue = []
        m.bQueue.Push({ cmd: cmd, args: args })
        return
    end if
    m.bBusy = true
    note = FormatJson(args)
    if cmd = "type" then note = "(text not logged)"
    dbg("browser command " + cmd + " " + note)
    m.bTask = newNode("HubHttpTask")
    m.bTask.method = "POST"
    m.bTask.url = m.top.server + "/api/browser/" + cmd
    m.bTask.body = FormatJson(args)
    m.bTask.observeField("result", "onBrowserCmd")
    m.bTask.control = "run"
end sub

sub onBrowserCmd()
    m.bBusy = false
    r = m.bTask.result
    if r <> invalid then
        if r.ok then
            applyBrowserState(r.data)
        else
            m.bInfo.text = "Browser: " + s(r.error) + "   ·   Back to leave"
            dbg("browser error: " + s(r.error))
        end if
    end if
    if m.bQueue <> invalid and m.bQueue.Count() > 0 then
        nxt = m.bQueue.Shift()
        browserCmd(nxt.cmd, nxt.args)
    end if
end sub

sub pollBrowser()
    if m.mode <> "browser" or m.bBusy then return
    m.bPollTask = newNode("HubHttpTask")
    m.bPollTask.url = m.top.server + "/api/browser/state"
    m.bPollTask.observeField("result", "onBrowserPoll")
    m.bPollTask.control = "run"
end sub

sub onBrowserPoll()
    r = m.bPollTask.result
    if r <> invalid and r.ok then applyBrowserState(r.data)
end sub

sub applyBrowserState(st as Dynamic)
    if m.mode <> "browser" or st = invalid then return
    if st.width <> invalid and st.width > 0 then m.bW = st.width : m.bH = st.height
    m.bUrl = s(st.url)
    title = s(st.title)
    if title = "" then title = m.bUrl
    m.bInfo.text = title + "   ·   OK click  ·  << >> scroll  ·  * menu  ·  Back leave"
    if st.version <> invalid and st.version <> m.bVersion then
        m.bVersion = st.version
        ' Load the new screenshot into the hidden poster; swap when it's ready, so the picture never blanks.
        back = m.bPages[1 - m.bFront]
        back.uri = m.top.server + "/browser/frame.jpg?v=" + m.bVersion.ToStr()
    end if
end sub

sub onBrowserFrame()
    back = m.bPages[1 - m.bFront]
    if back.loadStatus <> "ready" then return
    back.visible = true
    m.bPages[m.bFront].visible = false
    m.bFront = 1 - m.bFront
end sub

sub placeCursor()
    m.bCursor.translation = [m.cx, m.cy]
end sub

' Screen position (1920x1080) -> page position (the hub's viewport, 1280x720 by default)
function pageX() as Float
    return m.cx * m.bW / 1920.0
end function

function pageY() as Float
    return m.cy * m.bH / 1080.0
end function

sub moveCursor()
    if m.held = "" then return
    m.heldTicks = m.heldTicks + 1
    t = m.heldTicks
    if t > 20 then t = 20
    stp = 10 + t * 3          ' speeds up the longer the button is held
    if m.held = "left" then m.cx = m.cx - stp
    if m.held = "right" then m.cx = m.cx + stp
    if m.held = "up" then m.cy = m.cy - stp
    if m.held = "down" then m.cy = m.cy + stp
    ' At the top or bottom edge, keep going = scroll the page
    if m.cy < 20 then
        m.cy = 20
        if m.heldTicks mod 6 = 0 then browserCmd("scroll", { dy: -300, x: pageX(), y: pageY() })
    end if
    if m.cy > 1010 then
        m.cy = 1010
        if m.heldTicks mod 6 = 0 then browserCmd("scroll", { dy: 300, x: pageX(), y: pageY() })
    end if
    ' At the left or right edge, keep going = scroll sideways (wide pages, diagrams)
    if m.cx < 10 then
        m.cx = 10
        if m.heldTicks mod 6 = 0 then browserCmd("scroll", { dx: -300, x: pageX(), y: pageY() })
    end if
    if m.cx > 1910 then
        m.cx = 1910
        if m.heldTicks mod 6 = 0 then browserCmd("scroll", { dx: 300, x: pageX(), y: pageY() })
    end if
    placeCursor()
end sub

function browserKey(key as String, press as Boolean) as Boolean
    if press then dbg("browser key " + key + "  cursor " + Int(m.cx).ToStr() + "," + Int(m.cy).ToStr() + "  menu open: " + yesNo(m.bMenu.visible))
    if m.bMenu.visible then
        ' the LabelList handles up/down/OK itself; Back or * closes the menu
        if press and (key = "back" or key = "options") then closeBrowserMenu()
        return true
    end if
    if key = "up" or key = "down" or key = "left" or key = "right" then
        if press then
            m.held = key : m.heldTicks = 0
            moveCursor()
            m.bMove.control = "start"
        else if m.held = key then
            m.held = ""
            m.bMove.control = "stop"
        end if
        return true
    end if
    if not press then return true
    if key = "OK" then
        browserCmd("click", { x: pageX(), y: pageY() })
    else if key = "fastforward" then
        browserCmd("scroll", { dy: 600, x: pageX(), y: pageY() })
    else if key = "rewind" then
        browserCmd("scroll", { dy: -600, x: pageX(), y: pageY() })
    else if key = "replay" then
        browserCmd("back", {})
    else if key = "options" or key = "play" then
        openBrowserMenu()
    else if key = "back" then
        stopBrowser()
    end if
    return true
end function

' ---------- menu: bookmarks, type text, open an address, page back, reload, leave ----------

sub openBrowserMenu()
    m.bMenuItems = []
    content = CreateObject("roSGNode", "ContentNode")
    addMenuItem(content, "Type text into the page...", { kind: "type" })
    addMenuItem(content, "Open an address or search...", { kind: "address" })
    if m.bookmarks <> invalid then
        for each b in m.bookmarks
            addMenuItem(content, "★  " + s(b.name), { kind: "open", url: s(b.url) })
        end for
    end if
    addMenuItem(content, "Back a page", { kind: "back" })
    addMenuItem(content, "Reload", { kind: "reload" })
    addMenuItem(content, "Leave the browser", { kind: "leave" })
    m.bMenuList.content = content
    m.bMenu.visible = true
    m.bMenuList.setFocus(true)
end sub

sub addMenuItem(content as Object, label as String, item as Object)
    n = content.createChild("ContentNode")
    n.title = label
    m.bMenuItems.Push(item)
end sub

sub closeBrowserMenu()
    m.bMenu.visible = false
    m.keys.setFocus(true)
end sub

sub onBrowserMenu()
    item = m.bMenuItems[m.bMenuList.itemSelected]
    closeBrowserMenu()
    if item = invalid then return
    if item.kind = "open" then
        browserCmd("open", { url: item.url })
    else if item.kind = "back" then
        browserCmd("back", {})
    else if item.kind = "reload" then
        browserCmd("reload", {})
    else if item.kind = "leave" then
        stopBrowser()
    else if item.kind = "type" then
        showKeyboard("Type into the page", "type", "")
    else if item.kind = "address" then
        showKeyboard("Web address or search", "address", "")
    end if
end sub

sub showKeyboard(title as String, purpose as String, text as String)
    m.kbPurpose = purpose
    kb = CreateObject("roSGNode", "StandardKeyboardDialog")
    kb.title = title
    kb.text = text
    if purpose = "type" then
        kb.buttons = ["Type", "Type + Enter", "Cancel"]
    else
        kb.buttons = ["Go", "Cancel"]
    end if
    kb.observeField("buttonSelected", "onKeyboard")
    m.top.getScene().dialog = kb
    m.kb = kb
end sub

sub onKeyboard()
    i = m.kb.buttonSelected
    text = m.kb.text
    m.kb.close = true
    m.keys.setFocus(true)
    if m.kbPurpose = "type" then
        if i = 0 then browserCmd("type", { text: text, enter: false })
        if i = 1 then browserCmd("type", { text: text, enter: true })
    else if i = 0 and text <> "" then
        browserCmd("open", { url: text })
    end if
end sub
