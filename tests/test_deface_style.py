import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from pwneye.cli.parser import parse_args
from pwneye.core import engine
from pwneye.core.network import onvif


RGB_COLORSPACE = onvif.ONVIF_RGB_COLORSPACE


class FakeTUI:
    def __init__(self, confirm_answer=True):
        self.confirm_answer = confirm_answer
        self.messages = []

    def _record(self, level, message, kwargs):
        try:
            message = message.format(**kwargs)
        except (KeyError, IndexError, ValueError):
            pass
        self.messages.append((level, message))

    def info(self, message, **kwargs):
        self._record("info", message, kwargs)

    def info2(self, message, **kwargs):
        self._record("info", message, kwargs)

    def warning(self, message, **kwargs):
        self._record("warning", message, kwargs)

    def error(self, message, **kwargs):
        self._record("error", message, kwargs)

    def success(self, message, **kwargs):
        self._record("success", message, kwargs)

    def confirm(self, message, default=False):
        return self.confirm_answer


def osd_options(font_color_colorspaces=(RGB_COLORSPACE,), transparent_max=3):
    return SimpleNamespace(
        TextOption=SimpleNamespace(
            FontSizeRange=SimpleNamespace(Min=8, Max=40),
            FontColor=SimpleNamespace(
                Color=[SimpleNamespace(Colorspace=cs) for cs in font_color_colorspaces],
                Transparent=None,
            ),
            BackgroundColor=SimpleNamespace(
                Color=None,
                Transparent=SimpleNamespace(Min=0, Max=transparent_max),
            ),
        )
    )


def options_client(options):
    service = Mock()
    service.GetProfiles.return_value = [
        SimpleNamespace(
            token="profile-token",
            VideoSourceConfiguration=SimpleNamespace(token="vs-token", SourceToken="vs-token"),
        )
    ]
    service.GetOSDOptions.return_value = options
    client = Mock()
    client.media.return_value = service
    client.media2.return_value = None
    return client


class DefaceStyleParserTests(unittest.TestCase):
    def args(self, *options):
        with patch("sys.argv", ["pwneye", "-t", "192.0.2.1", "--deface", "MSG", *options]):
            return parse_args(Mock())

    def test_style_flags_parse(self):
        args = self.args(
            "--no-darken",
            "--text-color", "#FF0000",
            "--bg-color", "none",
            "--font-size", "24",
        )
        self.assertTrue(args.no_darken)
        self.assertEqual(args.text_color, "ff0000")
        self.assertEqual(args.bg_color, "none")
        self.assertEqual(args.font_size, 24)

    def test_bg_color_accepts_hex(self):
        args = self.args("--bg-color", "#00FF00")
        self.assertEqual(args.bg_color, "00ff00")

    def test_invalid_color_is_rejected(self):
        with patch("sys.argv", ["pwneye", "-t", "192.0.2.1", "--deface", "M", "--text-color", "red"]):
            with self.assertRaises(SystemExit):
                parse_args(Mock())

    def test_invalid_font_size_is_rejected(self):
        with patch("sys.argv", ["pwneye", "-t", "192.0.2.1", "--deface", "M", "--font-size", "0"]):
            with self.assertRaises(SystemExit):
                parse_args(Mock())

    def test_style_flags_require_deface(self):
        for option in ("--no-darken", "--text-color #fff000", "--bg-color none", "--font-size 12"):
            name, _, value = option.partition(" ")
            argv = ["pwneye", "-t", "192.0.2.1"] + ([name, value] if value else [name])
            with patch("sys.argv", argv):
                args = parse_args(Mock())
            tui = FakeTUI()
            result = engine._initialize_environment(args, tui)
            self.assertFalse(result.ok)
            self.assertTrue(
                any(level == "error" and name in message for level, message in tui.messages),
                msg=f"expected an error mentioning {name}",
            )


class DefaceColorTests(unittest.TestCase):
    def test_parse_hex_color(self):
        self.assertEqual(onvif.parse_hex_color("#ff0000"), (255, 0, 0))
        self.assertEqual(onvif.parse_hex_color("00FF80"), (0, 255, 128))
        with self.assertRaises(ValueError):
            onvif.parse_hex_color("12345")
        with self.assertRaises(ValueError):
            onvif.parse_hex_color("gggggg")

    def test_build_osd_color_payload(self):
        payload = onvif.build_osd_color_payload((255, 255, 255))
        self.assertEqual(payload["Color"]["X"], 1.0)
        self.assertEqual(payload["Color"]["Y"], 1.0)
        self.assertEqual(payload["Color"]["Z"], 1.0)
        self.assertEqual(payload["Color"]["Colorspace"], RGB_COLORSPACE)


class DefaceStyleResolveTests(unittest.TestCase):
    def test_empty_style(self):
        resolved, warnings = onvif.resolve_deface_style(options_client(osd_options()), {})
        self.assertEqual(resolved, {})
        self.assertEqual(warnings, [])

    def test_font_size_is_clamped_to_device_range(self):
        resolved, warnings = onvif.resolve_deface_style(
            options_client(osd_options()),
            {"font_size": 100},
        )
        self.assertEqual(resolved["font_size"], 40)
        self.assertTrue(warnings)

    def test_font_size_within_range_is_kept(self):
        resolved, warnings = onvif.resolve_deface_style(
            options_client(osd_options()),
            {"font_size": 24},
        )
        self.assertEqual(resolved["font_size"], 24)
        self.assertEqual(warnings, [])

    def test_rgb_text_color_is_accepted(self):
        resolved, warnings = onvif.resolve_deface_style(
            options_client(osd_options()),
            {"font_color": "#ffffff"},
        )
        self.assertEqual(resolved["font_color"]["Color"]["Colorspace"], RGB_COLORSPACE)
        self.assertEqual(warnings, [])

    def test_unknown_colorspace_warns(self):
        resolved, warnings = onvif.resolve_deface_style(
            options_client(osd_options(font_color_colorspaces=("http://example.com/custom",))),
            {"font_color": "#ffffff"},
        )
        self.assertIn("font_color", resolved)
        self.assertTrue(warnings)

    def test_transparent_background_uses_device_range(self):
        resolved, warnings = onvif.resolve_deface_style(
            options_client(osd_options(transparent_max=3)),
            {"background_color": "none"},
        )
        self.assertEqual(resolved["background"]["transparent"], 3)
        self.assertEqual(warnings, [])

    def test_transparent_background_without_support_warns(self):
        resolved, warnings = onvif.resolve_deface_style(
            options_client(osd_options(transparent_max=None)),
            {"background_color": "none"},
        )
        self.assertNotIn("background", resolved)
        self.assertTrue(warnings)

    def test_invalid_style_values_warn_instead_of_raising(self):
        resolved, warnings = onvif.resolve_deface_style(
            options_client(osd_options()),
            {"font_color": "not-a-color", "background_color": "not-a-color"},
        )
        self.assertEqual(resolved, {})
        self.assertEqual(len(warnings), 2)


class DefacePayloadTests(unittest.TestCase):
    def osd(self):
        return SimpleNamespace(
            token="osd-token",
            Type="Text",
            VideoSourceConfigurationToken=SimpleNamespace(_value_1="vs-token"),
            TextString=SimpleNamespace(
                Type="Plain",
                PlainText="old text",
                FontSize=10,
                FontColor=None,
                BackgroundColor=None,
                IsPersistentText=True,
            ),
        )

    def test_default_payload_is_unchanged(self):
        payload = onvif._build_defaced_osd_payload(self.osd(), "new text")
        self.assertEqual(payload["TextString"]["PlainText"], "new text")
        self.assertEqual(payload["TextString"]["FontSize"], 10)
        self.assertNotIn("FontColor", payload["TextString"])
        self.assertNotIn("BackgroundColor", payload["TextString"])

    def test_style_overrides_existing_text_properties(self):
        style = {
            "font_size": 30,
            "font_color": {"Color": {"X": 1.0, "Y": 1.0, "Z": 1.0, "Colorspace": RGB_COLORSPACE}},
            "background": {"color": {"Color": {"X": 0.0, "Y": 0.0, "Z": 0.0}}, "transparent": 3},
        }
        payload = onvif._build_defaced_osd_payload(self.osd(), "new text", style)
        text_string = payload["TextString"]
        self.assertEqual(text_string["FontSize"], 30)
        self.assertEqual(text_string["FontColor"]["Color"]["X"], 1.0)
        self.assertEqual(text_string["BackgroundColor"]["Transparent"], 3)
        self.assertEqual(text_string["PlainText"], "new text")
        self.assertEqual(text_string["IsPersistentText"], True)


class DefaceEngineTests(unittest.TestCase):
    def setUp(self):
        self.camera = Mock()
        self.tui = FakeTUI()

    def _patch_common(self, darkening=True, text=True):
        entries_patch = patch.object(
            onvif,
            "deface_osd_entries",
            return_value=[{"token": "osd", "status": "updated"}],
        )
        patches = [
            patch.object(onvif, "get_deface_support", return_value={
                "status": "Partial" if not (darkening and text) else "Yes",
                "darkening": darkening,
                "text": text,
                "imaging_error": None,
                "imaging_traceback": None,
            }),
            patch.object(onvif, "resolve_deface_style", return_value=({"font_size": 20}, [])),
            patch.object(onvif, "build_deface_restore_profile", return_value={
                "text_layers": [{"token": "osd"}],
                "imaging": {"token": "vs", "settings": {"Brightness": 50}},
            }),
            patch("pwneye.core.engine.defacedata.save_restore_profile", return_value="/tmp/profile.yaml"),
            entries_patch,
            patch.object(onvif, "verify_defaced_osd_entries", return_value=[{"status": "verified"}]),
            patch.object(onvif, "apply_imaging_blackout", return_value={
                "ok": True,
                "token": "vs-token",
                "applied_fields": {"Brightness": 0},
            }),
            patch.object(onvif, "verify_imaging_blackout", return_value=True),
        ]
        entries_mock = entries_patch.start()
        self.addCleanup(entries_patch.stop)
        for item in patches:
            if item is entries_patch:
                continue
            item.start()
            self.addCleanup(item.stop)
        return entries_mock

    def test_no_darken_skips_imaging_blackout(self):
        self._patch_common()
        blackout = patch.object(
            onvif,
            "apply_imaging_blackout",
            side_effect=AssertionError("imaging blackout must not run with --no-darken"),
        )
        blackout.start()
        self.addCleanup(blackout.stop)

        completed = engine._deface_onvif(
            "192.0.2.1",
            self.camera,
            "MSG",
            self.tui,
            style={"font_size": 20},
            skip_darkening=True,
        )
        self.assertTrue(completed)
        self.assertTrue(
            any("skipped at user request" in message for _, message in self.tui.messages)
        )
        self.assertTrue(
            any(
                level == "success"
                and "has been defaced!" in message
                and "(partially)" not in message
                for level, message in self.tui.messages
            )
        )

    def test_text_style_is_passed_through(self):
        entries_mock = self._patch_common()
        completed = engine._deface_onvif(
            "192.0.2.1",
            self.camera,
            "MSG",
            self.tui,
            style={"font_size": 20},
        )
        self.assertTrue(completed)
        entries_mock.assert_called_once_with(self.camera, "MSG", {"font_size": 20})

    def test_text_only_target_with_no_darken_flag_still_needs_text(self):
        self._patch_common(darkening=True, text=False)
        completed = engine._deface_onvif(
            "192.0.2.1",
            self.camera,
            "MSG",
            self.tui,
            style={},
            skip_darkening=True,
        )
        self.assertFalse(completed)
        self.assertTrue(
            any(level == "error" and "text layer" in message for level, message in self.tui.messages)
        )


if __name__ == "__main__":
    unittest.main()