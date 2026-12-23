' Games. A button with id "game:<name>" opens one. Every game is an object (an associative array with functions):
'   start()            draws the board on m.canvas
'   key(k)             a remote key was pressed (up down left right OK, fastforward, rewind, options)
'   tick()             called every m.speed seconds (0 = no timer)
'   data(d)            an answer from the hub (games that run on the hub set m.ask = {cmd, args} to send something)
' and sets fields the host reads after every call: scoreText, over (true = finished), overText, nextLevel, held, carry (kept for
' the next level).
' The same keys work everywhere: Back leaves, Play pauses, Instant Replay restarts, OK plays again after the end.
' Nothing is saved: leaving a game throws it away.

sub initGames()
    m.gGroup = m.top.findNode("game")
    m.gCanvas = m.top.findNode("gCanvas")
    m.gTimer = m.top.findNode("gTimer")
    m.gTimer.observeField("fire", "onGameTick")
    m.gSpeed = 0
    m.game = invalid
    m.gameId = ""
end sub

function gameCreate(id as String) as Object
    if id = "2048" then return t48New()
    if id = "snake" then return snNew()
    if id = "blocks" then return blNew()
    if id = "bricks" then return brNew()
    if id = "invaders" then return alNew()
    if id = "fly" then return rkNew()
    if id = "maze" then return mzNew()
    if id = "echo" then return ecNew()
    if id = "mines" then return mnNew()
    if id = "lights" then return loNew()
    if id = "boxes" then return bxNew()
    if id = "pairs" then return prNew()
    if id = "word" then return wgNew()
    if id = "four" then return f4New()
    if id = "reversi" then return rvNew()
    if id = "blackjack" then return bjNew()
    if id = "chess" then return chNew()
    if id = "rpg" then return stNew("rpg", "Cluck and Dagger")
    if id = "trivia" then return stNew("trivia", "Pecking Order")
    return invalid
end function

sub startGame(id as String)
    m.gameId = id
    m.gLevel = 1
    m.mode = "game"
    m.refreshTimer.control = "stop"      ' no home-screen redraws while playing
    m.gGroup.visible = true
    m.gGroup.opacity = 1.0
    if m.theme = "night" then m.gGroup.opacity = 0.6
    m.keys.setFocus(true)
    newGame()
end sub

' carry: whatever the last level left in its "carry" field (score, lives...), or invalid for a fresh start
sub newGame(carry = invalid as Dynamic)
    m.gTimer.control = "stop"
    m.gSpeed = 0
    m.gPaused = false
    m.gEnded = false
    m.gTask = invalid
    m.gCanvas.removeChildrenIndex(m.gCanvas.getChildCount(), 0)
    m.top.findNode("gPanel").visible = false
    m.top.findNode("gScore").text = ""
    m.game = gameCreate(m.gameId)
    if m.game = invalid then
        setText("lastAction", "This TV app doesn't know the game " + m.gameId)
        stopGame()
        return
    end if
    m.game.canvas = m.gCanvas
    m.game.level = m.gLevel
    m.game.carry = carry
    m.game.held = ""
    m.game.over = false
    m.game.speed = 0
    m.game.scoreText = ""
    m.game.ask = invalid
    m.top.findNode("gTitle").text = m.game.title
    m.top.findNode("gHint").text = m.game.hint + "   ·   Play: pause   ·   Replay: restart   ·   Back: leave"
    if m.game.online = true then m.top.findNode("gHint").text = m.game.hint + "   ·   Back: leave"
    m.game.start()
    gameSync()
end sub

sub stopGame()
    m.gTimer.control = "stop"
    if m.game <> invalid and m.game.online = true then
        gameSend({ cmd: "leave", args: {} })
    end if
    m.game = invalid
    m.gCanvas.removeChildrenIndex(m.gCanvas.getChildCount(), 0)
    m.gGroup.visible = false
    m.mode = "dashboard"
    m.keys.setFocus(true)
    fetchScreen()
    m.refreshTimer.control = "start"
end sub

' After every call into a game: show its score, change the timer, send its question to the hub, show the end panel.
sub gameSync()
    g = m.game
    if g = invalid then return
    sc = m.top.findNode("gScore")
    if sc.text <> g.scoreText then sc.text = g.scoreText
    if g.over = true and not m.gEnded then
        m.gEnded = true
        m.gTimer.control = "stop"
        m.gSpeed = 0
        again = "OK: play again"
        if g.nextLevel <> invalid then again = "OK: next level"
        gamePanel(g.overText, again + "   ·   Back: leave")
        return
    end if
    if m.gEnded or m.gPaused then return
    if g.speed <> m.gSpeed then
        m.gSpeed = g.speed
        m.gTimer.control = "stop"
        if g.speed > 0 then
            m.gTimer.duration = g.speed
            m.gTimer.control = "start"
        end if
    end if
    if g.ask <> invalid and m.gTask = invalid then
        ask = g.ask
        g.ask = invalid
        gameSend(ask)
    end if
end sub

sub gamePanel(big as String, small as String)
    m.top.findNode("gPanelBig").text = big
    m.top.findNode("gPanelSmall").text = small
    m.top.findNode("gPanel").visible = true
end sub

sub onGameTick()
    if m.mode <> "game" or m.game = invalid or m.gPaused or m.gEnded then return
    m.game.tick()
    gameSync()
end sub

function gameKey(key as String, press as Boolean) as Boolean
    if m.game = invalid then return true
    if not press then
        if m.game.held = key then m.game.held = ""
        return true
    end if
    if key = "back" then
        stopGame()
        return true
    end if
    online = (m.game.online = true)
    if m.gEnded then
        if key = "OK" or key = "replay" then
            m.gLevel = 1
            kept = invalid
            if m.game.nextLevel <> invalid and key = "OK" then
                m.gLevel = m.game.nextLevel
                kept = m.game.carry
            end if
            newGame(kept)
        end if
        return true
    end if
    if not online then
        if key = "replay" then
            m.gLevel = m.game.level
            newGame()
            return true
        end if
        if key = "play" or (m.gPaused and key = "OK") then
            m.gPaused = not m.gPaused
            m.game.held = ""
            if m.gPaused then
                m.gTimer.control = "stop"
                m.gSpeed = 0
                gamePanel("Paused", "OK: go on   ·   Replay: restart   ·   Back: leave")
            else
                m.top.findNode("gPanel").visible = false
                gameSync()
            end if
            return true
        end if
        if m.gPaused then return true
    end if
    m.game.held = key
    m.game.key(key)
    gameSync()
    return true
end function

' ---------- games that run on the hub: POST /api/games/<game>/<cmd> with this TV's id and name ----------

sub gameSend(ask as Object)
    args = ask.args
    args.player = CreateObject("roDeviceInfo").GetChannelClientId()
    args.name = tvName(m.top.screenName)
    t = newNode("HubHttpTask")
    t.method = "POST"
    t.url = m.top.server + "/api/games/" + m.gameId + "/" + ask.cmd
    t.body = FormatJson(args)
    t.seconds = 10
    if ask.cmd = "leave" then
        m.gLeave = t                     ' nobody waits for this answer
    else
        m.gTask = t
        t.observeField("result", "onGameData")
    end if
    t.control = "run"
end sub

sub onGameData()
    if m.gTask = invalid then return
    r = m.gTask.result
    if r = invalid then return
    m.gTask = invalid
    if m.mode <> "game" or m.game = invalid or m.game.online <> true then return
    if r.ok then
        m.game.data(r.data)
    else
        m.game.data({ error: s(r.error) })
    end if
    gameSync()
end sub

' "living-room" -> "Living Room"
function tvName(id as String) as String
    if id = "" or id = "default" then return "TV"
    out = ""
    for each w in id.Split("-")
        if w <> "" then out = out + UCase(Left(w, 1)) + Mid(w, 2) + " "
    end for
    return out.Trim()
end function

' ---------- drawing helpers (no "m" in these, so games can call them) ----------

function gRect(p as Object, x as Float, y as Float, w as Float, h as Float, c as String) as Object
    n = p.createChild("Rectangle")
    n.translation = [x, y] : n.width = w : n.height = h : n.color = c
    return n
end function

' A rounded tile (use it for things 60 px and bigger)
function gTile(p as Object, x as Float, y as Float, w as Float, h as Float, c as String) as Object
    n = p.createChild("Poster")
    n.uri = "libpkg:/images/tile.9.png"
    n.translation = [x, y] : n.width = w : n.height = h : n.blendColor = c
    return n
end function

' A picture from images/, tinted with a colour (they are drawn white)
function gPic(p as Object, x as Float, y as Float, w as Float, h as Float, pic as String, c as String) as Object
    n = p.createChild("Poster")
    n.uri = "libpkg:/images/" + pic + ".png"
    n.loadDisplayMode = "scaleToFit"
    n.translation = [x, y] : n.width = w : n.height = h : n.blendColor = c
    return n
end function

function gText(p as Object, x as Float, y as Float, w as Float, h as Float, t as String, size as Integer, c as String, align = "center" as String) as Object
    n = p.createChild("Label")
    n.translation = [x, y] : n.width = w : n.height = h
    n.horizAlign = align : n.vertAlign = "center"
    f = CreateObject("roSGNode", "Font")
    f.uri = "font:BoldSystemFontFile" : f.size = size
    n.font = f
    n.color = c : n.text = t
    return n
end function

' A hollow frame that marks the selected square
function gFrame(p as Object, w as Float, h as Float, t as Float, c as String) as Object
    g = p.createChild("Group")
    gRect(g, 0, 0, w, t, c)
    gRect(g, 0, h - t, w, t, c)
    gRect(g, 0, 0, t, h, c)
    gRect(g, w - t, 0, t, h, c)
    return g
end function

' Moves a [column, row] cursor inside a cols x rows board; wraps round the edges
sub gMove(o as Object, key as String, cols as Integer, rows as Integer)
    if key = "left" then o.cx = (o.cx + cols - 1) mod cols
    if key = "right" then o.cx = (o.cx + 1) mod cols
    if key = "up" then o.cy = (o.cy + rows - 1) mod rows
    if key = "down" then o.cy = (o.cy + 1) mod rows
end sub

function gFill(n as Integer, v as Dynamic) as Object
    a = CreateObject("roArray", n, true)
    for i = 1 to n
        a.Push(v)
    end for
    return a
end function

sub gShuffle(a as Object)
    for i = a.Count() - 1 to 1 step -1
        j = Rnd(i + 1) - 1
        t = a[i] : a[i] = a[j] : a[j] = t
    end for
end sub

function gAbs(x as Dynamic) as Dynamic
    if x < 0 then return -x
    return x
end function

' ---------- a sound-free little palette shared by the games ----------
function gColors() as Object
    return ["0xF2C94CFF", "0x4A9EFFFF", "0x3FB950FF", "0xF85149FF", "0xB57BFFFF", "0xFF9F43FF", "0x2ED3C6FF", "0xFF7AB6FF"]
end function
