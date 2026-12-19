' Roku AI Hub: the install-once app. It only knows the hub's address; every screen comes from the hub
' (a component library at http://HUB/roku/lib.zip), so new features never need a new sideload.
'
' Settings are saved on the TV. They can also be set over the network (ECP), for example from the hub:
'   POST http://ROKU_IP:8060/launch/dev?server=http://HUB_IP:8090&screen=living-room
'   POST http://ROKU_IP:8060/input?cmd=refresh     reload the current screen now
'   POST http://ROKU_IP:8060/input?cmd=reload      reload the hub's screens
'   POST http://ROKU_IP:8060/input?cmd=setup       show the hub-address screen
sub Main(args as Dynamic)
    reg = CreateObject("roRegistrySection", "hub")
    saveArgs(reg, args)
    screen = CreateObject("roSGScreen")
    port = CreateObject("roMessagePort")
    screen.SetMessagePort(port)
    scene = screen.CreateScene("Shell")
    screen.Show()
    scene.screenName = regRead(reg, "screen", "default")
    scene.server = regRead(reg, "server", "")
    scene.cmd = "start"   ' with no saved hub, setting server to "" changes nothing, so start explicitly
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
            if info.cmd <> invalid then scene.cmd = info.cmd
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
