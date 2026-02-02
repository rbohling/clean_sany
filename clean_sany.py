import unicodedata
import argparse
from typing import List, Tuple

# Replace forbidden characters with a space to preserve fixed-width alignment
FORBIDDEN_TO_SPACE = str.maketrans({
    '!': ' ',
    '@': ' ',
    '#': ' ',
    '$': ' ',
    '%': ' ',
    '^': ' ',
    '&': ' ',
    '*': ' ',
    '(': ' ',
    ')': ' ',
    '_': ' ',
    '-': ' ',
    '+': ' ',
    '=': ' ',
    '{': ' ',
    '[': ' ',
    '}': ' ',
    ']': ' ',
    '\\': ' ',
    '|': ' ',
    ':': ' ',
    '"': ' ',
    "'": ' ',
    '<': ' ',
    '>': ' ',
    ',': ' ',
    '.': ' ',
    '?': ' ',
    '/': ' ',
    '“': ' ', '”': ' ',
    '‘': ' ', '’': ' ',
    '\t': '\t',
})

# Zero-width / invisible characters that would collapse column positions if removed
ZERO_WIDTH_REPLACE = {
    '\u200B': ' ',  # ZERO WIDTH SPACE
    '\u200C': ' ',  # ZERO WIDTH NON-JOINER
    '\u200D': ' ',  # ZERO WIDTH JOINER
    '\uFEFF': ' ',  # ZERO WIDTH NO-BREAK SPACE (BOM)
}

def sanitize_line(line: str) -> str:
    """Sanitize a single line while preserving character count (except newline).

    Replacements map each problematic character to a single space (or other
    single-char replacement) so fixed-width alignment is preserved.
    """
    # Preserve newline exactly
    newline = "\n" if line.endswith("\n") else ""
    core = line[:-1] if newline else line

    # Normalize unicode and strip diacritics (é -> e) — keeps char count stable
    core = unicodedata.normalize("NFKD", core)
    core = "".join(ch for ch in core if not unicodedata.combining(ch))

    # Replace known zero-width / invisible characters with a visible space
    for wz, rep in ZERO_WIDTH_REPLACE.items():
        core = core.replace(wz, rep)

    # Normalize odd spaces and dashes
    core = core.replace("\u00A0", " ")   # NBSP -> space
    core = core.replace("–", "-").replace("—", "-")

    # Replace forbidden characters with space (keeps column alignment)
    core = core.translate(FORBIDDEN_TO_SPACE)

    # Replace any non-printable or control code with a single space
    out_chars = []
    for ch in core:
        if ch.isprintable():
            out_chars.append(ch)
        else:
            out_chars.append(' ')
    core = ''.join(out_chars)

    # Final guarantee: remove any remaining special characters
    special_chars = "!@#$%^&*()_-+={[}]\\|:\"'<>,.?/"
    for char in special_chars:
        core = core.replace(char, " ")

    return core + newline


def find_special_characters(line: str) -> List[Tuple[int, str, str]]:
    """Return list of (index, char, description) for special/non-ASCII/invisible chars."""
    found = []
    for i, ch in enumerate(line.rstrip('\n')):
        cp = ord(ch)
        # Flag if non-ASCII printable, control, zero-width, or category C (other/control)
        if not (32 <= cp <= 126) and ch != '\t':
            name = None
            try:
                name = unicodedata.name(ch)
            except ValueError:
                name = unicodedata.category(ch)
            found.append((i, ch, f'U+{cp:04X} {name}'))
    return found


def scan_and_report(input_path: str, report_path: str = None) -> List[str]:
    """Scan the file and return a list of human-readable report lines.

    If `report_path` is provided, writes the report to that path as well.
    """
    report_lines: List[str] = []
    with open(input_path, 'r', encoding='utf-8', errors='replace', newline='') as fin:
        for lineno, line in enumerate(fin, start=1):
            specials = find_special_characters(line)
            if specials:
                for idx, ch, desc in specials:
                    # Show the problematic char repr and its context
                    ctx = line.rstrip('\n')
                    report_lines.append(f"Line {lineno}, Col {idx+1}: {desc} -> {repr(ch)} | {ctx}")
    if report_path and report_lines:
        with open(report_path, 'w', encoding='utf-8', newline='') as rf:
            rf.write('\n'.join(report_lines) + '\n')
    return report_lines


def sanitize_file(input_path: str, output_path: str) -> None:
    with open(input_path, "r", encoding="utf-8", errors="replace", newline="") as fin, \
         open(output_path, "w", encoding="utf-8", newline="") as fout:
        for line in fin:
            fout.write(sanitize_line(line))


def _cli():
    p = argparse.ArgumentParser(description='Sanitize fixed-width text while preserving column alignment')
    p.add_argument('input', help='Input file path')
    p.add_argument('output', nargs='?', help='Output file path (defaults to input + .cleaned)')
    p.add_argument('--report', action='store_true', help='Scan and print a report of special characters')
    p.add_argument('--report-file', help='Write report to this file')
    args = p.parse_args()

    inp = args.input
    out = args.output or inp + '.cleaned'

    if args.report:
        rpt = args.report_file or (inp + '.report')
        found = scan_and_report(inp, rpt)
        if found:
            for line in found:
                print(line)
        else:
            print('No special characters found.')

    sanitize_file(inp, out)
    print(f'Wrote cleaned file to: {out}')


if __name__ == '__main__':
    _cli()
