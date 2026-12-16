#!/usr/bin/env python3
"""Starter PCB placement for 3D viewing ONLY.
PLACEHOLDER outline 220x50mm (~photo aspect) - NOT real dimensions.
No routing. Donor measurements required before any real layout.
"""
import csv, os
import pcbnew
from pcbnew import VECTOR2I, FromMM

PROJ = os.path.dirname(os.path.abspath(__file__))
FP_ROOT = "/usr/share/kicad/footprints"
board = pcbnew.BOARD()
W, H = 220.0, 50.0

def pt(x, y): return VECTOR2I(FromMM(x), FromMM(y))

# --- placeholder outline ---
for (x1,y1,x2,y2) in [(0,0,W,0),(W,0,W,H),(W,H,0,H),(0,H,0,0)]:
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(x1,y1)); s.SetEnd(pt(x2,y2))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(FromMM(0.15))
    board.Add(s)

def silk_text(txt, x, y, size=2.2, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt); t.SetPosition(pt(x,y)); t.SetLayer(layer)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
    t.SetTextThickness(FromMM(0.3))
    board.Add(t)

def silk_rect(x1,y1,x2,y2,label=None):
    for (a,b,c,d) in [(x1,y1,x2,y1),(x2,y1,x2,y2),(x2,y2,x1,y2),(x1,y2,x1,y1)]:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(a,b)); s.SetEnd(pt(c,d))
        s.SetLayer(pcbnew.F_SilkS); s.SetWidth(FromMM(0.25))
        board.Add(s)
    if label: silk_text(label,(x1+x2)/2,(y1+y2)/2,2.0)

silk_text("PLACEHOLDER OUTLINE - NOT FINAL - DONOR MEASUREMENTS REQUIRED", W/2, 3.2, 2.4)
silk_text("PS Portal carrier - placement/3D starter - NO ROUTING", W/2, H-2.8, 1.8)
silk_text("connector positions ESTIMATED FROM PHOTOS - [DONOR] verify", W/2, 6.4, 1.7)

# SoM placeholder 55x40 center
silk_rect(82.5, 6, 137.5, 44)
silk_text("RK3576 SoM 55x40", 110, 22, 2.6)
silk_text("8GB / 64-128GB eMMC", 110, 26.5, 1.8)
silk_text("B2B footprint TBD", 110, 30.5, 1.8)
silk_text("Wi-Fi6 on module -> U.FL", 110, 34.5, 1.6)

# --- photo-estimated connector/contact placement (proportional, NOT measurements) ---
# Front photo: 3 white FPC/ZIF at EACH end (2 stacked at edge + 1 inner lower),
# 2 fine-pitch B2B near center, mounting rings near ends top, spring contacts edges.
def est_label(txt,x,y,size=1.3): silk_text(txt,x,y,size)

# antenna feed/contact zones (teardown: ANT0-Top, ANT1-Left, ANT2-Right in shell)
silk_rect(2,8,20,13);   est_label("ANT1-Left feed [DONOR]",11,10.5,1.2)
silk_rect(200,8,218,13);est_label("ANT2-Right feed [DONOR]",209,10.5,1.2)
silk_rect(96,8,124,13); est_label("ANT0-Top feed [DONOR]",110,10.5,1.2)
silk_text("POWER", 186, 20, 1.8)
silk_text("AUDIO", 40, 45.5, 1.8)
silk_text("microSD [DONOR cutout]", 150, 29.5, 1.4)
silk_text("CONTROLS end (grip FPCs)", 30, 20, 1.3)
silk_text("DISPLAY end (panel FPC)", 190, 45.5, 1.3)
# spring/grounding contact pad rows along edges (contact map [DONOR])
for cx in range(14, 210, 14):
    silk_rect(cx, 1.2, cx+4, 3.2)
    silk_rect(cx, H-3.2, cx+4, H-1.2)
est_label("spring contact pads - contact map [DONOR]", 110, H-5.2, 1.2)

# --- footprints from BOM ---
rows = list(csv.DictReader(open(os.path.join(PROJ,"bom.csv"))))
# representative footprints for parts with none assigned yet (package-class only)
REP = {
 "U5": "Package_DFN_QFN:DHVQFN-20-1EP_2.5x4.5mm_P0.5mm_EP1x3mm",   # TPS61088 boost
 "U6": "Package_DFN_QFN:DFN-10-1EP_2x3mm_P0.5mm_EP0.64x2.4mm",      # TPS62826 buck
 "U7": "Package_DFN_QFN:DFN-10-1EP_2x3mm_P0.5mm_EP0.64x2.4mm",
 "U15":"Package_DFN_QFN:DFN-10-1EP_2.6x2.6mm_P0.5mm_EP1.3x2.2mm",   # TPD4E05 ESD
 "U4": "Package_DFN_QFN:DFN-10-1EP_2x3mm_P0.5mm_EP0.64x2.4mm",      # fuel gauge repr.
 "J3": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",# WP jumper
 # donor connector placeholders: generic FPC/ZIF package-class, position estimated from photos
 "J5": "Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal",  # display FPC est.
 "J6": "Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal",  # controls FPC est.
 "J2": "Connector_FFC-FPC:Hirose_FH12-10S-0.5SH_1x10-1MP_P0.50mm_Horizontal",  # battery flex est.
 "J9": "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical",   # ANT0 feed placeholder
 "J10":"Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical",   # ANT1
 "J11":"Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical",   # ANT2
}
for r in rows:
    if not r["Footprint"] and r["Reference"] in REP:
        r["Footprint"] = REP[r["Reference"]]
    if r["Reference"].startswith("TP"):
        r["Footprint"] = "TestPoint:TestPoint_Pad_D1.0mm"

# explicit placements (x,y,rot) for majors
PLACE = {
 # power cluster right-of-center / right
 "J1":(214,32,270), "U3":(200,32,0), "U1":(206,40,0), "U2":(190,30,0),
 "U5":(178,30,0), "U6":(168,24,0), "U7":(168,36,0), "U4":(190,40,0),
 # bootloader near SoM (left of module)
 "U9":(72,16,0), "J4":(72,30,90), "J3":(66,30,0),
 # controls left
 "U12":(38,14,0), "U13":(52,14,0), "U14":(38,28,0),
 # audio left-bottom / center-left
 "U16":(56,36,0), "U18":(30,40,0), "U19":(64,44,0), "J8":(8,34,0),
 # microSD bottom edge center-right of SoM
 "J7":(150,38,0), "U15":(162,34,0),
 # debug / LEDs
 "J12":(150,12,0), "D1":(160,10,0), "D2":(164,10,0), "D3":(168,10,0),
 "C12":(48,28,0),
 # photo-estimated donor connectors
 "J6":(23,17,90), "J5":(197,17,270), "J2":(70,9,0),
 "J9":(110,10.5,0), "J10":(11,10.5,0), "J11":(209,10.5,0),
}
placed, skipped, with3d = 0, [], 0
passive_i = 0
for r in rows:
    ref, fp = r["Reference"], r["Footprint"]
    if not fp:
        skipped.append(ref); continue
    lib, name = fp.split(":",1)
    path = os.path.join(FP_ROOT, lib + ".pretty")
    mod = pcbnew.FootprintLoad(path, name)
    if mod is None:
        skipped.append(ref+"(load fail)"); continue
    mod.SetReference(ref)
    mod.SetValue(r["Value"][:60])
    if ref in PLACE:
        x,y,rot = PLACE[ref]
    elif ref.startswith("TP"):
        x, y, rot = 145 + 6*int(ref[2:]), 18, 0
    else:  # passives: two tidy rows top/bottom avoiding SoM block
        col = passive_i % 18; row = passive_i // 18
        x = 30 + col*5.4
        if 80 < x < 140: x += 62  # skip SoM zone
        y = 9 + row*5 if row < 2 else 38 + (row-2)*5
        rot = 0; passive_i += 1
    mod.SetPosition(pt(x,y))
    if rot: mod.SetOrientationDegrees(rot)
    board.Add(mod)
    placed += 1
    try:
        if mod.Models(): with3d += 1
    except Exception:
        pass


# --- extra photo-estimated placeholders (not in schematic BOM yet) ---
EXTRA = [
 # ref, value, footprint candidates, x, y, rot
 ("J20","FPC L-top est. [DONOR]",["Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal"],10,15,90),
 ("J21","FPC L-bottom est. [DONOR]",["Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal"],10,35,90),
 ("J22","FPC L-inner est. [DONOR]",["Connector_FFC-FPC:Hirose_FH12-30S-0.5SH_1x30-1MP_P0.50mm_Horizontal","Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal"],23,36,90),
 ("J23","FPC R-top est. [DONOR]",["Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal"],210,15,270),
 ("J24","FPC R-bottom est. [DONOR]",["Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal"],210,35,270),
 ("J25","FPC R-inner est. [DONOR]",["Connector_FFC-FPC:Hirose_FH12-30S-0.5SH_1x30-1MP_P0.50mm_Horizontal","Connector_FFC-FPC:Hirose_FH12-40S-0.5SH_1x40-1MP_P0.50mm_Horizontal"],197,36,270),
 ("J26","B2B center vertical est. [DONOR]",["Connector_PinSocket_1.27mm:PinSocket_2x10_P1.27mm_Vertical_SMD"],77,24,0),
 ("J27","B2B center horizontal est. [DONOR]",["Connector_PinSocket_1.27mm:PinSocket_2x10_P1.27mm_Vertical_SMD"],70,42,90),
 ("H1","mounting ring est. [DONOR]",["MountingHole:MountingHole_3.2mm_M3"],27,11,0),
 ("H2","mounting ring est. [DONOR]",["MountingHole:MountingHole_3.2mm_M3"],193,11,0),
]
for ref,val,cands,x,y,rot in EXTRA:
    mod=None
    for fp in cands:
        lib,name=fp.split(":",1)
        mod=pcbnew.FootprintLoad(os.path.join(FP_ROOT,lib+".pretty"),name)
        if mod is not None: break
    if mod is None:
        silk_rect(x-6,y-4,x+6,y+4); est_label(ref+" "+val,x,y,1.1); skipped.append(ref+"(silk only)"); continue
    mod.SetReference(ref); mod.SetValue(val)
    mod.SetPosition(pt(x,y))
    if rot: mod.SetOrientationDegrees(rot)
    board.Add(mod); placed+=1
    try:
        if mod.Models(): with3d+=1
    except Exception: pass

out = os.path.join(PROJ, "portal-carrier.kicad_pcb")
pcbnew.SaveBoard(out, board)
print(f"placed={placed} with3dmodel_ref={with3d} skipped={skipped}")
print("saved", out)
