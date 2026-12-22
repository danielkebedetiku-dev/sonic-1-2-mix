import os
import shutil

S1_DIR = "s1disasm"
S2_DIR = "s2disasm"
OUT_DIR = os.path.join(S2_DIR, "s1_converted")

# Din exakta ordning på alla 18 zoner: (Namn, Antal akter, S2 Zone ID)
ZONE_SEQUENCE = [
    ("Chemical Plant", 2, 0x0D),
    ("Hill Top",       2, 0x07),
    ("Star Light",     3, 0x09),
    ("Scrap Brain",    3, 0x11),
    ("Emerald Hill",   2, 0x00),
    ("Oil Ocean",      2, 0x0A),
    ("Labyrinth",      3, 0x08),
    ("Metropolis",     3, 0x04),
    ("Sky Chase",      1, 0x10),
    ("Spring Yard",    3, 0x03),
    ("Aquatic Ruin",   2, 0x0F),
    ("Final Zone",     1, 0x12),
    ("Marble",         3, 0x02),
    ("Mystic Cave",    2, 0x0B),
    ("Wing Fortress",  1, 0x06),
    ("Death Egg",      1, 0x0E),
    ("Green Hill",     3, 0x01),
    ("Casino Night",   2, 0x0C),
]

S1_ZONES = {
    "ghz": {
        "id": 0x01,
        "const": "green_hill_zone",
        "chunks": "map256/GHZ.kos",
        "blocks": "map16/GHZ.eni",
        "art": "artnem/8x8 - GHZ1.nem",
        "pal": "pallet/Green Hill Zone.bin",
        "layouts": ["levels/ghz1.bin", "levels/ghz2.bin", "levels/ghz3.bin"],
    },
    "mz": {
        "id": 0x02,
        "const": "marble_zone",
        "chunks": "map256/MZ.kos",
        "blocks": "map16/MZ.eni",
        "art": "artnem/8x8 - MZ.nem",
        "pal": "pallet/Marble Zone.bin",
        "layouts": ["levels/mz1.bin", "levels/mz2.bin", "levels/mz3.bin"],
    },
    "syz": {
        "id": 0x03,
        "const": "spring_yard_zone",
        "chunks": "map256/SYZ.kos",
        "blocks": "map16/SYZ.eni",
        "art": "artnem/8x8 - SYZ.nem",
        "pal": "pallet/Spring Yard Zone.bin",
        "layouts": ["levels/syz1.bin", "levels/syz2.bin", "levels/syz3.bin"],
    },
    "lz": {
        "id": 0x08,
        "const": "labyrinth_zone",
        "chunks": "map256/LZ.kos",
        "blocks": "map16/LZ.eni",
        "art": "artnem/8x8 - LZ.nem",
        "pal": "pallet/Labyrinth Zone.bin",
        "layouts": ["levels/lz1.bin", "levels/lz2.bin", "levels/lz3.bin"],
    },
    "slz": {
        "id": 0x09,
        "const": "star_light_zone",
        "chunks": "map256/SLZ.kos",
        "blocks": "map16/SLZ.eni",
        "art": "artnem/8x8 - SLZ.nem",
        "pal": "pallet/Star Light Zone.bin",
        "layouts": ["levels/slz1.bin", "levels/slz2.bin", "levels/slz3.bin"],
    },
    "sbz": {
        "id": 0x11,
        "const": "scrap_brain_zone",
        "chunks": "map256/SBZ.kos",
        "blocks": "map16/SBZ.eni",
        "art": "artnem/8x8 - SBZ.nem",
        "pal": "pallet/Scrap Brain Zone.bin",
        "layouts": ["levels/sbz1.bin", "levels/sbz2.bin", "levels/sbz3.bin"],
    },
    "fz": {
        "id": 0x12,
        "const": "final_zone",
        "chunks": "map256/SBZ.kos",
        "blocks": "map16/SBZ.eni",
        "art": "artnem/8x8 - SBZ.nem",
        "pal": "pallet/Scrap Brain Zone.bin",
        "layouts": ["levels/fz.bin"],
    },
}

def decompress_kosinski(data):
    out = bytearray()
    pos = 0
    while pos < len(data):
        if pos + 2 > len(data):
            break
        desc = data[pos] | (data[pos + 1] << 8)
        pos += 2
        for bit in range(16):
            if (desc >> bit) & 1:
                if pos >= len(data):
                    return bytes(out)
                out.append(data[pos])
                pos += 1
            else:
                if pos + 2 > len(data):
                    return bytes(out)
                b1 = data[pos]
                b2 = data[pos + 1]
                pos += 2
                if (b2 & 0x07) != 0:
                    count = (b2 & 0x07) + 2
                    offset = (((b2 & 0xF8) << 5) | b1) - 0x2000
                else:
                    if pos >= len(data):
                        return bytes(out)
                    b3 = data[pos]
                    pos += 1
                    if b3 == 0:
                        return bytes(out)
                    if b3 == 1:
                        continue
                    count = b3 + 1
                    offset = (((b2 & 0xF8) << 5) | b1) - 0x2000
                for _ in range(count):
                    out.append(out[len(out) + offset])
    return bytes(out)

def compress_kosinski_uncompressed_stream(data):
    out = bytearray()
    pos = 0
    while pos < len(data):
        chunk = data[pos : pos + 16]
        n = len(chunk)
        if n == 16:
            out.extend([0xFF, 0xFF])
            out.extend(chunk)
        else:
            desc = (1 << n) - 1
            out.append(desc & 0xFF)
            out.append((desc >> 8) & 0xFF)
            out.extend(chunk)
            out.extend([0x00, 0xF0, 0x00])
            return bytes(out)
        pos += 16
    out.extend([0x00, 0x00, 0x00, 0xF0, 0x00])
    return bytes(out)

def convert_chunks_256_to_128(s1_chunks_bytes):
    num_256 = len(s1_chunks_bytes) // 512
    s2_chunks = bytearray()
    for c in range(num_256):
        chunk = s1_chunks_bytes[c * 512 : (c + 1) * 512]
        for qy in range(2):
            for qx in range(2):
                for row in range(8):
                    src_row = qy * 8 + row
                    src_col = qx * 8
                    offset = (src_row * 16 + src_col) * 2
                    s2_chunks.extend(chunk[offset : offset + 16])
    return bytes(s2_chunks)

def convert_layout_s1_to_s2(s1_layout_bytes):
    width = s1_layout_bytes[0] + 1
    height = s1_layout_bytes[1] + 1
    grid = s1_layout_bytes[2:]

    s2_layout = bytearray(128 * 16 * 2)
    for y in range(min(height, 8)):
        for x in range(min(width, 64)):
            idx = y * width + x
            val = grid[idx] if idx < len(grid) else 0
            c_idx = (val & 0x7F) * 4
            row_top = (y * 2) * 128 + (x * 2)
            row_bot = (y * 2 + 1) * 128 + (x * 2)
            s2_layout[row_top]     = c_idx & 0xFF
            s2_layout[row_top + 1] = (c_idx + 1) & 0xFF
            s2_layout[row_bot]     = (c_idx + 2) & 0xFF
            s2_layout[row_bot + 1] = (c_idx + 3) & 0xFF
    return bytes(s2_layout)

def convert_all_s1_assets():
    os.makedirs(OUT_DIR, exist_ok=True)
    for key, z in S1_ZONES.items():
        chunk_src = os.path.join(S1_DIR, z["chunks"])
        if os.path.exists(chunk_src):
            with open(chunk_src, "rb") as f:
                raw_chunks = decompress_kosinski(f.read())
            s2_chunks = convert_chunks_256_to_128(raw_chunks)
            kos_chunks = compress_kosinski_uncompressed_stream(s2_chunks)
            with open(os.path.join(OUT_DIR, f"{key}_chunks.kos"), "wb") as f:
                f.write(kos_chunks)

        for asset_type in ["blocks", "art", "pal"]:
            src = os.path.join(S1_DIR, z[asset_type])
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(OUT_DIR, f"{key}_{asset_type}.bin"))

        for act_idx, layout_rel in enumerate(z["layouts"], start=1):
            layout_src = os.path.join(S1_DIR, layout_rel)
            if os.path.exists(layout_src):
                with open(layout_src, "rb") as f:
                    s2_layout = convert_layout_s1_to_s2(f.read())
                kos_layout = compress_kosinski_uncompressed_stream(s2_layout)
                with open(os.path.join(OUT_DIR, f"{key}{act_idx}_layout.kos"), "wb") as f:
                    f.write(kos_layout)

        print(f"Konverterade & Kosinski-packade: {z['const']} (ID ${z['id']:02X})")

def generate_s1_data_includes():
    acts = []
    for name, count, z_id in ZONE_SEQUENCE:
        for act in range(count):
            if name == "Metropolis" and act == 2:
                acts.append((0x05, 0, "Metropolis Act 3"))
            else:
                acts.append((z_id, act, f"{name} Act {act+1}"))

    lines = [
        "; Auto-genererad data & 18-zoners progression för s1-s2mix",
        "Custom_LevelOrder:",
    ]
    for i, (curr_z, curr_a, label) in enumerate(acts):
        if i + 1 < len(acts):
            next_z, next_a, next_label = acts[i + 1]
            lines.append(f"\tdc.w\t(${curr_z:02X}<<8)+${curr_a:02X}, (${next_z:02X}<<8)+${next_a:02X}\t; {label} -> {next_label}")
        else:
            lines.append(f"\tdc.w\t(${curr_z:02X}<<8)+${curr_a:02X}, $FFFF\t; {label} -> Slut")
    lines.append("\tdc.w\t$FFFF, $FFFF\n")

    lines.extend([
        "Get_NextCustomZone:",
        "\tlea\t(Custom_LevelOrder).l,a0",
        "\tmove.w\t(Current_ZoneAndAct).w,d0",
        ".loop:",
        "\tmove.w\t(a0)+,d1",
        "\tcmpi.w\t#$FFFF,d1",
        "\tbeq.s\t.endgame",
        "\tmove.w\t(a0)+,d2",
        "\tcmp.w\td0,d1",
        "\tbne.s\t.loop",
        "\tcmpi.w\t#$FFFF,d2",
        "\tbeq.s\t.endgame",
        "\tmove.w\td2,(Current_ZoneAndAct).w",
        "\tmove.w\td2,(Apparent_ZoneAndAct).w",
        "\trts",
        ".endgame:",
        "\tmove.b\t#GameModeID_EndingSequence,(Game_Mode).w",
        "\trts\n",
    ])

    for key, z in S1_ZONES.items():
        lines.append(f"ArtNem_S1_{key.upper()}:\tbinclude \"s1_converted/{key}_art.bin\"")
        lines.append("\teven")
        lines.append(f"Map16_S1_{key.upper()}:\tbinclude \"s1_converted/{key}_blocks.bin\"")
        lines.append("\teven")
        lines.append(f"Map128_S1_{key.upper()}:\tbinclude \"s1_converted/{key}_chunks.kos\"")
        lines.append("\teven")
        lines.append(f"Pal_S1_{key.upper()}:\tbinclude \"s1_converted/{key}_pal.bin\"")
        lines.append("\teven")
        for act_idx in range(1, len(z["layouts"]) + 1):
            lines.append(f"Layout_S1_{key.upper()}{act_idx}:\tbinclude \"s1_converted/{key}{act_idx}_layout.kos\"")
            lines.append("\teven")

    asm_out = os.path.join(OUT_DIR, "s1_mix_data.asm")
    with open(asm_out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Skapade {asm_out}")

def patch_s2_asm():
    const_path = os.path.join(S2_DIR, "s2.constants.asm")
    if os.path.exists(const_path):
        with open(const_path, "r", encoding="utf-8", errors="ignore") as f:
            ctext = f.read()ctext += (
"\n; --- Sonic 1 Zone IDs ---\n"
"green_hill_zone =\t$01\n"
"marble_zone =\t\t$02\n"
"spring_yard_zone =\t$03\n"
"labyrinth_zone =\t$08\n"
"star_light_zone =\t$09\n"
"scrap_brain_zone =\t$11\n"
"final_zone =\t\t$12\n"
)
with open(const_path, "w", encoding="utf-8") as f:
f.write(ctext)
s2_asm_path = os.path.join(S2_DIR, "s2.asm")
with open(s2_asm_path, "r", encoding="utf-8", errors="ignore") as f:
code = f.read()
code = code.replace(
"move.w\t#(emerald_hill_zone<<8)+0,(Current_ZoneAndAct).w",
"move.w\t#(chemical_plant_zone<<8)+0,(Current_ZoneAndAct).w"
)
old_next_level = "lea\t(LevelOrder).l,a1"
if old_next_level in code:
code = code.replace(
old_next_level,
"jsr\t(Get_NextCustomZone).l\n\t\trts\n\t\tlea\t(LevelOrder).l,a1"
)
if "EndOfRom:" in code:
code = code.replace(
"EndOfRom:",
"\tinclude "s1_converted/s1_mix_data.asm"\n\nEndOfRom:"
)
else:
code += "\n\tinclude "s1_converted/s1_mix_data.asm"\n"
with open(s2_asm_path, "w", encoding="utf-8") as f:
f.write(code)
print("Patchade s2.asm!")
if name == "main":
print("=== Bygger s1-s2mix (Alla 18 zoner) ===")
convert_all_s1_assets()
generate_s1_data_includes()
patch_s2_asm()
print("=== Redo att kompilera s1-s2mix.bin! ===")
