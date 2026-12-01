"""Foxconn board calibration and native personality regression checks."""
import importlib.util
import json
from pathlib import Path
import plistlib
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load_script(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


payload = load_script("prepare-firmware")
info = load_script("prepare-kext-info")
BOARD_SHA = "294405b80e9e469422244d2da0b1f6fa6b92f1448d82a509edef806a75ad5652"


class FoxconnTests(unittest.TestCase):
    def test_exact_calibration_and_shared_firmware(self):
        files, header, entry = payload.prepare_profile(
            ROOT, ROOT / "firmware", "Ath10kPayloadFoxconn6174",
            payload.FOXCONN_QCA6174_BOARD_KEY, "QCA6174/hw3.2-Foxconn-105b-e0a2",
            ("0x003e", "0x105b", "0xe0a2", "10", "0x05030000u"),
            False, "QCA6174-Foxconn", True, "Ath10kPayload")
        folder = ROOT / "firmware/prepared/QCA6174-Foxconn"
        manifest = json.loads(files[folder / "manifest.json"])
        self.assertEqual(manifest["board_selection"], "board-api2-exact")
        self.assertEqual(manifest["board_sha256"], BOARD_SHA)
        self.assertEqual(manifest["board_bytes"], 8124)
        self.assertNotEqual(files[folder / "board.bin"], payload.select_board(
            (ROOT / "firmware/board-2.bin").read_bytes(), payload.BOARD_KEY))
        generated = "\n".join(header)
        self.assertIn("using Ath10kPayload::kFirmware;", generated)
        self.assertNotIn("static constexpr UInt8 kFirmware[]", generated)
        self.assertIn("0x105b, 0xe0a2", entry)

    def test_missing_board_has_no_generic_fallback(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            shutil.copyfile(ROOT / "firmware/firmware-6.bin", folder / "firmware-6.bin")
            (folder / "board.bin").write_bytes(payload.select_board(
                (ROOT / "firmware/board-2.bin").read_bytes(), payload.BOARD_KEY))
            magic = payload.BOARD_MAGIC
            (folder / "board-2.bin").write_bytes(magic + bytes(-len(magic) % 4))
            with self.assertRaises(payload.BoardNotFound):
                payload.prepare_profile(ROOT, folder, "Foxconn",
                    payload.FOXCONN_QCA6174_BOARD_KEY, "Foxconn",
                    ("0x003e", "0x105b", "0xe0a2", "10", "0x05030000u"),
                    False, "QCA6174-Foxconn", True)

    def test_native_personality_preserves_existing_boards(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Info.plist"
            info.prepare(True, path)
            generated = plistlib.loads(path.read_bytes())
        personalities = generated["IOKitPersonalities"]
        self.assertEqual(set(personalities), {"Lunnen-QCA9377", "LiteOn-QCA6174", "Foxconn-QCA6174"})
        foxconn = personalities["Foxconn-QCA6174"]
        self.assertEqual(foxconn["IOPCIMatch"], "0x003e168c")
        self.assertEqual(foxconn["IOPCISecondaryMatch"], "0xe0a2105b")
        self.assertEqual(foxconn["IONetworkRootType"], "airport")
        self.assertEqual(foxconn["IOClass"], "Ath10kPCIDevice")
        self.assertEqual(personalities["LiteOn-QCA6174"]["IOPCISecondaryMatch"], "0x080711ad")

    def test_diagnostic_profile_does_not_attach_foxconn(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Info.plist"
            info.prepare(True, path, diagnostic_stage=4, p256_diagnostic=True)
            generated = plistlib.loads(path.read_bytes())
        self.assertEqual(set(generated["IOKitPersonalities"]), {"Lunnen-QCA9377"})
        self.assertNotIn("com.apple.iokit.IO80211Family", generated["OSBundleLibraries"])

    def test_other_modes_keep_existing_matches(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Info.plist"
            info.prepare(False, path)
            self.assertEqual(plistlib.loads(path.read_bytes()), plistlib.loads(
                (ROOT / "Ath10kMac.kext/Contents/Info.plist").read_bytes()))
            info.prepare(True, path, ventura=True)
            self.assertEqual(set(plistlib.loads(path.read_bytes())["IOKitPersonalities"]), {"LiteOn-QCA6174"})


if __name__ == "__main__":
    unittest.main()
