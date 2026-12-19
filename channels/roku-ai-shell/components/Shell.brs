' States: "setup" (no hub yet / changing it), "connecting", "error", "running" (hub screens on), "menu" (* menu over them)
sub init()
    m.panel = m.top.findNode("panel")
    m.host = m.top.findNode("host")
    m.btns = m.top.findNode("pButtons")
    m.btns.observeField("buttonSelected", "onPanelButton")
    m.top.findNode("pFoot").text = "Roku AI Hub app 1.0.1  ·  the screens come from your hub, so this app never needs updating"
    m.ui = invalid
    m.lib = invalid
    m.libVersion = ""
    m.state = "starting"
    m.reg = CreateObject("roRegistrySection", "hub")
end sub

sub onServer()
    if m.top.server = "" then
        showSetup()
    else
        connect()
    end if
end sub

sub onCmd()
    c = m.top.cmd
    if c = "start" then
        if m.state = "starting" then onServer()
    else if c = "setup" then
        showSetup()
    else if c = "reload" then
        connect()
    else if c = "refresh" and m.ui <> invalid then
        m.ui.refreshNow = true
    end if
end sub

' ---------- loading the hub's screens ----------

sub connect()
    if m.top.server = "" then
        showSetup()
        return
    end if
    showPanel("connecting", "Connecting to your hub at " + m.top.server + " ...", [])
    m.req = CreateObject("roSGNode", "ShellHttp")
    m.req.url = m.top.server + "/roku/lib.json?t=" + CreateObject("roDateTime").AsSeconds().ToStr()
    m.req.observeField("result", "onLibInfo")
    m.req.control = "run"
end sub

sub onLibInfo()
    r = m.req.result
    if r = invalid then return
    if not r.ok or r.data.version = invalid then
        er = "no version info"
        if not r.ok then er = r.error
        showError("Can't reach the hub at " + m.top.server + " (" + er + "). Is the computer running roku-ai-hub on?")
        return
    end if
    version = r.data.version.ToStr()
    if m.lib <> invalid then
        ' A library can only be loaded once per run. Newer screens arrive the next time the app opens
        ' (the hub's setup page has a button that restarts the app on every TV).
        startUi()
        return
    end if
    m.libVersion = version
    ' Ways to ask for the library, tried in order until one loads
    m.libUris = [m.top.server + "/roku/lib-" + version + ".zip", m.top.server + "/roku/lib.zip"]
    m.libTry = 0
    loadLib()
end sub

sub loadLib()
    uri = m.libUris[m.libTry]
    report("loading library " + uri)
    m.lib = CreateObject("roSGNode", "ComponentLibrary")
    m.lib.id = "RokuAiUi"
    m.lib.uri = uri
    m.lib.observeField("loadStatus", "onLibStatus")
    m.top.appendChild(m.lib)
end sub

sub onLibStatus()
    st = m.lib.loadStatus
    report("library " + m.lib.uri + ": " + st)
    if st = "ready" then
        startUi()
    else if st = "failed" then
        m.top.removeChild(m.lib)
        m.lib = invalid
        m.libTry = m.libTry + 1
        if m.libTry < m.libUris.Count() then
            loadLib()
            return
        end if
        ' Fall back to the copy of the screens built into this app, so the TV still works
        m.useBuiltIn = true
        startUi()
    end if
end sub

' Send a line to the hub's log (its web server logs every request), and to the debug console.
sub report(text as String)
    print "[Roku AI Hub] "; text
    if m.top.server = "" then return
    t = CreateObject("roSGNode", "ShellHttp")
    t.url = m.top.server + "/api/tvlog"
    t.note = text
    t.control = "run"
    if m.reports = invalid then m.reports = []
    m.reports.Push(t)            ' keep the task alive until it finishes
    if m.reports.Count() > 10 then m.reports.Shift()
end sub

sub startUi()
    if m.ui <> invalid then
        m.host.removeChild(m.ui)
        m.ui = invalid
    end if
    ui = invalid
    if m.useBuiltIn <> true then ui = CreateObject("roSGNode", "RokuAiUi:HubMain")
    if ui = invalid then
        ui = CreateObject("roSGNode", "HubMain")    ' the copy built into this app
        if ui <> invalid then report("using the screens built into the app")
    end if
    if ui = invalid then
        showError("The hub answered, but its TV screens didn't load, and this app has no built-in copy.")
        return
    end if
    ui.screenName = m.top.screenName
    ui.observeField("requestSetup", "showSetup")
    m.host.appendChild(ui)
    m.ui = ui
    ui.server = m.top.server
    hidePanel()
end sub

' ---------- the app's own pages: setup, error, * menu ----------

sub showPanel(state as String, msg as String, buttons as Object)
    m.state = state
    m.top.findNode("pMsg").text = msg
    m.panelButtons = buttons
    labels = []
    for each b in buttons
        labels.Push(b.label)
    end for
    m.btns.buttons = labels
    m.panel.visible = true
    if labels.Count() > 0 then
        m.btns.setFocus(true)
    else
        m.top.setFocus(true)
    end if
end sub

sub hidePanel()
    m.state = "running"
    m.panel.visible = false
    if m.ui <> invalid then m.ui.setFocus(true)
end sub

sub showSetup()
    msg = "Point this TV at your hub: the computer running roku-ai-hub (Linux or Windows). "
    msg = msg + "Enter its address and port, like 192.168.1.50:8090. The hub's setup page shows it."
    if m.top.server <> "" then msg = msg + Chr(10) + Chr(10) + "Now: " + m.top.server
    buttons = [{ label: "Enter hub address", act: "address" }]
    if m.top.server <> "" then buttons.Push({ label: "Try again", act: "retry" })
    if m.ui <> invalid then buttons.Push({ label: "Back to the hub screens", act: "resume" })
    showPanel("setup", msg, buttons)
end sub

sub showError(msg as String)
    buttons = [{ label: "Try again", act: "retry" }, { label: "Change hub address", act: "address" }]
    showPanel("error", msg, buttons)
end sub

sub showMenu()
    buttons = [
        { label: "Back to the hub screens", act: "resume" }
        { label: "Reload the screens", act: "reload" }
        { label: "Change hub address", act: "address" }
    ]
    showPanel("menu", "Roku AI Hub", buttons)
end sub

sub onPanelButton()
    b = m.panelButtons[m.btns.buttonSelected]
    if b = invalid then return
    if b.act = "address" then
        askAddress()
    else if b.act = "retry" then
        connect()
    else if b.act = "reload" then
        startUi()
    else if b.act = "resume" then
        hidePanel()
    end if
end sub

sub askAddress()
    kb = CreateObject("roSGNode", "StandardKeyboardDialog")
    kb.title = "Hub address and port"
    kb.message = ["For example 192.168.1.50:8090"]
    current = m.top.server
    current = current.Replace("http://", "").Replace("https://", "")
    if current = "" then current = "192.168.1."
    kb.text = current
    kb.buttons = ["Connect", "Cancel"]
    kb.observeField("buttonSelected", "onAddress")
    m.kb = kb
    m.top.dialog = kb
end sub

sub onAddress()
    i = m.kb.buttonSelected
    text = m.kb.text.Trim()
    m.kb.close = true
    if i <> 0 or text = "" then
        m.btns.setFocus(true)
        return
    end if
    text = text.Replace("http://", "").Replace("https://", "")
    if Right(text, 1) = "/" then text = Left(text, Len(text) - 1)
    if Instr(1, text, ":") = 0 then text = text + ":8090"
    m.candidate = "http://" + text
    showPanel("connecting", "Checking " + m.candidate + " ...", [])
    m.test = CreateObject("roSGNode", "ShellHttp")
    m.test.url = m.candidate + "/api/health"
    m.test.observeField("result", "onAddressTest")
    m.test.control = "run"
end sub

sub onAddressTest()
    r = m.test.result
    if r = invalid then return
    if not r.ok then
        msg = "No hub answered at " + m.candidate + " (" + r.error + "). Check the address and that the hub is running."
        buttons = [{ label: "Enter hub address", act: "address" }, { label: "Try again", act: "retry" }]
        showPanel("setup", msg, buttons)
        return
    end if
    m.reg.Write("server", m.candidate)
    m.reg.Flush()
    if m.top.server = m.candidate then
        connect()
    else
        m.top.server = m.candidate   ' onServer connects
    end if
end sub

function onKeyEvent(key as String, press as Boolean) as Boolean
    if not press then return false
    if m.state = "running" then
        ' only keys the hub's screens didn't use get here
        if key = "options" then
            showMenu()
            return true
        end if
        return false   ' Back on the hub's home screen leaves the app
    end if
    if key = "back" and m.ui <> invalid then
        hidePanel()
        return true
    end if
    return false
end function
