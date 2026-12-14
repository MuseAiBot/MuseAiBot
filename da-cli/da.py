#!/usr/bin/env python3
"""da - DeviantArt terminal app for @fedpromptly. No browser, no screenshots.
Commands print one-line JSON so an agent reads counts, not pages.
Auth: register app at deviantart.com/developers/register, redirect http://localhost:8080/callback
Env: DA_CLIENT_ID, DA_CLIENT_SECRET. Token cached ~/.config/da/token.json (0600).
"""
import argparse, json, os, sys, urllib.parse, urllib.request, urllib.error, mimetypes, uuid, time
API="https://www.deviantart.com/api/v1/oauth2"
CFG=os.path.expanduser("~/.config/da"); TOK=os.path.join(CFG,"token.json")
WIKI="https://www.fedpromptly.com/wiki"
GAME_TAGS=["fed13","fed13rpg","gameart","gamedev","indiedev","rpg"]
def out(x): print(json.dumps(x,ensure_ascii=False))
def creds():
    i,s=os.environ.get("DA_CLIENT_ID"),os.environ.get("DA_CLIENT_SECRET")
    if not i or not s: out({"ok":False,"error":"set DA_CLIENT_ID and DA_CLIENT_SECRET (deviantart.com/developers/register)"}); sys.exit(2)
    return i,s
def req(method,path,data=None,files=None,auth=True):
    url=API+path; headers={"User-Agent":"da-cli/1.0"}
    body=None
    if auth:
        t=token(); url+=("?" if "?" not in url else "&")+"access_token="+urllib.parse.quote(t)
    if files:
        b="----da"+uuid.uuid4().hex; parts=[]
        for k,v in (data or {}).items():
            if isinstance(v,list):
                for x in v: parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}[]"\r\n\r\n{x}\r\n'.encode())
            else: parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        for k,p in files.items():
            ct=mimetypes.guess_type(p)[0] or "application/octet-stream"
            parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{os.path.basename(p)}"\r\nContent-Type: {ct}\r\n\r\n'.encode()+open(p,"rb").read()+b"\r\n")
        body=b"".join(parts)+f"--{b}--\r\n".encode(); headers["Content-Type"]=f"multipart/form-data; boundary={b}"
    elif data is not None:
        flat=[]
        for k,v in data.items():
            if isinstance(v,list): flat += [(k+"[]",x) for x in v]
            elif v is not None: flat.append((k,str(v).lower() if isinstance(v,bool) else v))
        body=urllib.parse.urlencode(flat).encode(); headers["Content-Type"]="application/x-www-form-urlencoded"
    r=urllib.request.Request(url,data=body,headers=headers,method=method)
    try:
        with urllib.request.urlopen(r,timeout=60) as resp: return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        out({"ok":False,"status":e.code,"error":e.read().decode()[:500]}); sys.exit(1)
def save(t):
    os.makedirs(CFG,exist_ok=True); t["saved_at"]=int(time.time())
    fd=os.open(TOK,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600); os.write(fd,json.dumps(t).encode()); os.close(fd)
def token():
    if not os.path.exists(TOK): out({"ok":False,"error":"not logged in: run da auth"}); sys.exit(2)
    t=json.load(open(TOK))
    if time.time()-t.get("saved_at",0) > t.get("expires_in",3600)-120 and t.get("refresh_token"):
        i,s=creds(); q=urllib.parse.urlencode({"client_id":i,"client_secret":s,"grant_type":"refresh_token","refresh_token":t["refresh_token"]})
        t=json.loads(urllib.request.urlopen("https://www.deviantart.com/oauth2/token?"+q,timeout=30).read()); save(t)
    return t["access_token"]
def cmd_auth(a):
    i,s=creds(); scope="browse user stash publish comment collection gallery note message feed"
    print("Open:\nhttps://www.deviantart.com/oauth2/authorize?"+urllib.parse.urlencode(
      {"response_type":"code","client_id":i,"redirect_uri":"http://localhost:8080/callback","scope":scope}))
    code=input("Paste code from redirect URL: ").strip()
    q=urllib.parse.urlencode({"client_id":i,"client_secret":s,"grant_type":"authorization_code","code":code,"redirect_uri":"http://localhost:8080/callback"})
    t=json.loads(urllib.request.urlopen("https://www.deviantart.com/oauth2/token?"+q,timeout=30).read()); save(t); out({"ok":True,"logged_in":True})
def tags30(extra):
    t=list(dict.fromkeys(GAME_TAGS+[x.strip().lower().lstrip("#") for x in extra if x.strip()]))
    return t[:30]
def main():
    p=argparse.ArgumentParser(prog="da"); sub=p.add_subparsers(dest="c",required=True)
    sub.add_parser("auth"); sub.add_parser("whoami"); sub.add_parser("space")
    d=sub.add_parser("drafts"); d.add_argument("--limit",type=int,default=24)
    s=sub.add_parser("submit"); s.add_argument("file"); s.add_argument("--title",required=True)
    s.add_argument("--desc",default=""); s.add_argument("--tags",default=""); s.add_argument("--publish",action="store_true")
    pub=sub.add_parser("publish"); pub.add_argument("itemid",type=int); pub.add_argument("--tags",default="")
    j=sub.add_parser("journal"); j.add_argument("--title",required=True); j.add_argument("--body",required=True)
    g=sub.add_parser("gallery"); g.add_argument("username",nargs="?",default="fedpromptly"); g.add_argument("--limit",type=int,default=24); g.add_argument("--offset",type=int,default=0)
    f=sub.add_parser("fave"); f.add_argument("deviationid")
    c=sub.add_parser("comment"); c.add_argument("deviationid"); c.add_argument("body")
    e=sub.add_parser("edit"); e.add_argument("deviationid"); e.add_argument("--title"); e.add_argument("--desc"); e.add_argument("--tags",default="")
    w=sub.add_parser("whofaved"); w.add_argument("deviationid")
    a=p.parse_args()
    if a.c=="auth": cmd_auth(a)
    elif a.c=="whoami": out(req("GET","/user/whoami"))
    elif a.c=="space": out(req("GET","/stash/space"))
    elif a.c=="drafts":
        r=req("GET",f"/stash/delta?limit={a.limit}")
        out({"ok":True,"count":len(r.get("entries",[])),"has_more":r.get("has_more"),
             "items":[{"itemid":e.get("itemid"),"title":e.get("metadata",{}).get("title")} for e in r.get("entries",[])]})
    elif a.c=="submit":
        desc=(a.desc+"\n\n"+WIKI).strip()
        r=req("POST","/stash/submit",{"title":a.title,"artist_comments":desc,"tags":tags30(a.tags.split(","))},{"file":a.file})
        out({"ok":True,"itemid":r.get("itemid"),"stash_url":r.get("url")})
        if a.publish and r.get("itemid"):
            out(req("POST","/stash/publish",{"itemid":r["itemid"],"is_mature":False,"tags":tags30(a.tags.split(","))}))
    elif a.c=="publish": out(req("POST","/stash/publish",{"itemid":a.itemid,"is_mature":False,"tags":tags30(a.tags.split(","))}))
    elif a.c=="journal": out(req("POST","/deviation/journal/create",{"title":a.title,"body":a.body+"\n\n"+WIKI}))
    elif a.c=="gallery":
        r=req("GET",f"/gallery/all?username={a.username}&limit={a.limit}&offset={a.offset}")
        out({"ok":True,"count":len(r.get("results",[])),"has_more":r.get("has_more"),
             "items":[{"id":x["deviationid"],"title":x["title"],"url":x["url"],"faves":x.get("stats",{}).get("favourites")} for x in r.get("results",[])]})
    elif a.c=="fave": out(req("POST",f"/collections/fave?deviationid={a.deviationid}",{}))
    elif a.c=="comment": out(req("POST",f"/comments/post/deviation/{a.deviationid}",{"body":a.body}))
    elif a.c=="edit":
        data={}
        if a.title: data["title"]=a.title
        if a.desc: data["description"]=a.desc+"\n\n"+WIKI
        if a.tags: data["tags"]=tags30(a.tags.split(","))
        out(req("POST",f"/deviation/edit/{a.deviationid}",data))
    elif a.c=="whofaved":
        r=req("GET",f"/deviation/whofaved?deviationid={a.deviationid}")
        out({"ok":True,"users":[x.get("user",{}).get("username") for x in r.get("results",[])]})
if __name__=="__main__": main()
