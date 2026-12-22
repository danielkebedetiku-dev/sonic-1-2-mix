import os, re, shutil

S1, S2 = "s1disasm", "s2disasm"
OUT = os.path.join(S2, "s1_converted")

ZONES = [
    (0x0D, 2), (0x07, 2), (0x09, 3), (0x11, 3), (0x00, 2), (0x0A, 2),
    (0x08, 3), (0x04, 2), (0x05, 1), (0x10, 1), (0x03, 3), (0x0F, 2),
    (0x12, 1), (0x02, 3), (0x0B, 2), (0x06, 1), (0x0E, 1), (0x01, 3), (0x0C, 2)
]

S1_MAP = {
    0x01: ("ghz", "artnem/8x8 - GHZ1.nem", "map16/GHZ.eni", "map256/GHZ.kos", "pallet/Green Hill Zone.bin", ["levels/ghz1.bin", "levels/ghz2.bin", "levels/ghz3.bin"]),
    0x02: ("mz",  "artnem/8x8 - MZ.nem",   "map16/MZ.eni",  "map256/MZ.kos",  "pallet/Marble Zone.bin",     ["levels/mz1.bin", "levels/mz2.bin", "levels/mz3.bin"]),
    0x03: ("syz", "artnem/8x8 - SYZ.nem",  "map16/SYZ.eni", "map256/SYZ.kos", "pallet/Spring Yard Zone.bin",["levels/syz1.bin", "levels/syz2.bin", "levels/syz3.bin"]),
    0x08: ("lz",  "artnem/8x8 - LZ.nem",   "map16/LZ.eni",  "map256/LZ.kos",  "pallet/Labyrinth Zone.bin",  ["levels/lz1.bin", "levels/lz2.bin", "levels/lz3.bin"]),
    0x09: ("slz", "artnem/8x8 - SLZ.nem",  "map16/SLZ.eni", "map256/SLZ.kos", "pallet/Star Light Zone.bin", ["levels/slz1.bin", "levels/slz2.bin", "levels/slz3.bin"]),
    0x11: ("sbz", "artnem/8x8 - SBZ.nem",  "map16/SBZ.eni", "map256/SBZ.kos", "pallet/Scrap Brain Zone.bin",["levels/sbz1.bin", "levels/sbz2.bin", "levels/sbz3.bin"]),
    0x12: ("fz",  "artnem/8x8 - SBZ.nem",  "map16/SBZ.eni", "map256/SBZ.kos", "pallet/Scrap Brain Zone.bin",["levels/fz.bin"]),
}

def decomp_kos(data):
    out, pos = bytearray(), 0
    while pos + 2 <= len(data):
        desc = data[pos] | (data[pos + 1] << 8)
        pos += 2
        for bit in range(16):
            if (desc >> bit) & 1:
                if pos >= len(data): return bytes(out)
                out.append(data[pos]); pos += 1
            else:
                if pos + 2 > len(data): return bytes(out)
                b1, b2 = data[pos], data[pos + 1]; pos += 2
                if (b2 & 7) != 0:
                    cnt = (b2 & 7) + 2
                    off = (((b2 & 0xF8) << 5) | b1) - 0x2000
                else:
                    if pos >= len(data): return bytes(out)
                    b3 = data[pos]; pos += 1
                    if b3 == 0: return bytes(out)
                    if b3 == 1: continue
                    cnt = b3 + 1
                    off = (((b2 & 0xF8) << 5) | b1) - 0x2000
                for _ in range(cnt):
                    out.append(out[len(out) + off])
    return bytes(out)

def comp_kos_raw(data):
    out, pos = bytearray(), 0
    while pos < len(data):
        blk = data[pos:pos + 16]
        if len(blk) == 16:
            out.extend([0xFF, 0xFF]); out.extend(blk)
        else:
            d = (1 << len(blk)) - 1
            out.extend([d & 0xFF, (d >> 8) & 0xFF]); out.extend(blk)
            out.extend([0x00, 0xF0, 0x00])
            return bytes(out)
        pos += 16
    out.extend([0x00, 0x00, 0x00, 0xF0, 0x00])
    return bytes(out)

def split_chunks(raw):
    res = bytearray()
    for c in range(len(raw) // 512):
        ch = raw[c * 512:(c + 1) * 512]
        for qy in range(2):
            for qx in range(2):
                for r in range(8):
                    o = ((qy * 8 + r) * 16 + qx * 8) * 2
                    res.extend(ch[o:o + 16])
    return bytes(res)

def conv_layout(raw):
    w, h, grid = raw[0] + 1, raw[1] + 1, raw[2:]
    out = bytearray(128 * 16 * 2)
    for y in range(min(h, 8)):
        for x in range(min(w, 64)):
            idx = y * w + x
            v = ((grid[idx] if idx < len(grid) else 0) & 0x7F) * 4
            rt, rb = (y * 2) * 128 + x * 2, (y * 2 + 1) * 128 + x * 2
            out[rt], out[rt + 1], out[rb], out[rb + 1] = v & 0xFF, (v + 1) & 0xFF, (v + 2) & 0xFF, (v + 3) & 0xFF
    return bytes(out)

os.makedirs(OUT, exist_ok=True)
for zid, (k, art, blk, chk, pal, lays) in S1_MAP.items():
    for tag, rel in [("art", art), ("blk", blk), ("pal", pal)]:
        p = os.path.join(S1, rel)
        if os.path.exists(p): shutil.copy2(p, os.path.join(OUT, f"{k}_{tag}.bin"))
    cp = os.path.join(S1, chk)
    if os.path.exists(cp):
        open(os.path.join(OUT, f"{k}_chk.kos"), "wb").write(comp_kos_raw(split_chunks(decomp_kos(open(cp, "rb").read()))))
    for i, lp in enumerate(lays, 1):
        full = os.path.join(S1, lp)
        if os.path.exists(full):
            open(os.path.join(OUT, f"{k}_lay{i}.kos"), "wb").write(comp_kos_raw(conv_layout(open(full, "rb").read())))

acts = [(z, act) for z, cnt in ZONES for act in range(cnt)]
asm = ["Custom_LevelOrder:"]
for i, (cz, ca) in enumerate(acts):
    nz, na = acts[i + 1] if i + 1 < len(acts) else (0xFF, 0xFF)
    asm.append(f"\tdc.w\t(${cz:02X}<<8)+${ca:02X}, (${nz:02X}<<8)+${na:02X}")

asm += [
    "\tdc.w\t$FFFF, $FFFF",
    "Force_StartConfig:",
    "\tmove.w\t#1,($FFFFFF70).w",
    "\tmove.w\t#1,($FFFFFF72).w",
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
    "\trts",
    "Load_S1ZoneAssets:",
    "\tmoveq\t#0,d0",
    "\tmove.b\t($FFFFFE10).w,d0",
    "\tlea\t(S1_ZoneTable).l,a0",
    ".zlp:\tmove.w\t(a0)+,d1",
    "\tbmi.s\t.not_s1",
    "\tcmp.b\td0,d1",
    "\tbeq.s\t.found",
    "\tlea\t16(a0),a0",
    "\tbra.s\t.zlp",
    ".found:",
    "\tmovea.l\t(a0)+,a1",
    "\tlea\t($FFFFFB80).w,a2",
    "\tmoveq\t#23,d2",
    ".plp:\tmove.l\t(a1)+,(a2)+",
    "\tdbf\td2,.plp",
    "\tmovea.l\t(a0)+,a1",
    "\tlea\t($FFFF0000).l,a2",
    "\tjsr\t(KosDec).l",
    "\tmoveq\t#0,d2",
    "\tmove.b\t($FFFFFE11).w,d2",
    "\tcmpi.b\t#2,d2",
    "\tbls.s\t.actok",
    "\tmoveq\t#0,d2",
    ".actok:\tlsl.w\t#2,d2",
    "\tmovea.l\t(a0,d2.w),a1",
    "\tlea\t($FFFF8000).w,a2",
    "\tjsr\t(KosDec).l",
    ".not_s1:\trts",
    "S1_ZoneTable:",
]

for zid, (k, art, blk, chk, pal, lays) in S1_MAP.items():
    u = k.upper()
    l1 = f"Lay_S1_{u}1"
    l2 = f"Lay_S1_{u}2" if len(lays) >= 2 else l1
    l3 = f"Lay_S1_{u}3" if len(lays) >= 3 else l1
    asm.append(f"\tdc.w\t${zid:04X}")
    asm.append(f"\tdc.l\tPal_S1_{u}, Map128_S1_{u}, {l1}, {l2}, {l3}")

asm.append("\tdc.w\t$FFFF\n")

for zid, (k, art, blk, chk, pal, lays) in S1_MAP.items():
    u = k.upper()
    asm += [
        f'ArtNem_S1_{u}:\tbinclude "s1_converted/{k}_art.bin"\n\teven',
        f'Map16_S1_{u}:\tbinclude "s1_converted/{k}_blk.bin"\n\teven',
        f'Map128_S1_{u}:\tbinclude "s1_converted/{k}_chk.kos"\n\teven',
        f'Pal_S1_{u}:\tbinclude "s1_converted/{k}_pal.bin"\n\teven',
    ]
    for i in range(1, len(lays) + 1):
        asm.append(f'Lay_S1_{u}{i}:\tbinclude "s1_converted/{k}_lay{i}.kos"\n\teven')

open(os.path.join(OUT, "s1_mix.asm"), "w").write("\n".join(asm) + "\n")

s2file = os.path.join(S2, "s2.asm")
code = open(s2file, encoding="utf-8", errors="ignore").read()

# 1. Ändra spelets namn i Mega Drive ROM-headern till "SONIC SUPER"
code = re.sub(
    r'dc\.b\s+"SONIC THE\s+HEDGEHOG 2\s*"',
    'dc.b\t"SONIC SUPER                                     "',
    code
)

# 2. Tvinga Sonic Alone + Chemical Plant Zone vid start
code = re.sub(r"(^Level:\s*$)", r"\1\n\tjsr\t(Force_StartConfig).l", code, count=1, flags=re.MULTILINE)

# 3. Ta bort Options och 2P Mode från titelscreen
code = re.sub(
    r"move\.b\t#1,\(Title_screen_option\)\.w",
    "move.b\t#0,(Title_screen_option).w\n\tmove.w\t#1,($FFFFFF70).w",
    code
)
code = re.sub(
    r"cmpi\.b\t#2,\(Title_screen_option\)\.w",
    "move.b\t#0,(Title_screen_option).w\n\tcmpi.b\t#2,(Title_screen_option).w",
    code
)

# 4. Ladda Sonic 1-palett, chunks och layout efter Level_LoadLayout
code = re.sub(
    r"(jsr\s+\(Level_LoadLayout\)\.l)",
    r"\1\n\tjsr\t(Load_S1ZoneAssets).l",
    code,
    count=1
)

# 5. Koppla in 18-zonersordningen vid LevelOrder
code = re.sub(r"(lea\s+\(LevelOrder\)\.l,a1)", r"jsr\t(Get_NextCustomZone).l\n\trts\n\t\1", code, count=1)

code = code.replace("EndOfRom:", '\tinclude "s1_converted/s1_mix.asm"\n\nEndOfRom:') if "EndOfRom:" in code else code + '\n\tinclude "s1_converted/s1_mix.asm"\n'
open(s2file, "w", encoding="utf-8").write(code)
print("Klar! sonic super.bin med alla 18 zoner redo!")
