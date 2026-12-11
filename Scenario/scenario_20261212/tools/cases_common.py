"""Case-row helper for the 2026-12-12 scenarios."""


def C(p, dom, title, obj, oid, rid, req, std, tool, goal, v=None, src=(), data=None, check=None, ctx=None, req_extra=None):
    d = dict(p=p, dom=dom, title=title, ctx=ctx or title, obj=obj, oid=oid, rid=rid, req=req, std=std, tool=tool,
             goal=goal, v=v or {}, src=list(src))
    if data:
        d["data"] = data
    if check:
        d["check"] = check
    if req_extra:
        d["req_extra"] = req_extra
    return d
