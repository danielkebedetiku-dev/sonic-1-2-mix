import os
import shutil
import struct
import re

S1_DIR = "s1disasm"
S2_DIR = "s2disasm"
OUT_DIR = os.path.join(S2_DIR, "s1_converted")

# Din exakta ordning på alla 18 zoner: (Namn, Antal akter, S2 Zone ID)
ZONE_SEQUENCE = [
    ("Chemical Plant", 2, 0x0D),
    ("Hill Top",       2, 0x07),
    ("Star Light",     3, 0x09), # S1 -> ledig plats 0x09
    ("Scrap Brain",    3, 0x11), # S1 -> ny plats 0x11
    ("Emerald Hill",   2, 0x00),
    ("Oil Ocean",      2, 0x0A),
    ("Labyrinth",      3, 0x08), # S1 -> ledig plats 0x08
    ("Metropolis",     3, 0x04), # Act 3 använder Zone 0x05 i S2
    ("Sky Chase",      1, 0x10),
    ("Spring Yard",    3, 0x03), # S1 -> ledig plats 0x03
    ("Aquatic Ruin",   2, 0x0F),
    ("Final Zone",     1, 0x12), # S1 -> ny plats 0x12
    ("Marble",         3, 0x02), # S1 -> ledig plats 0x02
    ("Mystic Cave",    2, 0x0B),
    ("Wing Fortress",  1, 0x06),
    ("Death Egg",      1, 0x0E),
    ("Green Hill",     3, 0x01), # S1 -> ledig plats 0x01
    ("Casino Night",   2, 0x0C),
]

# Källfiler i s1disasm för de 7 Sonic 1-zonerna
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
    """Dekomprimerar Kosinski-filer (256x256 chunks) från Sonic 1."""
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

def convert_chunks_256_to_128(s1_chunks_bytes):
    """Splittar varje 256x256 chunk (16x16 blocks) till fyra 128x128 chunks (8x8 blocks)."""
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
    """Konverterar Sonic 1 layout (1 byte/256-chunk) till Sonic 2 layout (128-chunks)."""
    width = s1_layout_bytes[0] + 1
    height = s1_layout_bytes[1] + 1
    grid = s1_layout_bytes[2:]

    s2_width = width * 2
    s2_height = height * 2
    s2_layout = bytearray([s2_width - 1, s2_height - 1])

    for y in range(height):
        row_top = bytearray()
        row_bot = bytearray()
        for x in range(width):
            idx = y * width + x
            val = grid[idx] if idx < len(grid) else 0
            c_idx = (val & 0x7F) * 4
            row_top.extend([c_idx & 0xFF, (c_idx + 1) & 0xFF])
            row_bot.extend([(c_idx + 2) & 0xFF, (c_idx + 3) & 0xFF])
        s2_layout.extend(row_top)
        s2_layout.extend(row_bot)

    return bytes(s2_layout)

def convert_all_s1_assets():
    """Konverterar alla 7 Sonic 1-zoner och kopierar deras grafik/paletter."""
    os.makedirs(OUT_DIR, exist_ok=True)
    for key, z in S1_ZONES.items():
        chunk_src = os.path.join(S1_DIR, z["chunks"])
        if os.path.exists(chunk_src):
            with open(chunk_src, "rb") as f:
                raw_chunks = decompress_kosinski(f.read())
            s2_chunks = convert_chunks_256_to_128(raw_chunks)
            with open(os.path.join(OUT_DIR, f"{key}_chunks.bin"), "wb") as f:
                f.write(s2_chunks)

        for asset_type in ["blocks", "art", "pal"]:
            src = os.path.join(S1_DIR, z[asset_type])
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(OUT_DIR, f"{key}_{asset_type}.bin"))

        for act_idx, layout_rel in enumerate(z["layouts"], start=1):
            layout_src = os.path.join(S1_DIR, layout_rel)
            if os.path.exists(layout_src):
                with open(layout_src, "rb") as f:
                    s2_layout = convert_layout_s1_to_s2(f.read())
                with open(os.path.join(OUT_DIR, f"{key}{act_idx}_layout.bin"), "wb") as f:
                    f.write(s2_layout)

        print(f"Konverterade Sonic 1-zon: {z['const']} (ID ${z['id']:02X})")

def patch_constants():
    """Lägger till Sonic 1 Zone IDs i s2.constants.asm."""
    const_path = os.path.join(S2_DIR, "s2.constants.asm")
    if not os.path.exists(const_path):
        return
    with open(const_path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()

    additions = [
        "\n; --- Sonic 1 Zone IDs ---",
        "green_hill_zone =\t$01",
        "marble_zone =\t\t$02",
        "spring_yard_zone =\t$03",
        "labyrinth_zone =\t$08",
        "star_light_zone =\t$09",
        "scrap_brain_zone =\t$11",
        "final_zone =\t\t$12\n",
    ]
    text += "\n".join(additions)
    with open(const_path, "w", encoding="utf-8") as f:
        f.write(text)
    print("Uppdaterade s2.constants.asm med Sonic 1 Zone IDs.")

def build_custom_level_order_asm():
    """Skapar en inkluderingstabell med din exakta 18-zonersordning (39 akter)."""
    acts = []
    for name, count, z_id in ZONE_SEQUENCE:
        for act in range(count):
            if name == "Metropolis" and act == 2:
                acts.append((0x05, 0, "Metropolis Act 3"))
            else:
                acts.append((z_id, act, f"{name} Act {act+1}"))

    lines = ["; Auto-genererad LevelOrder för alla 18 zoner (39 akter)", "Custom_LevelOrder:"]
    for i, (curr_z, curr_a, label) in enumerate(acts):
        if i + 1 < len(acts):
            next_z, next_a, next_label = acts[i + 1]
            lines.append(f"\tdc.b\t${next_z:02X}, ${next_a:02X}\t; {label} -> {next_label}")
        else:
            lines.append(f"\tdc.b\t$FF, $FF\t; {label} -> Eftertexter")

    order_file = os.path.join(OUT_DIR, "custom_level_order.asm")
    with open(order_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Skapade {order_file} med {len(acts)} akter.")

def patch_s2_asm():
    """Patchar startzonen i s2.asm till Chemical Plant Zone Act 1."""
    s2_asm_path = os.path.join(S2_DIR, "s2.asm")
    with open(s2_asm_path, "r", encoding="utf-8", errors="ignore") as f:
        code = f.read()

    code = code.replace(
        "move.w\t#(emerald_hill_zone<<8)+0,(Current_ZoneAndAct).w",
        "move.w\t#(chemical_plant_zone<<8)+0,(Current_ZoneAndAct).w"
    )

    with open(s2_asm_path, "w", encoding="utf-8") as f:
        f.write(code)
    print("Patchade s2.asm så spelet startar i Chemical Plant Zone!")

if __name__ == "__main__":
    print("=== Startar komplett Sonic 1 -> Sonic 2 konvertering ===")
    convert_all_s1_assets()
    patch_constants()
    build_custom_level_order_asm()
    patch_s2_asm()
    print("=== Alla 18 zoner förberedda och s1-s2mix redo att byggas! ===")
