from browser_harvest import (
    is_datadome_slider_html,
    is_canlii_native_captcha_html,
    is_recaptcha_html,
    page_ip_blocked_html,
)
import captcha_auto
import io
from PIL import Image, ImageDraw


class FakeSB:
    def __init__(self):
        self.clicked = []
        self.switched = False

    def is_element_present(self, selector):
        return True

    def find_element(self, selector):
        return self

    def switch_to_frame(self, frame, timeout=2):
        self.switched = True

    def switch_to_default_content(self):
        self.switched = False

    def click(self, selector, timeout=2):
        self.clicked.append(selector)


def test_datadome_slider_detection():
    assert is_datadome_slider_html("<html>geo.captcha-delivery.com/captcha/</html>")
    assert is_datadome_slider_html("Please enable JS to disable datadome protection")
    assert not is_datadome_slider_html("<html><title>CanLII - Ontario</title></html>")


def test_native_captcha_detection():
    assert is_canlii_native_captcha_html("Proceed with our captcha")
    assert is_canlii_native_captcha_html("calls upon users accessing")


def test_recaptcha_detection():
    assert is_recaptcha_html("<html><div class='g-recaptcha'></div></html>")
    assert is_recaptcha_html("<iframe src='https://www.google.com/recaptcha/api2/anchor'></iframe>")


def test_page_ip_blocked_detection():
    assert page_ip_blocked_html("Access is temporarily blocked")
    assert page_ip_blocked_html("You have been blocked by DataDome")


def test_try_recaptcha_auto_solve():
    sb = FakeSB()
    captcha_auto._LAST_ATTEMPT = 0.0
    res = captcha_auto._try_recaptcha_checkbox(sb, quiet=True)
    assert res is True
    assert len(sb.clicked) > 0


def test_ddddocr_classification():
    import ddddocr

    ocr = ddddocr.DdddOcr(show_ad=False)
    assert ocr is not None

    # Create a simple synthetic image with text 'ABCD'
    img = Image.new("RGB", (120, 50), color=(255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((10, 10), "ABCD", fill=(0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    text = captcha_auto._ocr_bytes(buf.getvalue())
    assert isinstance(text, str)


def test_ddddocr_none_safety():
    # Verify that None, empty, or invalid input returns '' safely without raising NoneType error
    assert captcha_auto._ocr_bytes(None) == ""
    assert captcha_auto._ocr_bytes(b"") == ""
    assert captcha_auto._ocr_bytes(b"short") == ""



