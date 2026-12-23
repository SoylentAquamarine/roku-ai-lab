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
    m.sounds = {}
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
    if id = "highlow" then return hlNew()
    if id = "poker" then return pkNew()
    if id = "solitaire" then return slNew()
    if id = "goats" then
        if m.gLobby then return stNew("goats", "Crazy Goats")     ' the front desk and lobby are story screens
        return tbNew("Crazy Goats")
    end if
    if id = "decks" then return dkNew()
    if id = "chess" then return chNew()
    if id = "rpg" then return stNew("rpg", "Cluck and Dagger")
    if id = "trivia" then return stNew("trivia", "Pecking Order")
    return invalid
end function

' For every game: the goal in one line, and what the buttons do (Play, Replay and Back are added by the host)
function gameHelp() as Object
    h = {}
    h["invaders"] = ["Shoot every hen before they reach the ground, and mind the falling eggs", "Left / Right: drive   ·   OK: fire corn"]
    h["rpg"] = ["Clear nine rooms together and beat the boss in the last one", "Arrows: pick   ·   OK: choose"]
    h["trivia"] = ["Answer before the time runs out; quick answers score more", "Arrows: pick   ·   OK: answer"]
    h["chess"] = ["Trap the other king", "Arrows: move   ·   OK: pick up a piece, OK again: put it down"]
    h["snake"] = ["Eat the corn, grow the parade, don't hit the fence or your own ducklings", "Arrows: steer mother duck"]
    h["2048"] = ["Join equal eggs until you make a 2048 egg", "Arrows: roll every egg that way"]
    h["blocks"] = ["Fill a whole row to clear it; don't let the crate fill up", "Left / Right: move   ·   Up: turn   ·   Down: faster   ·   OK: drop"]
    h["bricks"] = ["Knock out every board and keep the goat in the air", "Left / Right: move the straw bed   ·   OK: launch"]
    h["fly"] = ["Fly through the gaps between the posts", "OK or Up: flap"]
    h["maze"] = ["You're a lost cow: find the red barn", "Up / Down: walk   ·   Left / Right: turn   ·   OK: map"]
    h["echo"] = ["Watch the animals light up, then repeat the same order", "Arrows: press that animal"]
    h["pairs"] = ["Find all twelve matching pairs", "Arrows: move   ·   OK: turn a card over"]
    h["mines"] = ["Dig up every square without waking a skunk; numbers count the skunks around them", "OK: dig, or clear around a number   ·   * or >>: flag"]
    h["boxes"] = ["Push every hay bale onto a green spot; you can't pull", "Arrows: walk and push   ·   OK: undo"]
    h["lights"] = ["Turn every window dark; each one also flips the windows beside it", "Arrows: move   ·   OK: switch"]
    h["word"] = ["Guess the five-letter word in six tries. Green: right place. Yellow: wrong place", "Arrows: pick a letter   ·   OK: type it   ·   <<: delete"]
    h["four"] = ["Get four cows in a row before the TV gets four pigs", "Left / Right: pick a column   ·   OK: drop a cow"]
    h["reversi"] = ["Trap black sheep between white ones to turn them white; most sheep wins", "Arrows: move   ·   OK: place on a dot"]
    h["blackjack"] = ["Get closer to 21 than the fox without going over", "Left / Right: choose   ·   OK: do it"]
    h["highlow"] = ["Guess if the next card is higher or lower. Aces are low, ties count for you", "Up: higher   ·   Down: lower"]
    h["poker"] = ["Keep your best cards and draw the rest; a pair of jacks or better wins", "Arrows: move   ·   OK: keep a card, or Draw"]
    h["solitaire"] = ["Build each suit from ace to king at the top right", "OK: pick up, put down   ·   OK twice: send it where it fits   ·   >>: deal"]
    h["goats"] = ["Match the suit or the number; first one out of cards wins; eights are wild", "Left / Right: pick a card   ·   OK: play it   ·   Up: draw"]
    h["decks"] = ["One deck for every card game, on every TV", "Left / Right: look   ·   OK: use this deck"]
    return h
end function

sub startGame(id as String)
    m.gameId = id
    m.gLevel = 1
    m.gLobby = true
    m.mode = "game"
    m.refreshTimer.control = "stop"      ' no home-screen redraws while playing
    m.gGroup.visible = true
    m.top.findNode("gBack").visible = true      ' at night the game is see-through: black behind it, not the menu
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
    m.game.cards = m.top.server + "/cards/" + m.deck + "/"
    m.game.held = ""
    m.game.over = false
    m.game.speed = 0
    m.game.scoreText = ""
    m.game.ask = invalid
    m.game.noise = []
    soundsReady(["tick", "tap", "win", "lose"])
    soundsReady(gameSounds(m.gameId))
    ' the familiar name of the game, in brackets after ours
    kinds = { "invaders": "Space Shooter", "rpg": "Turn-Based RPG", "trivia": "Trivia", "chess": "Chess", "snake": "Snake", "2048": "Number Merge", "blocks": "Falling Blocks", "bricks": "Brick Breaker", "fly": "Flappy Flyer", "maze": "3D Maze", "echo": "Memory Lights", "pairs": "Memory Match", "mines": "Minesweeper", "boxes": "Sokoban", "lights": "Light Switches", "word": "Word Guess", "four": "Four in a Row", "reversi": "Reversi", "goats": "Crazy Eights", "solitaire": "Klondike", "poker": "Video Poker", "blackjack": "Blackjack", "highlow": "Higher or Lower" }
    big = m.game.title
    if kinds[m.gameId] <> invalid then big = big + "  (" + kinds[m.gameId] + ")"
    m.top.findNode("gTitle").text = big
    gameHints()
    m.game.start()
    gameSync()
end sub

sub gameHints()
    help = gameHelp()[m.gameId]            ' [what the game is about, what the buttons do]
    m.top.findNode("gGoal").text = help[0]
    keys = help[1] + "   ·   Play: pause   ·   Replay: restart   ·   Back: leave"
    if m.game.online = true then
        keys = help[1] + "   ·   Back: leave"
        if m.gLobby then keys = "Arrows: pick   ·   OK: choose   ·   Back: leave"
    end if
    m.top.findNode("gHint").text = keys
end sub

sub stopGame()
    m.gTimer.control = "stop"
    if m.game <> invalid and m.game.online = true then
        gameSend({ cmd: "leave", args: {} })
    end if
    m.game = invalid
    m.gCanvas.removeChildrenIndex(m.gCanvas.getChildCount(), 0)
    m.gGroup.visible = false
    m.top.findNode("gBack").visible = false
    m.mode = "dashboard"
    m.keys.setFocus(true)
    fetchScreen()
    m.refreshTimer.control = "start"
end sub

' After every call into a game: show its score, change the timer, send its question to the hub, show the end panel.
sub gameSync()
    g = m.game
    if g = invalid then return
    for each name in g.noise
        sound(name)
    end for
    g.noise = []
    sc = m.top.findNode("gScore")
    if sc.text <> g.scoreText then sc.text = g.scoreText
    if g.over = true and not m.gEnded then
        m.gEnded = true
        m.gTimer.control = "stop"
        m.gSpeed = 0
        if g.won = true or g.nextLevel <> invalid then sound("win") else sound("lose")
        again = "OK" + Chr(10) + "Play again"
        if g.nextLevel <> invalid then again = "OK" + Chr(10) + "Next level"
        gamePanel(g.overText, again + Chr(10) + Chr(10) + "Back" + Chr(10) + "Leave", g.won = true or g.nextLevel <> invalid)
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

' Who brings the news in each game, when it's lost or finished; good news comes from the hen
function gameMessenger(id as String, good as Boolean) as String
    if good then return "farm-0"
    who = { "four": "farm-8", "reversi": "farm-6", "mines": "skunk", "blackjack": "farm-3", "word": "owl", "snake": "farm-10" }
    who.Append({ "bricks": "farm-9", "invaders": "hen-0", "fly": "farm-8", "maze": "farm-11", "boxes": "farm-1", "poker": "farm-3" })
    if who[id] <> invalid then return who[id]
    return "farm-9"
end function

sub gamePanel(big as String, small as String, good = false as Boolean)
    m.top.findNode("gPanelBig").text = big
    m.top.findNode("gPanelSmall").text = small
    m.top.findNode("gMessenger").uri = "libpkg:/images/" + gameMessenger(m.gameId, good) + ".png"
    ' blackjack hands start at the left edge, so there the news comes from the right
    x = 0
    if m.gameId = "blackjack" then x = 1284
    m.top.findNode("gNews").translation = [x, 0]
    m.top.findNode("gPanel").visible = true
end sub

' ---------- sounds: WAV files on the hub (/sounds/<name>.wav), at most four at a time ----------

' Fetches them ahead of time: a sound that isn't there yet stays silent
sub soundsReady(names as Object)
    for each name in names
        if m.sounds[name] = invalid then
            n = m.top.createChild("SoundEffect")
            n.volume = 45
            n.uri = m.top.server + "/sounds/" + name + ".wav"
            m.sounds[name] = n
        end if
    end for
end sub

sub sound(name as String, volume = 45 as Integer)
    n = m.sounds[name]
    if n = invalid then
        soundsReady([name])
        return
    end if
    if n.volume <> volume then n.volume = volume
    n.control = "play"
end sub

function gameSounds(id as String) as Object
    a = {
        "invaders": ["pop", "squawk", "splat", "crash", "crow", "oink", "harp", "land"], "fly": ["flap", "pass", "bonk", "crow"],
        "snake": ["quack", "bonk"], "blocks": ["land", "lines", "tick"], "bricks": ["bounce", "crack", "baa"],
        "maze": ["step"], "echo": ["quack", "oink", "moo", "baa"], "2048": ["merge", "push"], "mines": ["dig", "spray"],
        "boxes": ["push", "step"], "pairs": ["flip", "right", "wrong"], "word": ["right", "wrong"], "lights": ["tap"],
        "four": ["land"], "reversi": ["flip"], "goats": ["flip", "shuffle", "baa"], "solitaire": ["flip", "shuffle"],
        "poker": ["flip", "shuffle", "right"], "blackjack": ["flip", "shuffle"], "highlow": ["flip", "right", "shuffle"],
        "trivia": ["right", "wrong", "cluck"], "rpg": ["hit", "cluck"]
    }[id]
    if a = invalid then return []
    return a
end function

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
                gamePanel("Taking a break", "OK: go on" + Chr(10) + "Replay: restart" + Chr(10) + "Back: leave", true)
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
    ' quiet games click along with the remote, unless the game made its own noise
    if m.game <> invalid and m.game.noise.Count() = 0 and m.game.speed = 0 then
        if key = "OK" then m.game.noise.Push("tap") else m.game.noise.Push("tick")
    end if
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
        if m.gameId = "decks" then
            r.data.base = m.top.server + "/cards/"
            m.deck = r.data.deck
        end if
        ' the hub moves us between the lobby and the card table: those are different screens
        lobby = false
        if r.data.lobby <> invalid then lobby = r.data.lobby
        if m.gLobby <> lobby then
            m.gLobby = lobby
            gameHints()
            if m.gameId = "goats" then
                newGame()
                return
            end if
        end if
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
