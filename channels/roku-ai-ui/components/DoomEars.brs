sub init()
    m.top.functionName = "listen"
end sub

' The hub answers as soon as Doom makes a sound: "<number of the last sound> <name>:<volume 0-127> ..."
sub listen()
    ut = CreateObject("roUrlTransfer")
    port = CreateObject("roMessagePort")
    ut.SetMessagePort(port)
    ut.EnableFreshConnection(false)
    last = "-1"
    failed = 0
    while not m.top.quit and failed < 20
        ut.SetUrl(m.top.url + last)
        text = ""
        if ut.AsyncGetToString() then
            msg = wait(8000, port)
            if type(msg) = "roUrlEvent" then
                if msg.GetResponseCode() = 200 then text = msg.GetString()
            else
                ut.AsyncCancel()
            end if
        end if
        if text = "" then
            failed = failed + 1
            sleep(500)
        else
            failed = 0
            cut = Instr(1, text, " ")
            if cut = 0 then
                last = text
            else
                last = Left(text, cut - 1)
                m.top.heard = Mid(text, cut + 1)
            end if
        end if
    end while
end sub
