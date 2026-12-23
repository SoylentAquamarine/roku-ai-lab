sub init()
    m.top.functionName = "doRequest"
end sub

sub doRequest()
    r = request(m.top.url)
    if r.code = 404 and m.top.fallbackUrl <> "" then r = request(m.top.fallbackUrl)
    if r.code = 200 then
        data = ParseJson(r.body)
        if data <> invalid then
            m.top.result = { ok: true, data: data }
        else
            m.top.result = { ok: false, error: "the server sent something that isn't JSON" }
        end if
    else if r.code > 0 then
        m.top.result = { ok: false, error: "HTTP " + r.code.ToStr(), body: r.body }
    else
        m.top.result = { ok: false, error: r.body }
    end if
end sub

function request(url as String) as Object
    ut = CreateObject("roUrlTransfer")
    port = CreateObject("roMessagePort")
    ut.SetMessagePort(port)
    sep = "?"
    if Instr(1, url, "?") > 0 then sep = "&"
    extra = ""
    if m.top.note <> "" then extra = "&m=" + ut.Escape(m.top.note)
    ut.SetUrl(url + sep + "t=" + CreateObject("roDateTime").AsSeconds().ToStr() + extra)
    ut.RetainBodyOnError(true)
    if m.top.method = "POST" then
        ut.SetRequest("POST")
        ut.AddHeader("Content-Type", "application/json")
        started = ut.AsyncPostFromString(m.top.body)
    else
        started = ut.AsyncGetToString()
    end if
    if not started then return { code: -1, body: "couldn't start the request" }
    waitMs = 10000
    if m.top.method = "POST" then waitMs = 60000
    if m.top.seconds > 0 then waitMs = m.top.seconds * 1000
    msg = wait(waitMs, port)
    if type(msg) = "roUrlEvent" then
        code = msg.GetResponseCode()
        if code < 0 then return { code: -1, body: "can't reach the server (" + msg.GetFailureReason() + ")" }
        return { code: code, body: msg.GetString() }
    end if
    ut.AsyncCancel()
    return { code: -1, body: "the server didn't answer in time" }
end function