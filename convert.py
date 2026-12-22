import os, re, shutil

S1, S2 = "s1disasm", "s2disasm"
OUT = os.path.join(S2, "s1_converted")

ZONES = [
    (0x0D, 2), (0x07, 2), (0x09, 3), (0x11, 3), (0x00, 2), (0x0A, 2),
    (0x08, 3), (0x04, 2), (0x05, 1), (0x10, 1), (0x03, 3), (0x0F, 2),
    (0x12, 1), (0x02, 3), (0x0B, 2), (0x06, 1), (0x0E, 1), (0x01, 3), (0x0C, 2)
]

os.makedirs(OUT, exist_ok=True)
for k, a, b, p in [
    ("ghz", "artnem/8x8 - GHZ1.nem", "map16/GHZ.eni", "pallet/Green Hill Zone.bin"),
    ("mz",  "artnem/8x8 - MZ.nem",   "map16/MZ.eni",  "pallet/Marble Zone.bin"),
    ("syz", "artnem/8x8 - SYZ.nem",  "map16/SYZ.eni", "pallet/Spring Yard Zone.bin"),
    ("lz",  "artnem/8x8 - LZ.nem",   "map16/LZ.eni",  "pallet/Labyrinth Zone.bin"),
    ("slz", "artnem/8x8 - SLZ.nem",  "map16/SLZ.eni", "pallet/Star Light Zone.bin"),
    ("sbz", "artnem/8x8 - SBZ.nem",  "map16/SBZ.eni", "pallet/Scrap Brain Zone.bin"),
]:
    for tag, rel in [("art", a), ("blk", b), ("pal", p)]:
        if os.path.exists(os.path.join(S1, rel)):
            shutil.copy2(os.path.join(S1, rel), os.path.join(OUT, f"{k}_{tag}.bin"))

acts = [(z, act) for z, cnt in ZONES for act in range(cnt)]
asm = ["Custom_LevelOrder:"]
for i, (cz, ca) in enumerate(acts):
    nz, na = acts[i + 1] if i + 1 < len(acts) else (0xFF, 0xFF)
    asm.append(f"\tdc.w\t(${cz:02X}<<8)+${ca:02X}, (${nz:02X}<<8)+${na:02X}")

asm += [
    "\tdc.w\t$FFFF, $FFFF",
    "Get_NextCustomZone:",
    "\tlea\t(Custom_LevelOrder).l,a0",
    "\tmove.w\t(Current_ZoneAndAct).w,d0",
    ".lp:\tmove.w\t(a0)+,d1",
    "\tcmpi.w\t#$FFFF,d1",
    "\tbeq.s\t.end",
    "\tmove.w\t(a0)+,d2",
    "\tcmp.w\td0,d1",
    "\tbne.s\t.lp",
    "\tcmpi.w\t#$FFFF,d2",
    "\tbeq.s\t.end",
    "\tmove.w\td2,(Current_ZoneAndAct).w",
    "\trts",
    ".end:\tmove.b\t#GameModeID_EndingSequence,(Game_Mode).w",
    "\trts"
]
open(os.path.join(OUT, "s1_mix.asm"), "w").write("\n".join(asm) + "\n")

cfile = os.path.join(S2, "s2.constants.asm")
if os.path.exists(cfile):
    open(cfile, "a").write("\ngreen_hill_zone = $01\nmarble_zone = $02\nspring_yard_zone = $03\nlabyrinth_zone = $08\nstar_light_zone = $09\nscrap_brain_zone = $11\nfinal_zone = $12\n")

s2file = os.path.join(S2, "s2.asm")
code = open(s2file, encoding="utf-8", errors="ignore").read()

# Ersätt clr.l (Current_ZoneAndAct).w vid titelscreen-start med Chemical Plant Zone ($0D00)
code = re.sub(
    r"clr\.l\s+\(Current_ZoneAndAct\)\.w",
    "move.w\t#(chemical_plant_zone<<8)+0,(Current_ZoneAndAct).w\n\tmove.w\t#(chemical_plant_zone<<8)+0,(Apparent_ZoneAndAct).w",
    code
)
code = re.sub(
    r"clr\.w\s+\(Current_ZoneAndAct\)\.w",
    "move.w\t#(chemical_plant_zone<<8)+0,(Current_ZoneAndAct).w",
    code
)

# Lås upp Level Select automatiskt
code = code.replace("tst.b\t(Level_select_flag).w", "move.b\t#1,(Level_select_flag).w\n\ttst.b\t(Level_select_flag).w")
code = code.replace("lea\t(LevelOrder).l,a1", "jsr\t(Get_NextCustomZone).l\n\t\trts\n\t\tlea\t(LevelOrder).l,a1")
code = code.replace("EndOfRom:", '\tinclude "s1_converted/s1_mix.asm"\n\nEndOfRom:') if "EndOfRom:" in code else code + '\n\tinclude "s1_converted/s1_mix.asm"\n'
open(s2file, "w", encoding="utf-8").write(code)
print("Klar!")
