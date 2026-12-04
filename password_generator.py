import argparse
import math
import secrets
import string
import subprocess
import sys
import threading
import time

# Curated compact wordlist for memorable passphrase mode
WORDLIST = [
    "amber", "anchor", "atlas", "aurora", "badger", "bamboo", "beacon", "bison",
    "breeze", "canyon", "cedar", "cipher", "cobalt", "comet", "compass", "copper",
    "coral", "cosmos", "crimson", "crystal", "cyclone", "delta", "dune", "eclipse",
    "emerald", "falcon", "fjord", "flint", "forest", "fossil", "galaxy", "glacier",
    "granite", "harbor", "horizon", "indigo", "island", "jasper", "juniper", "kestrel",
    "lagoon", "lantern", "lapis", "laurel", "legend", "lotus", "lunar", "mammoth",
    "marble", "meadow", "mercury", "meteor", "mirage", "monarch", "nebula", "nectar",
    "nomad", "obsidian", "onyx", "opal", "orbit", "orchid", "osprey", "panther",
    "pebble", "phoenix", "pioneer", "planet", "prism", "quartz", "raven", "redwood",
    "ridge", "river", "saffron", "sapphire", "sequoia", "shadow", "sierra", "silver",
    "solstice", "sparrow", "spectra", "summit", "tempest", "thistle", "thunder", "timber",
    "topaz", "tundra", "typhoon", "umber", "valkyrie", "velvet", "vertex", "voyager",
    "willow", "zephyr", "zenith", "zodiac"
]

AMBIGUOUS_CHARS = set("0O1lI|`'\"")


def calculate_entropy(length: int, pool_size: int) -> float:
    """Calculates password entropy in bits: E = L * log2(PoolSize)."""
    if length <= 0 or pool_size <= 1:
        return 0.0
    return round(length * math.log2(pool_size), 1)


def classify_entropy(bits: float) -> str:
    """Maps entropy bits to practical security tiers."""
    if bits >= 100:
        return "Overkill / Enterprise-Grade (100+ bits)"
    if bits >= 75:
        return "Very Strong (75-99 bits)"
    if bits >= 60:
        return "Strong (60-74 bits)"
    if bits >= 45:
        return "Moderate (45-59 bits)"
    return "Weak (under 45 bits)"


def copy_to_clipboard(text: str, clear_after: int = 30) -> bool:
    """Copies text to system clipboard using native OS tools without third-party dependencies."""
    commands = []
    if sys.platform == "darwin":
        commands = [["pbcopy"]]
    elif sys.platform.startswith("linux"):
        commands = [["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
    elif sys.platform == "win32":
        commands = [["clip"]]

    for cmd in commands:
        try:
            subprocess.run(cmd, input=text.encode("utf-8"), check=True)
            if clear_after > 0:
                threading.Thread(
                    target=_clear_clipboard_worker,
                    args=(cmd, clear_after),
                    daemon=True,
                ).start()
            return True
        except (FileNotFoundError, subprocess.SubprocessError):
            continue
    return False


def _clear_clipboard_worker(cmd: list[str], delay: int) -> None:
    """Overwrites the clipboard with empty text after a timeout."""
    time.sleep(delay)
    try:
        subprocess.run(cmd, input=b"", check=False)
    except Exception:
        pass


def build_pools(
    lower: bool = True,
    upper: bool = True,
    digits: bool = True,
    symbols: bool = True,
    no_ambiguous: bool = False,
) -> list[str]:
    """Constructs filtered character pools."""
    raw = []
    if lower:
        raw.append(string.ascii_lowercase)
    if upper:
        raw.append(string.ascii_uppercase)
    if digits:
        raw.append(string.digits)
    if symbols:
        raw.append(string.punctuation)

    if no_ambiguous:
        raw = ["".join(ch for ch in p if ch not in AMBIGUOUS_CHARS) for p in raw]

    return [p for p in raw if p]


def generate_random_password(length: int, pools: list[str]) -> tuple[str, float]:
    """Generates a cryptographically secure password and returns (password, entropy_bits)."""
    if not pools:
        raise ValueError("At least one character category must be enabled.")
    if length < len(pools):
        raise ValueError(f"Length ({length}) must be >= number of enabled pools ({len(pools)}).")

    chars = [secrets.choice(pool) for pool in pools]
    combined = "".join(pools)

    for _ in range(length - len(chars)):
        chars.append(secrets.choice(combined))

    # Cryptographic Fisher-Yates shuffle
    for i in range(len(chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]

    password = "".join(chars)
    entropy = calculate_entropy(length, len(set(combined)))
    return password, entropy


def generate_passphrase(word_count: int = 4, separator: str = "-", add_number: bool = True) -> tuple[str, float]:
    """Generates a memorable multi-word passphrase and returns (passphrase, entropy_bits)."""
    words = [secrets.choice(WORDLIST).capitalize() for _ in range(word_count)]
    entropy = calculate_entropy(word_count, len(WORDLIST))

    if add_number:
        num = secrets.randbelow(90) + 10  # 2-digit number (10-99)
        words.append(str(num))
        entropy += round(math.log2(90), 1)

    return separator.join(words), round(entropy, 1)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Cryptographic Password & Passphrase Generator (CLI + Interactive)"
    )
    parser.add_argument("-l", "--length", type=int, default=16, help="Password length (default: 16)")
    parser.add_argument("-c", "--count", type=int, default=1, help="Number of passwords to generate (default: 1)")
    parser.add_argument("--passphrase", action="store_true", help="Generate a memorable word passphrase")
    parser.add_argument("-w", "--words", type=int, default=4, help="Number of words in passphrase mode (default: 4)")
    parser.add_argument("--no-upper", action="store_true", help="Exclude uppercase letters")
    parser.add_argument("--no-digits", action="store_true", help="Exclude digits")
    parser.add_argument("--no-symbols", action="store_true", help="Exclude special symbols")
    parser.add_argument("--no-ambiguous", action="store_true", help="Exclude confusing chars (0, O, 1, l, I)")
    parser.add_argument("--copy", action="store_true", help="Copy first generated secret to clipboard")
    parser.add_argument("--hide", action="store_true", help="Mask password output on screen (use with --copy)")
    parser.add_argument("-i", "--interactive", action="store_true", help="Launch interactive wizard")
    return parser.parse_args()


def interactive_wizard() -> None:
    """Guided terminal menu for users who prefer prompts over CLI flags."""
    print("\n=== 🔐 Cryptographic Password Generator (Interactive Mode) ===")
    mode = input("Choose mode: [1] Random Characters  [2] Memorable Passphrase (default 1): ").strip()

    if mode == "2":
        raw_words = input("Number of words (default 4): ").strip()
        words = int(raw_words) if raw_words.isdigit() and int(raw_words) >= 3 else 4
        secret, entropy = generate_passphrase(word_count=words)
    else:
        raw_len = input("Password length (minimum 8, default 16): ").strip()
        length = int(raw_len) if raw_len.isdigit() and int(raw_len) >= 8 else 16
        no_sym = input("Exclude symbols? (y/N): ").strip().lower() == "y"
        no_amb = input("Exclude ambiguous characters like 0/O/1/l? (y/N): ").strip().lower() == "y"

        pools = build_pools(symbols=not no_sym, no_ambiguous=no_amb)
        secret, entropy = generate_random_password(length, pools)

    print(f"\nGenerated Secret : {secret}")
    print(f"Entropy Rating   : {entropy} bits — {classify_entropy(entropy)}")

    if input("\nCopy to clipboard (auto-clears in 30s)? (y/N): ").strip().lower() == "y":
        if copy_to_clipboard(secret, clear_after=30):
            print("Copied to clipboard. Will auto-clear in 30 seconds.")
            time.sleep(30)
        else:
            print("Clipboard utility not available on this system.")


def main() -> None:
    args = parse_args()

    # Launch interactive mode if requested or if run without arguments
    if args.interactive or len(sys.argv) == 1:
        interactive_wizard()
        return

    generated = []
    for _ in range(max(1, args.count)):
        if args.passphrase:
            secret, entropy = generate_passphrase(word_count=max(3, args.words))
        else:
            pools = build_pools(
                lower=True,
                upper=not args.no_upper,
                digits=not args.no_digits,
                symbols=not args.no_symbols,
                no_ambiguous=args.no_ambiguous,
            )
            secret, entropy = generate_random_password(args.length, pools)
        generated.append((secret, entropy))

    for idx, (secret, entropy) in enumerate(generated, start=1):
        display_val = "*" * len(secret) if args.hide else secret
        prefix = f"[{idx}] " if len(generated) > 1 else ""
        print(f"{prefix}{display_val}  |  {entropy} bits ({classify_entropy(entropy)})")

    if args.copy and generated:
        if copy_to_clipboard(generated[0][0], clear_after=30):
            print("\nFirst secret copied to clipboard (auto-clearing in 30s)...")
            time.sleep(30)
        else:
            print("\nWarning: Clipboard utility unavailable on this OS.")


if __name__ == "__main__":
    main()
