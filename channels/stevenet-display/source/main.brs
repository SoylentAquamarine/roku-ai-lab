' SteveNet Display: a heads-up display that pulls a JSON "screen" from a home server.
' Settings (kept on the Roku between launches) can be set by ECP:
'   POST http://ROKU_IP:8060/launch/dev?server=http://HUB:8090&screen=living-room
'   POST http://ROKU_IP:8060/input?cmd=refresh        (reload now, while the app is open)
sub Main(args as Dynamic)
    reg = CreateObject("roRegistrySection", "display")
    saveArgs(reg, args)
    screen = CreateObject("roSGScreen")
    port = CreateObject("roMessagePort")
    screen.SetMessagePort(port)
    scene = screen.CreateScene("MainScene")
    screen.Show()
    scene.screenName = regRead(reg, "screen", "default")
    scene.server = regRead(reg, "server", "")
    input = CreateObject("roInput")
    input.SetMessagePort(port)
    while true
        msg = wait(0, port)
        t = type(msg)
        if t = "roSGScreenEvent" then
            if msg.IsScreenClosed() then return
        else if t = "roInputEvent" then
            info = msg.GetInfo()
            if saveArgs(reg, info) then
                scene.screenName = regRead(reg, "screen", "default")
                scene.server = regRead(reg, "server", "")
            end if
            if info.cmd <> invalid and info.cmd = "refresh" then scene.refreshNow = true
        end if
    end while
end sub

function saveArgs(reg as Object, a as Dynamic) as Boolean
    changed = false
    if a = invalid then return false
    for each k in ["server", "screen"]
        if a[k] <> invalid and a[k] <> "" then
            reg.Write(k, a[k])
            changed = true
        end if
    end for
    if changed then reg.Flush()
    return changed
end function

function regRead(reg as Object, k as String, d as String) as String
    if reg.Exists(k) then return reg.Read(k)
    return d
end function