' Doom. The game runs on the hub (hub/doom/barn_doom.c), one copy per TV. This shows its pictures as fast as they load
' and sends the remote along: every picture's address says which keys are held (k) and which were tapped (p) since the
' last one, so there are no separate key messages. Three posters take turns: one on screen, two loading.
' Remote: arrows walk and turn, OK fires, << >> step sideways, * next weapon, Back leaves. Doors open by walking into them.

sub initDoom()
    m.dGroup = m.top.findNode("doom")
    m.dPages = [m.top.findNode("dA"), m.top.findNode("dB"), m.top.findNode("dC")]
    m.dPages[0].observeField("loadStatus", "onDoomA")
    m.dPages[1].observeField("loadStatus", "onDoomB")
    m.dPages[2].observeField("loadStatus", "onDoomC")
    m.dSay = m.top.findNode("dSay")
    m.dTimer = m.top.findNode("dTimer")
    m.dTimer.observeField("fire", "doomRetry")
    m.dStats = m.top.findNode("dStats")
    m.dStats.observeField("fire", "doomStats")
    m.dTitle = m.top.findNode("dTitle")
    m.dGo = m.top.findNode("dGo")
    m.dGo.observeField("fire", "doomGo")
    m.dWatch = m.top.findNode("dWatch")
    m.dWatch.observeField("fire", "doomWatch")
end sub

sub startDoom()
    m.mode = "doom"
    m.refreshTimer.control = "stop"
    m.dGroup.visible = true
    for each p in m.dPages
        p.visible = false
        p.uri = ""
    end for
    m.dTitle.visible = true
    m.dSay.text = "Starting..."
    m.keys.setFocus(true)
    m.dHeld = 0 : m.dTapped = 0 : m.dNo = 0 : m.dFront = -1 : m.dShown = 0 : m.dCount = 0 : m.dMark = -1 : m.dBad = 0 : m.dBase = "" : m.dOrder = [0, 0, 0]
    if m.debug then doomBench()
    m.dTask = newNode("HubHttpTask")
    m.dTask.method = "POST"
    m.dTask.url = m.top.server + "/api/doom/start"
    m.dTask.body = FormatJson({ player: CreateObject("roDeviceInfo").GetChannelClientId() })
    m.dTask.observeField("result", "onDoomStart")
    m.dTask.control = "run"
end sub

sub onDoomStart()
    r = m.dTask.result
    if m.mode <> "doom" or r = invalid then return
    if not r.ok or r.data.port = invalid then
        why = s(r.error)
        if r.ok then why = s(r.data.error)
        m.dSay.text = "Doom didn't start: " + why + "   (Back to leave)"
        return
    end if
    host = m.top.server
    c = Instr(8, host, ":")            ' after "http://"
    if c > 0 then host = Left(host, c - 1)
    m.dBase = host + ":" + r.data.port.ToStr() + "/f.jpg?k="
    m.dGo.control = "start"
    m.dStamp = CreateObject("roDateTime").AsSeconds().ToStr() + "-"      ' never the same address twice: the TV keeps old pictures
end sub

' The title stays up long enough to read the buttons; OK skips it.
sub doomGo()
    if m.mode <> "doom" or m.dBase = "" or m.dNo > 0 then return
    m.dStats.control = "start"
    m.dWatch.control = "start"
    doomAsk(0)
    doomAsk(1)
end sub

sub doomAsk(i as Integer)
    m.dNo = m.dNo + 1
    m.dOrder[i] = m.dNo
    m.dPages[i].uri = m.dBase + m.dHeld.ToStr() + "&p=" + m.dTapped.ToStr() + "&n=" + m.dStamp + m.dNo.ToStr()
    m.dTapped = 0
end sub

sub onDoomA()
    doomLoaded(0)
end sub

sub onDoomB()
    doomLoaded(1)
end sub

sub onDoomC()
    doomLoaded(2)
end sub

sub doomLoaded(i as Integer)
    if m.mode <> "doom" then return
    st = m.dPages[i].loadStatus
    if st = "failed" then
        m.dBad = m.dBad + 1
        m.dRetry = i
        m.dTimer.control = "start"
        return
    end if
    if st <> "ready" then return
    m.dCount = m.dCount + 1
    if m.dOrder[i] < m.dShown then      ' an older picture that arrived late: skip it
        doomAsk(i)
        return
    end if
    m.dShown = m.dOrder[i]
    was = m.dFront
    m.dPages[i].visible = true
    if was >= 0 then m.dPages[was].visible = false
    m.dFront = i
    if was < 0 then
        m.dSay.text = ""
        m.dTitle.visible = false
        was = 2
    end if
    doomAsk(was)
end sub

sub doomRetry()
    if m.mode <> "doom" then return
    if m.dBad > 12 then
        m.dSay.text = "Doom stopped answering. Back to leave"
        return
    end if
    doomAsk(m.dRetry)
end sub

' Pictures ask for each other; if that ever goes quiet, start it again.
sub doomWatch()
    if m.mode <> "doom" then return
    if m.dCount + m.dShown <> m.dMark then
        m.dMark = m.dCount + m.dShown
        return
    end if
    for i = 0 to 2
        if i <> m.dFront then
            if m.dPages[i].loadStatus = "ready" then
                doomLoaded(i)
            else
                doomAsk(i)
            end if
            return
        end if
    end for
end sub

sub doomStats()
    dbg("doom " + (m.dCount / 5).ToStr() + " pictures a second, failed " + m.dBad.ToStr())
    m.dCount = 0
end sub

function doomKey(key as String, press as Boolean) as Boolean
    if key = "back" then
        if press then stopDoom()
        return true
    end if
    if m.dNo = 0 then
        if press and LCase(key) = "ok" then doomGo()
        return true
    end if
    bits = { up: 1, down: 2, left: 4, right: 8, ok: 16, play: 32, options: 64, rewind: 132, fastforward: 136, replay: 32 }
    b = bits[LCase(key)]
    if b = invalid then return true
    if press then
        m.dHeld = b
        m.dTapped = m.dTapped or b
    else
        m.dHeld = 0
    end if
    return true
end function

sub stopDoom()
    m.dStats.control = "stop"
    m.dTimer.control = "stop"
    m.dWatch.control = "stop"
    m.dGo.control = "stop"
    m.mode = "dashboard"
    m.dGroup.visible = false
    for each p in m.dPages
        p.uri = ""
    end for
    m.keys.setFocus(true)
    fetchScreen()
    m.refreshTimer.control = "start"
end sub

' How fast is this Roku at the kind of work a converted Doom would do? (reading numbers out of a block of memory)
sub doomBench()
    b = CreateObject("roByteArray")
    b[1023] = 1
    t = CreateObject("roTimespan")
    x = 0
    for i = 0 to 19999
        x = x + benchLoad(b, i and 1019)
    end for
    a = t.TotalMilliseconds()
    t.Mark()
    y = 1
    for i = 0 to 99999
        y = (y * 5 + i) and 65535
    end for
    dbg("bench: 20000 memory reads " + a.ToStr() + " ms, 100000 sums " + t.TotalMilliseconds().ToStr() + " ms")
end sub

function benchLoad(buffer as Object, index as Integer) as Integer
    return buffer[index] + (buffer[index + 1] << 8) + (buffer[index + 2] << 16) + (buffer[index + 3] << 24)
end function
