sub init()
    m.top.functionName = "doRequest"
end sub

sub doRequest()
    ut = CreateObject("roUrlTransfer")
    port = CreateObject("roMessagePort")
    ut.SetMessagePort(port)
    url = m.top.url
    if m.top.note <> "" then url = url + "?m=" + ut.Escape(m.top.note)
    ut.SetUrl(url)
    ut.RetainBodyOnError(true)
    if not ut.AsyncGetToString() then
        m.top.result = { ok: false, error: "couldn't start the request" }
        return
    end if
    msg = wait(8000, port)
    if type(msg) <> "roUrlEvent" then
        ut.AsyncCancel()
        m.top.result = { ok: false, error: "no answer" }
        return
    end if
    code = msg.GetResponseCode()
    if code <> 200 then
        reason = msg.GetFailureReason()
        if code > 0 then reason = "HTTP " + code.ToStr()
        m.top.result = { ok: false, error: reason }
        return
    end if
    data = ParseJson(msg.GetString())
    if data = invalid then
        m.top.result = { ok: false, error: "the answer wasn't JSON" }
    else
        m.top.result = { ok: true, data: data }
    end if
end sub
