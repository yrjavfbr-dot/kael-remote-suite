#!/usr/bin/env python3
"""Visible, consent-based heartbeat agent. No shell or arbitrary command execution."""
import argparse, platform, socket, sys, time
import requests

def main():
    p=argparse.ArgumentParser(description="Kael Remote Suite visible pairing agent")
    p.add_argument("--server",required=True,help="Dashboard base URL")
    p.add_argument("--pair-code",required=True,help="One-time code from dashboard")
    p.add_argument("--name",default=socket.gethostname())
    p.add_argument("--enable-notifications",action="store_true",help="Allow harmless dashboard notifications; prompts for confirmation")
    args=p.parse_args(); base=args.server.rstrip("/")
    print("KAEL REMOTE SUITE — VISIBLE DEVICE AGENT")
    print(f"Server: {base}\nDevice: {args.name}\nOS: {platform.platform()}")
    print("This agent sends device name and periodic online heartbeats.")
    print("It does not provide remote shell, keylogging, screen capture, or hidden control.")
    if input("Type PAIR to approve this device pairing: ").strip()!="PAIR":
        print("Pairing cancelled."); return 2
    enabled=False
    if args.enable_notifications:
        enabled=input("Enable harmless text notifications? Type YES: ").strip()=="YES"
    try:
        r=requests.post(base+"/api/pair",json={"code":args.pair_code,"name":args.name},timeout=10); r.raise_for_status(); data=r.json()
    except requests.RequestException as exc:
        print(f"Pairing failed: {exc}",file=sys.stderr); return 1
    token=data["token"]
    print(f"Paired as {data['device_id']}. Device token (shown once):\n{token}")
    print("Keep this token private. Press Ctrl+C to stop the agent.")
    headers={"Authorization":"Bearer "+token}
    try:
        while True:
            try:
                hb=requests.post(base+"/api/heartbeat",json={"notifications":enabled},headers=headers,timeout=10); hb.raise_for_status()
                if enabled:
                    result=requests.get(base+"/api/notifications",headers=headers,timeout=10); result.raise_for_status()
                    for item in result.json().get("items",[]): print(f"\n[KAEL NOTIFICATION] {item['message']}\a")
            except requests.RequestException as exc: print(f"Connection error: {exc}",file=sys.stderr)
            time.sleep(20)
    except KeyboardInterrupt: print("\nAgent stopped by local operator.")
    return 0

if __name__=="__main__": raise SystemExit(main())
