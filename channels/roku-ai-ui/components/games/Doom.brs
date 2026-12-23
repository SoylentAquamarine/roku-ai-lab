' Doom. The game runs on the hub (hub/doom/barn_doom.c), one copy per TV. This shows its pictures as fast as they load
' and sends the remote along: every picture's address says which keys are held (k) and which were tapped (p) since the
' last one, so there are no separate key messages. Three posters take turns: one on screen, two loading. DoomEars.brs
' hears which sounds to play.
' First comes a screen with the buttons, the episode and the difficulty. In the game: Up / Down walk, Left / Right turn,
' OK shoots, Play opens doors and presses switches (walking into a door opens it too), Replay held with Left / Right
' steps sideways, and so do << >> by themselves, for remotes that only report one button at a time. * next weapon.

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
    m.dRows = m.top.findNode("dRows")
    m.dEpisodes = ["Outpost Outbreak", "Military Labs", "Event Horizon", "Double Impact"]
    m.dSkills = ["Very easy", "Easy", "Normal", "Hard", "Mayhem"]
    m.dEp = 0 : m.dSkill = 1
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
    m.dSay.text = ""
    m.keys.setFocus(true)
    m.dDown = {} : m.dHeld = 0 : m.dTapped = 0 : m.dNo = 0 : m.dFront = -1 : m.dShown = 0 : m.dCount = 0 : m.dMark = -1 : m.dBad = 0 : m.dBase = "" : m.dOrder = [0, 0, 0]
    m.dStep = "menu" : m.dLooked = false : m.dSaved = false : m.dRow = 0
    doomRows()
    if m.debug then doomBench()
    names = []
    for each n in ["pistol", "shotgn", "posit1", "posit2", "posit3", "posact", "podth1", "podth2", "podth3", "popain", "bgsit1", "bgsit2", "bgact", "bgdth1", "bgdth2", "firsht", "firxpl", "claw", "sgtsit", "sgtatk", "sgtdth", "dmpain", "dmact", "plpain", "pldeth", "itemup", "wpnup", "getpow", "doropn", "dorcls", "swtchn", "pstart", "pstop", "barexp", "noway", "oof", "slop", "telept"]
        names.Push("doom/" + n)
    end for
    soundsReady(names)
    doomPost({ look: true })
end sub

sub doomPost(ask as Object)
    ask.player = CreateObject("roDeviceInfo").GetChannelClientId()
    m.dTask = newNode("HubHttpTask")
    m.dTask.method = "POST"
    m.dTask.url = m.top.server + "/api/doom/start"
    m.dTask.body = FormatJson(ask)
    m.dTask.observeField("result", "onDoomStart")
    m.dTask.control = "run"
end sub

' The choices on the first screen; "Keep playing" only if a game is waiting on the hub
sub doomRows()
    m.dRows.removeChildrenIndex(m.dRows.getChildCount(), 0)
    m.dList = []
    if m.dSaved then m.dList.Push({ id: "resume", text: "Keep playing" })
    m.dList.Push({ id: "episode", text: "New game:   <   " + m.dEpisodes[m.dEp] + "   >" })
    m.dList.Push({ id: "skill", text: "Difficulty:   <   " + m.dSkills[m.dSkill] + "   >" })
    for i = 0 to m.dList.Count() - 1
        c = "0x3A1410FF"
        if i = m.dRow then c = "0xB5322AFF"
        gTile(m.dRows, 0, i * 84, 900, 74, c)
        gText(m.dRows, 0, i * 84, 900, 74, m.dList[i].text, 34, "0xFFFFFFFF")
    end for
end sub

sub doomMenuKey(key as String)
    it = m.dList[m.dRow].id
    if key = "up" and m.dRow > 0 then m.dRow = m.dRow - 1
    if key = "down" and m.dRow < m.dList.Count() - 1 then m.dRow = m.dRow + 1
    d = 0
    if key = "left" then d = -1
    if key = "right" then d = 1
    if it = "episode" then m.dEp = (m.dEp + d + 4) mod 4
    if it = "skill" then m.dSkill = (m.dSkill + d + 5) mod 5
    doomRows()
    if key = "ok" and not m.dLooked then return        ' first hear whether a game is waiting, so it isn't thrown away
    if key = "ok" then
        m.dStep = "wait"
        m.dSay.text = "Starting..."
        sound("tap")
        if it = "resume" then doomPost({}) else doomPost({ episode: m.dEp + 1, skill: m.dSkill + 1 })
    else
        sound("tick")
    end if
end sub

sub onDoomStart()
    r = m.dTask.result
    if m.mode <> "doom" or r = invalid then return
    if not r.ok or r.data.ok <> true then
        m.dLooked = true
        why = s(r.error)
        if r.ok then why = s(r.data.error)
        m.dSay.text = "Doom didn't start: " + why + "   (Back to leave)"
        m.dStep = "menu"
        return
    end if
    if r.data.port = invalid then              ' the answer to "look"
        m.dLooked = true
        if r.data.playing = true and m.dStep = "menu" and not m.dSaved then
            m.dSaved = true
            doomRows()
        end if
        return
    end if
    host = m.top.server
    c = Instr(8, host, ":")            ' after "http://"
    if c > 0 then host = Left(host, c - 1)
    host = host + ":" + r.data.port.ToStr()
    m.dBase = host + "/f.jpg?k="
    m.dStamp = CreateObject("roDateTime").AsSeconds().ToStr() + "-"      ' never the same address twice: the TV keeps old pictures
    m.dStep = "play"
    m.dStats.control = "start"
    m.dWatch.control = "start"
    m.dEars = newNode("DoomEars")
    m.dEars.url = host + "/s?n="
    m.dEars.observeField("heard", "onDoomHeard")
    m.dEars.control = "run"
    doomAsk(0)
    doomAsk(1)
end sub

sub onDoomHeard()
    if m.mode <> "doom" then return
    for each one in m.dEars.heard.Split(" ")
        two = one.Split(":")
        if two.Count() = 2 then
            v = two[1].ToInt()                 ' 64 is right beside you
            if v > 5 then
                v = v * 70 \ 64
                if v > 90 then v = 90
                sound("doom/" + two[0], v)
            end if
        end if
    end for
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
    key = LCase(key)
    if key = "back" then
        if press then stopDoom()
        return true
    end if
    if m.dStep <> "play" then
        if press and m.dStep = "menu" then doomMenuKey(key)
        return true
    end if
    b = { up: 1, down: 2, left: 4, right: 8, ok: 16, play: 32, options: 64, replay: 128, rewind: 132, fastforward: 136 }[key]
    if b = invalid then return true
    if press then
        if m.dDown.Count() > 0 then dbg("two buttons at once: " + key + " while holding " + m.dDown.Keys()[0])
        m.dDown[key] = b
        if key <> "replay" then m.dTapped = m.dTapped or b
    else
        m.dDown.Delete(key)
    end if
    m.dHeld = 0
    for each k in m.dDown
        m.dHeld = m.dHeld or m.dDown[k]
    end for
    return true
end function

sub stopDoom()
    m.dStats.control = "stop"
    m.dTimer.control = "stop"
    m.dWatch.control = "stop"
    if m.dEars <> invalid then
        m.dEars.quit = true
        m.dEars = invalid
    end if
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
