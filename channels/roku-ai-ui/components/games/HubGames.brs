' Games that run on the hub: the shared adventure and trivia ("story" screens: text, players, choices) and chess.
' Every TV asks the hub for the current view about once a second, so several TVs (and phones, at /play/) can be in
' the same game. Hub side: hub/game_hub.py.

' ==================== story screen: Cluck and Dagger (rpg), Pecking Order (trivia) ====================
' View from the hub: { title, status, scene, log, players: [{name, detail, hp, max, turn, you}], foes: [{name, hp, max}],
'   choices: [{id, label}], key: changes when the choices are new, wait: "" or who we're waiting for, seconds }
function stNew(id as String, title as String) as Object
    return { title: title, online: true, id: id, start: stStart, key: stKey, tick: stTick, data: stData, choose: stChoose, side: stSide, focus: stFocus, stage: stStage }
end function

sub stStart()
    gTile(m.canvas, 96, 176, 1130, 548, "0x33402AF0")
    m.scene = gText(m.canvas, 130, 196, 1062, 330, "Connecting to the hub...", 34, "0xFFFFFFFF", "left")
    m.scene.wrap = true : m.scene.vertAlign = "top" : m.scene.maxLines = 7
    m.room = m.canvas.createChild("Group")
    m.room.translation = [130, 190]
    m.roomName = "" : m.roomPic = ""
    gRect(m.canvas, 130, 540, 1062, 2, "0x7A5433FF")
    m.log = gText(m.canvas, 130, 552, 1062, 164, "", 26, "0xF3DDB3FF", "left")
    m.log.wrap = true : m.log.vertAlign = "top" : m.log.maxLines = 4
    m.status = gText(m.canvas, 96, 120, 1728, 50, "", 28, "0xF2C94CFF", "left")
    m.people = m.canvas.createChild("Group")
    m.people.translation = [1250, 176]
    m.wait = gText(m.canvas, 96, 740, 1728, 230, "", 36, "0xF3DDB3FF")
    m.opts = m.canvas.createChild("Group")
    m.opts.translation = [96, 744]
    m.choices = [] : m.tiles = [] : m.sel = 0 : m.shownKey = "" : m.sidePic = ""
    m.sent = false
    m.speed = 1.0
    m.ask = { cmd: "join", args: {} }
end sub

' The adventure's room: a strip of wall and floor with the heroes on the left and the monsters on the right. The text
' moves down to make room for it.
sub stStage(d as Object)
    room = ""
    if d.room <> invalid then room = d.room
    if room <> m.roomName then
        m.roomName = room
        m.scene.translation = [130, 196] : m.scene.height = 330 : m.scene.font.size = 34 : m.scene.maxLines = 7
        if room <> "" then
            m.scene.translation = [130, 346] : m.scene.height = 190 : m.scene.font.size = 27 : m.scene.maxLines = 6
        end if
    end if
    pic = room + FormatJson(d.players) + FormatJson(d.foes)
    if pic = m.roomPic then return
    m.roomPic = pic
    m.room.removeChildrenIndex(m.room.getChildCount(), 0)
    if room = "" then return
    p = m.room.createChild("Poster")
    p.uri = "libpkg:/images/" + room + ".jpg"
    p.width = 1062 : p.height = 150
    x = 30
    for each h in d.players
        if h.pic <> "" then
            n = gPic(m.room, x, 40, 104, 104, h.pic, "0xFFFFFFFF")
            if h.hp <= 0 then n.opacity = 0.35
            x = x + 116
        end if
    end for
    x = 1032
    for each f in d.foes
        w = 104
        if f.boss = true then w = 146
        x = x - w
        gPic(m.room, x, 146 - w, w, w, f.pic, "0xFFFFFFFF")
        x = x - 16
    end for
end sub

sub stTick()
    if m.ask = invalid then m.ask = { cmd: "view", args: {} }
end sub

sub stData(d as Object)
    if d.error <> invalid then
        m.status.text = "The hub didn't answer: " + d.error
        return
    end if
    m.sent = false
    st = d.status
    if d.seconds <> invalid and d.seconds > 0 then st = st + "   ·   " + d.seconds.ToStr() + " s"
    m.status.text = st
    m.scene.text = d.scene
    m.log.text = d.log
    m.wait.text = d.wait
    m.stage(d)
    m.side(d)
    if d.key <> m.shownKey then
        m.shownKey = d.key
        m.choices = d.choices
        m.sel = 0
        m.opts.removeChildrenIndex(m.opts.getChildCount(), 0)
        m.tiles = []
        if m.choices.Count() > 0 then m.noise.Push("cluck")
        for i = 0 to m.choices.Count() - 1
            x = (i mod 3) * 584 : y = (i \ 3) * 116
            t = gTile(m.opts, x, y, 560, 102, "0x6B4A2FFF")
            l = gText(m.opts, x + 24, y, 512, 102, m.choices[i].label, 30, "0xFFFFFFFF")
            l.wrap = true : l.maxLines = 2
            m.tiles.Push(t)
        end for
        m.focus()
    end if
end sub

sub stFocus()
    for i = 0 to m.tiles.Count() - 1
        c = "0x6B4A2FFF"
        if i = m.sel then c = "0xB5322AFF"
        if m.sent and i = m.sel then c = "0x3FB950FF"
        m.tiles[i].blendColor = c
    end for
end sub

sub stSide(d as Object)
    pic = FormatJson(d.players) + FormatJson(d.foes)
    if pic = m.sidePic then return
    if m.sidePic <> invalid and m.sidePic <> "" and d.foes.Count() > 0 then m.noise.Push("hit")
    m.sidePic = pic
    m.people.removeChildrenIndex(m.people.getChildCount(), 0)
    y = 0
    for each set in [{ list: d.players, bar: "0x3FB950FF" }, { list: d.foes, bar: "0xF85149FF" }]
        for each p in set.list
            if y < 500 then
                c = "0x4A3524FF"
                if p.turn = true then c = "0x8F5327FF"
                gTile(m.people, 0, y, 574, 72, c)
                name = p.name
                if p.you = true then name = "You"
                x = 22
                if p.pic <> invalid and p.pic <> "" then
                    gPic(m.people, 10, y + 6, 66, 60, p.pic, "0xFFFFFFFF")
                    x = 88
                end if
                gText(m.people, x, y + 2, 322 - x, 40, name, 26, "0xFFFFFFFF", "left")
                gText(m.people, 322, y + 2, 230, 40, p.detail, 22, "0xF3DDB3FF", "right")
                if p.max > 0 then
                    gRect(m.people, x, y + 48, 552 - x, 10, "0x241810FF")
                    part = p.hp / p.max
                    if part > 0 then gRect(m.people, x, y + 48, (552 - x) * part, 10, set.bar)
                end if
                y = y + 80
            end if
        end for
        y = y + 8
    end for
end sub

sub stChoose()
    if m.sent or m.sel >= m.choices.Count() then return
    m.sent = true
    m.focus()
    m.ask = { cmd: "act", args: { choice: m.choices[m.sel].id, key: m.shownKey } }
end sub

sub stKey(k as String)
    n = m.choices.Count()
    if n = 0 then return
    if k = "OK" then
        m.choose()
        return
    end if
    if k = "left" and m.sel > 0 then m.sel = m.sel - 1
    if k = "right" and m.sel < n - 1 then m.sel = m.sel + 1
    if k = "up" and m.sel > 2 then m.sel = m.sel - 3
    if k = "down" and m.sel + 3 < n then m.sel = m.sel + 3
    m.focus()
end sub

' ==================== Chess ====================
' View: { board: 64 letters (a8 first, "." empty, capitals white), you: "w"/"b"/"", moves: ["e2e4", ...] when it's
'   your turn, last: "e7e5", status, choices, key }
function chNew() as Object
    return { title: "Barnyard Chess", online: true, start: chStart, key: chKey, tick: stTick, data: chData, paint: chPaint, square: chSquare, fresh: chFresh }
end function

sub chStart()
    m.sz = 104 : m.x0 = 544 : m.y0 = 134
    m.sq = [] : m.pcs = [] : m.shown = gFill(64, "") : m.tint = gFill(64, "")
    for i = 0 to 63
        x = m.x0 + (i mod 8) * m.sz : y = m.y0 + (i \ 8) * m.sz
        m.sq.Push(gRect(m.canvas, x, y, m.sz, m.sz, "0x000000FF"))
        p = gPic(m.canvas, x + 6, y + 6, m.sz - 12, m.sz - 12, "chess-p", "0xFFFFFFFF")
        p.visible = false
        m.pcs.Push(p)
    end for
    m.frame = gFrame(m.canvas, m.sz, m.sz, 7, "0xF2C94CFF")
    gTile(m.canvas, 1396, 116, 460, 440, "0x33402AF0")
    m.say = gText(m.canvas, 1420, 134, 420, 400, "Connecting to the hub...", 34, "0xFFFFFFFF", "left")
    m.say.wrap = true : m.say.vertAlign = "top"
    m.menu = m.canvas.createChild("Group")
    m.menu.translation = [560, 300]
    m.cx = 4 : m.cy = 6 : m.from = ""
    m.board = "" : m.you = "w" : m.legal = [] : m.last = ""
    m.choices = [] : m.tiles = [] : m.sel = 0 : m.shownKey = ""
    m.paint()
    m.speed = 1.0
    m.ask = { cmd: "join", args: {} }
end sub

' Board square under the cursor or grid place i, as "e4". Black sees the board turned round.
function chSquare(i as Integer) as String
    if m.you = "b" then i = 63 - i
    return Mid("abcdefgh", (i mod 8) + 1, 1) + (8 - i \ 8).ToStr()
end function

sub chPaint()
    marks = {}
    if Len(m.last) >= 4 then
        marks[Left(m.last, 2)] = "0x8A7A35FF" : marks[Mid(m.last, 3, 2)] = "0x8A7A35FF"
    end if
    for each mv in m.legal
        if m.from <> "" and Left(mv, 2) = m.from then marks[Mid(mv, 3, 2)] = "0x3F9A5AFF"
    end for
    if m.from <> "" then marks[m.from] = "0xC9A227FF"
    for i = 0 to 63
        name = m.square(i)
        c = "0xB98A52FF"
        if ((i mod 8) + (i \ 8)) mod 2 = 1 then c = "0x6B4A2FFF"
        if marks.DoesExist(name) then c = marks[name]
        if m.tint[i] <> c then           ' (a real Roku gives node colours back as numbers, so remember them here)
            m.tint[i] = c
            m.sq[i].color = c
        end if
        k = i
        if m.you = "b" then k = 63 - i
        p = "."
        if m.board <> "" then p = Mid(m.board, k + 1, 1)
        if p <> m.shown[i] then
            m.shown[i] = p
            m.pcs[i].visible = (p <> ".")
            if p <> "." then
                m.pcs[i].uri = "libpkg:/images/chess-" + LCase(p) + ".png"
                c = "0x1A1310FF"
                if Asc(p) < 97 then c = "0xFFF6E0FF"
                m.pcs[i].blendColor = c
            end if
        end if
    end for
    m.frame.translation = [m.x0 + m.cx * m.sz, m.y0 + m.cy * m.sz]
end sub

sub chData(d as Object)
    if d.error <> invalid then
        m.say.text = "The hub didn't answer: " + d.error
        return
    end if
    m.say.text = d.status
    changed = (d.board <> m.board or d.you <> m.you or d.last <> m.last)
    m.board = d.board : m.you = d.you : m.last = d.last : m.legal = d.moves
    if changed then
        m.from = ""
        m.paint()
    end if
    if d.key <> m.shownKey then
        m.shownKey = d.key
        m.choices = d.choices
        m.fresh()
    end if
end sub

sub chFresh()
    m.sel = 0 : m.tiles = []
    m.menu.removeChildrenIndex(m.menu.getChildCount(), 0)
    for i = 0 to m.choices.Count() - 1
        c = "0x6B4A2FFF"
        if i = 0 then c = "0xB5322AFF"
        m.tiles.Push(gTile(m.menu, 0, i * 104, 800, 92, c))
        gText(m.menu, 0, i * 104, 800, 92, m.choices[i].label, 34, "0xFFFFFFFF")
    end for
end sub

sub chKey(k as String)
    n = m.choices.Count()
    if n > 0 then
        if k = "OK" then
            m.ask = { cmd: "act", args: { choice: m.choices[m.sel].id, key: m.shownKey } }
            return
        end if
        if k = "up" and m.sel > 0 then m.sel = m.sel - 1
        if k = "down" and m.sel < n - 1 then m.sel = m.sel + 1
        for i = 0 to n - 1
            c = "0x6B4A2FFF"
            if i = m.sel then c = "0xB5322AFF"
            m.tiles[i].blendColor = c
        end for
        return
    end if
    if k = "OK" then
        here = m.square(m.cy * 8 + m.cx)
        if m.from <> "" then
            for each mv in m.legal
                if Left(mv, 4) = m.from + here then
                    m.legal = [] : m.from = ""
                    m.say.text = "..."
                    m.ask = { cmd: "act", args: { choice: Left(mv, 4), key: m.shownKey } }
                    m.paint()
                    return
                end if
            end for
        end if
        m.from = ""
        for each mv in m.legal
            if Left(mv, 2) = here then m.from = here
        end for
    else
        gMove(m, k, 8, 8)
    end if
    m.paint()
end sub
