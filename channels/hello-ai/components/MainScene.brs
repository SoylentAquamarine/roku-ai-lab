sub init()
    di = CreateObject("roDeviceInfo")
    v = di.GetOSVersion()
    m.top.findNode("info").text = di.GetModelDisplayName() + "  |  Roku OS " + v.major + "." + v.minor + "." + v.revision
    dt = CreateObject("roDateTime")
    dt.ToLocalTime()
    m.top.findNode("clock").text = "Started " + dt.AsDateString("long-date") + " at " + Right("0" + dt.GetHours().ToStr(), 2) + ":" + Right("0" + dt.GetMinutes().ToStr(), 2)
end sub