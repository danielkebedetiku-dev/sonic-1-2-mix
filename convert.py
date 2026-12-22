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
    "Force_StartZone:",
    "\ttst.b\t($FFFFFE50).w",
    "\tbne.s\t.done",
    "\tmove.b\t#1,($FFFFFE50).w",
    "\tmove.w\t#$0D00,($FFFFFE10).w",
    "\tmove.w\t#$0D00,($FFFFFE12).w",
    ".done:\trts",
    "Get_NextCustomZone:",
    "\tlea\t(Custom_LevelOrder).l,a0",
    "\tmove.w\t($FFFFFE10).w,d0",
    ".lp:\tmove.w\t(a0)+,d1",
    "\tcmpi.w\t#$FFFF,d1",
    "\tbeq.s\t.end",
    "\tmove.w\t(a0)+,d2",
    "\tcmp.w\td0,d1",
    "\tbne.s\t.lp",
    "\tcmpi.w\t#$FFFF,d2",
    "\tbeq.s\t.end",
    "\tmove.w\td2,($FFFFFE10).w",
    "\tmove.w\td2,($FFFFFE12).w",
    "\trts",
    ".end:\tmove.b\t#GameModeID_EndingSequence,(Game_Mode).w",
    "\trts"
]
open(os.path.join(OUT, "s1_mix.asm"), "w").write("\n".join(asm) + "\n")

s2file = os.path.join(S2, "s2.asm")
code = open(s2file, encoding="utf-8", errors="ignore").read()

# Injicera Force_StartZone rakt i början av Level:
code, n1 = re.subn(r"(^Level:\s*$)", r"\1\n\tjsr\t(Force_StartZone).l", code, count=1, flags=re.MULTILINE)
print("Patchade Level:", n1)

# Koppla in Get_NextCustomZone vid LevelOrder
code, n2 = re.subn(r"(lea\s+\(LevelOrder\)\.l,a1)", r"jsr\t(Get_NextCustomZone).l\n\trts\n\t\1", code, count=1)
print("Patchade LevelOrder:", n2)

code = code.replace("EndOfRom:", '\tinclude "s1_converted/s1_mix.asm"\n\nEndOfRom:') if "EndOfRom:" in code else code + '\n\tinclude "s1_converted/s1_mix.asm"\n'
open(s2file, "w", encoding="utf-8").write(code)
print("Klar!")
