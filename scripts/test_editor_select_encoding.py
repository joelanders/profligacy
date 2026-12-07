#!/usr/bin/env python3
"""EG / LFO select rows of the deep editor store mod-source numbers.

The rows whose choices are EG1..A.EG or LFO1..LFO4 hold the firmware's
mod-source numbers (EG1-4, P.EG, A.EG = 1-6; LFO1-4 = 7-10), not the 0-based
index of the choice.  The firmware's Init Program, embedded in the editor,
carries such values, so the encoding can be checked without a ROM.  The decode
functions are taken from index.html and run in Node when it is installed.
"""

from __future__ import annotations

import base64
import csv
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "src/editor/index.html"
MANIFEST = ROOT / "src/editor/deep_editor_manifest.tsv"

EG_CHOICES = "EG1|EG2|EG3|EG4|P.EG|A.EG"
LFO_CHOICES = "LFO1|LFO2|LFO3|LFO4"
OSC_SET_OFFSET = 138          # which pair of oscillator models the program uses
OSC_SLOT_BASE = (172, 220)    # start of the OSC1 / OSC2 model-specific block
STANDARD_PAIR = 0             # OSC set 0: Standard + Standard


def init_program() -> bytes:
    html = HTML.read_text(encoding="utf-8")
    match = re.search(r"const FIRMWARE_INIT_V17 = Uint8Array\.from\(atob\(([^)]*)\)", html)
    if not match:
        raise AssertionError("FIRMWARE_INIT_V17 not found in index.html")
    return base64.b64decode("".join(re.findall(r'"([^"]*)"', match.group(1))))


def select_rows() -> list[dict[str, str]]:
    with MANIFEST.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    return [r for r in rows if r["kind"] == "program" and r["enum"] in (EG_CHOICES, LFO_CHOICES)]


def js_function(html: str, name: str) -> str:
    start = html.index("function " + name + "(")
    depth = 0
    for position in range(html.index("{", start), len(html)):
        if html[position] == "{":
            depth += 1
        elif html[position] == "}":
            depth -= 1
            if depth == 0:
                return html[start:position + 1]
    raise AssertionError("unterminated function " + name)


class SelectEncodingTests(unittest.TestCase):
    def test_select_rows_are_whole_bytes_with_index_ranges(self) -> None:
        rows = select_rows()
        self.assertEqual(19, len(rows))
        for row in rows:
            with self.subTest(param=row["param"], name=row["name"]):
                self.assertEqual("enum", row["value_type"])
                self.assertFalse(row["bit_width"])   # trailing empty fields are trimmed in the TSV
                self.assertEqual("0", row["min"])
                self.assertEqual("5" if row["enum"] == EG_CHOICES else "3", row["max"])
                self.assertIn("mod-source number", row["notes"])

    def test_init_program_stores_mod_source_numbers(self) -> None:
        init = init_program()
        self.assertEqual(535, len(init))
        self.assertEqual(STANDARD_PAIR, init[OSC_SET_OFFSET])
        checked = 0
        for row in select_rows():
            offset = int(row["primary_offset"])
            if row["section"] == "OSC-Specific Blocks":
                if row["subsection"] != "Std.OSC":
                    continue          # the Init Program uses the Standard model in both slots
                offsets = [base + offset for base in OSC_SLOT_BASE]
            else:
                offsets = [offset]
            low, high = (1, 6) if row["enum"] == EG_CHOICES else (7, 10)
            for absolute in offsets:
                with self.subTest(param=row["param"], name=row["name"], offset=absolute):
                    self.assertGreaterEqual(init[absolute], low)
                    self.assertLessEqual(init[absolute], high)
                    checked += 1
        self.assertEqual(11, checked)   # nine program rows and Std.OSC Wave Form Mod.LFO in two slots
        self.assertEqual(9, init[325])  # Filter 1 Cutoff Frequency Mod.LFO = LFO3
        self.assertEqual(6, init[353])  # Amp 1 Amplitude Mod.EG = A.EG
        self.assertEqual(10, init[404])  # Chorus/Flanger LFO Select = LFO4

    def test_legacy_knob_table_uses_the_performance_knob_offsets(self) -> None:
        html = HTML.read_text(encoding="utf-8")
        with MANIFEST.open(newline="", encoding="utf-8") as handle:
            rows = {r["param"]: r for r in csv.DictReader(handle, delimiter="\t")
                    if r["kind"] == "program" and r["name"].startswith("PE Nob")}
        for knob in range(1, 6):
            param = str(634 + knob)
            with self.subTest(knob=knob):
                self.assertIn('{l:"PE%d",p:%s,min:0,max:127,off:%s,' % (knob, param, rows[param]["primary_offset"]),
                              html)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_decode_treats_out_of_range_select_bytes_as_unknown(self) -> None:
        html = HTML.read_text(encoding="utf-8")
        script = "\n".join(js_function(html, name)
                           for name in ("selectBase", "selectOutOfRange", "decodedRawByte"))
        script += """
const lfo={value_type:"enum",min:0,max:3,enum:["LFO1","LFO2","LFO3","LFO4"]};
const eg={value_type:"enum",min:0,max:5,enum:["EG1","EG2","EG3","EG4","P.EG","A.EG"]};
const plain={value_type:"continuous",min:0,max:99};
const bipolar={value_type:"bipolar",min:-99,max:99};
console.log(JSON.stringify({
  lfo:[0,3,6,7,9,10,11,255].map(b=>decodedRawByte(lfo,b)),
  eg:[0,1,6,7,255].map(b=>decodedRawByte(eg,b)),
  plain:[0,50,99,120].map(b=>decodedRawByte(plain,b)),
  bipolar:[0,99,157,255].map(b=>decodedRawByte(bipolar,b)),
}));
"""
        result = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        decoded = json.loads(result.stdout)
        # A byte that is no mod-source number of the row's kind (0 from an older editor build, or
        # another kind's number) is unknown, never the first or last choice.
        self.assertEqual([None, None, None, 0, 2, 3, None, None], decoded["lfo"])
        self.assertEqual([None, 0, 5, None, None], decoded["eg"])
        # Rows that are not selects keep their clamping.
        self.assertEqual([0, 50, 99, 99], decoded["plain"])
        self.assertEqual([0, 99, -99, -1], decoded["bipolar"])


if __name__ == "__main__":
    unittest.main()
