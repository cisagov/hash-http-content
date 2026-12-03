"""Tests for hash_http_content URL hashing functionality."""

# Standard Python Libraries
import hashlib
import json
import os.path

# Third-Party Libraries
from bs4 import Comment, Tag
import pytest

# cisagov Libraries
import hash_http_content

# Hashing algorithm to use for testing.
HASH_ALGORITHM = "sha256"
# Alternate encoding to verify conversion to utf-8
ALT_ENCODING = "utf-16"
# Files with test values
TEST_VALUE_SOURCES = {
    "html_dynamic": "tests/files/testing_dynamic.html",
    "html_dynamic_bytes": "tests/files/testing_html_dynamic.bin",
    "html_static": "tests/files/testing_static.html",
    "html_static_bytes": "tests/files/testing_html_static.bin",
    "json": "tests/files/testing.json",
    "plaintext": "tests/files/testing.txt",
    "raw_bytes": "tests/files/testing.bin",
}
# Digests expected for each test
EXPECTED_DIGESTS = {
    "html_dynamic": "3a6f9739ba635b5bfe57246ebf137f00df890a200b6dca01388f05d81479098a",
    "html_static": "206794946ac5783ddbaa03713fe9eba7be069d970731b20a7f6cadb5d845680f",
    "json": "25ba3da8ab38c80c8d1e6162caeb1924a777b04b7351ce31176f7bef9cd6584d",
    "plaintext": "d09107e7b64bee9d7375d734a7bfc9cc316d7c48695722be3ec2218659d59be5",
    "raw_bytes": "5f78c33274e43fa9de5659265c1d917e25c03722dcb0b8d27db8d5feaa813953",
}


@pytest.mark.parametrize("algorithm", hashlib.algorithms_available)
def test_get_hasher(algorithm):
    """Verify that the desired hashing object is created."""
    assert hash_http_content.hasher.get_hasher(algorithm).name == algorithm


def test_hash_hash_digest():
    """Verify that an expected hash digest is generated."""
    expected_digest = "d5f8f30f25636b1f3efc2f52a0a8724c9ffa280875a1fc9a92cfe3f644b7d5c3"
    digest = hash_http_content.hasher.get_hash_digest(HASH_ALGORITHM, b"cisagov")
    assert digest == expected_digest


def test_init_browser():
    """Ensure that a browser object is initialized."""
    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    assert hasher._browser is None
    # Call through name mangling
    hasher._UrlHasher__init_browser()
    assert hasher._browser is not None


@pytest.mark.parametrize(
    "tag,expected",
    [
        (Tag(name="html", parent=Tag(name="[document]")), False),
        (Tag(name="", parent=Tag(name="script")), False),
        (Tag(name="", parent=Tag(name="style")), False),
        (Comment("Testing page."), False),
        (Tag(name="", parent=Tag(name="title")), True),
        (Tag(name="", parent=Tag(name="p")), True),
    ],
)
def test__is_visible_element(tag, expected):
    """Verify that elements are correctly identified as visible or not."""
    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    assert hasher._is_visible_element(tag) == expected


def test_handle_raw_bytes():
    """Test the handler for bytes of an unspecified format and encoding."""
    with open(TEST_VALUE_SOURCES["raw_bytes"], "rb") as f:
        # Work around the end-of-file-fixer pre-commit hook
        test_bytes = f.read().rstrip()

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher._handle_raw_bytes(test_bytes, None)

    assert result.hash == EXPECTED_DIGESTS["raw_bytes"]
    assert result.contents == test_bytes


def test_handle_plaintext():
    """Test the handler with plaintext in utf-8 encoding."""
    with open(TEST_VALUE_SOURCES["plaintext"]) as f:
        test_value = f.read()
    test_bytes = bytes(test_value, "utf-8")

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher._handle_plaintext(test_bytes, None)

    assert result.hash == EXPECTED_DIGESTS["plaintext"]
    assert result.contents == test_bytes


def test_handle_plaintext_with_encoding():
    """Test the handler converting to utf-8 encoding."""
    with open(TEST_VALUE_SOURCES["plaintext"]) as f:
        test_value = f.read()
    test_bytes = bytes(test_value, ALT_ENCODING)
    expected_bytes = bytes(test_value, "utf-8")

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher._handle_plaintext(test_bytes, ALT_ENCODING)

    assert result.hash == EXPECTED_DIGESTS["plaintext"]
    assert result.contents == expected_bytes


def test_handle_json():
    """Test the handler with JSON in utf-8 encoding."""
    with open(TEST_VALUE_SOURCES["json"]) as f:
        test_value = f.read()
    test_bytes = bytes(test_value, "utf-8")
    expected_bytes = bytes(
        json.dumps(json.loads(test_value), separators=(",", ":"), sort_keys=True),
        "utf-8",
    )

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher._handle_json(test_bytes, None)

    assert result.hash == EXPECTED_DIGESTS["json"]
    assert result.contents == expected_bytes


def test_handle_json_with_encoding():
    """Test the handler converting JSON to utf-8 encoding."""
    with open(TEST_VALUE_SOURCES["json"]) as f:
        test_value = f.read()
    test_bytes = bytes(test_value, ALT_ENCODING)
    expected_bytes = bytes(
        json.dumps(json.loads(test_value), separators=(",", ":"), sort_keys=True),
        "utf-8",
    )

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher._handle_json(test_bytes, ALT_ENCODING)

    assert result.hash == EXPECTED_DIGESTS["json"]
    assert result.contents == expected_bytes


def test_handle_html_static():
    """Test the handler with static HTML in utf-8 encoding."""
    with open(TEST_VALUE_SOURCES["html_static"]) as f:
        test_value = f.read()
    test_bytes = bytes(test_value, "utf-8")
    with open(TEST_VALUE_SOURCES["html_static_bytes"], "rb") as f:
        # Work around the end-of-file-fixer pre-commit hook
        expected_bytes = f.read().rstrip()

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher._handle_html(test_bytes, None)

    assert result.hash == EXPECTED_DIGESTS["html_static"]
    assert result.contents == expected_bytes


def test_handle_html_static_with_encoding():
    """Test the handler converting static HTML to utf-8 encoding."""
    with open(TEST_VALUE_SOURCES["html_static"]) as f:
        test_value = f.read()
    test_bytes = bytes(test_value, ALT_ENCODING)
    with open(TEST_VALUE_SOURCES["html_static_bytes"], "rb") as f:
        # Work around the end-of-file-fixer pre-commit hook
        expected_bytes = f.read().rstrip()

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher._handle_html(test_bytes, ALT_ENCODING)

    assert result.hash == EXPECTED_DIGESTS["html_static"]
    assert result.contents == expected_bytes


def test_handle_html_dynamic():
    """Test the handler with dynamic HTML in utf-8 encoding."""
    with open(TEST_VALUE_SOURCES["html_dynamic"]) as f:
        test_value = f.read()
    test_bytes = bytes(test_value, "utf-8")
    with open(TEST_VALUE_SOURCES["html_dynamic_bytes"], "rb") as f:
        # Work around the end-of-file-fixer pre-commit hook
        expected_bytes = f.read().rstrip()

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher._handle_html(test_bytes, None)

    assert result.hash == EXPECTED_DIGESTS["html_dynamic"]
    assert result.contents == expected_bytes


def test_handle_html_dynmamic_with_encoding():
    """Test the handler converting dynamic HTML to utf-8 encoding."""
    with open(TEST_VALUE_SOURCES["html_dynamic"]) as f:
        test_value = f.read()
    test_bytes = bytes(test_value, ALT_ENCODING)
    with open(TEST_VALUE_SOURCES["html_dynamic_bytes"], "rb") as f:
        # Work around the end-of-file-fixer pre-commit hook
        expected_bytes = f.read().rstrip()

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher._handle_html(test_bytes, ALT_ENCODING)

    assert result.hash == EXPECTED_DIGESTS["html_dynamic"]
    assert result.contents == expected_bytes


def test_hash_url_html_status_200():
    """Test against a URL that returns HTML content from an existing location."""
    test_url = "https://example.com"
    expected_digest = "d003f90bc10db991b76e6fb480123cfce2cbb2b2784abe687fccccfa7ecacad8"

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher.hash_url(test_url)

    assert result.status == 200
    assert result.is_redirect is False
    assert result.hash == expected_digest


def test_hash_url_html_status_404():
    """Test against a URL that returns HTML content from a missing location."""
    test_url = "https://example.com/404"
    expected_digest = "d003f90bc10db991b76e6fb480123cfce2cbb2b2784abe687fccccfa7ecacad8"

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher.hash_url(test_url)

    assert result.status == 404
    assert result.is_redirect is False
    assert result.hash == expected_digest


def test_hash_url_with_redirect():
    """Test against a URL that redirects and has no content-type parameters."""
    test_url = "http://rules.ncats.cyber.dhs.gov"

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher.hash_url(test_url)

    assert result.status == 200
    assert result.is_redirect is True


def test_browser_additional_options():
    """Verify that additional options are used in invoking the browser."""
    # These options are expected for an AWS Lambda style environment
    options = {
        "headless": True,
        "args": [
            "--no-sandbox",
            "--single-process",
            "--disable-dev-shm-usage",
            "--disable-gpu",
            "--no-zygote",
        ],
        "executablePath": "tests/files/serverless-chrome",
    }
    with open(TEST_VALUE_SOURCES["plaintext"]) as f:
        test_value = f.read()
    test_bytes = bytes(test_value, ALT_ENCODING)
    expected_bytes = bytes(test_value, "utf-8")

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM, browser_options=options)
    result = hasher._handle_plaintext(test_bytes, ALT_ENCODING)

    assert hasher._UrlHasher__browser_options == options
    assert result.hash == EXPECTED_DIGESTS["plaintext"]
    assert result.contents == expected_bytes


def test_browser_with_specified_executable():
    """Test running with the executablePath option."""
    serverless_chrome_path = "tests/files/headless-chromium"
    # If this file does not exist, do not perform this test.
    if not os.path.isfile(serverless_chrome_path):
        pytest.skip("no serverless-chrome binary found")

    # These options are expected for an AWS Lambda style environment
    options = {
        "headless": True,
        "args": [
            "--no-sandbox",
            "--single-process",
            "--disable-dev-shm-usage",
            "--disable-gpu",
            "--no-zygote",
        ],
        "executablePath": serverless_chrome_path,
    }

    with open(TEST_VALUE_SOURCES["plaintext"]) as f:
        test_value = f.read()
    test_bytes = bytes(test_value, ALT_ENCODING)
    expected_bytes = bytes(test_value, "utf-8")

    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM, browser_options=options)
    result = hasher._handle_plaintext(test_bytes, ALT_ENCODING)

    assert hasher._UrlHasher__browser_options == options
    assert result.hash == EXPECTED_DIGESTS["plaintext"]
    assert result.contents == expected_bytes


# Known answer digests taken from the published SHA2, SHA3, and BLAKE2 test
# vectors. These pin get_hash_digest to externally defined values rather than
# to the output of the library under test.
KNOWN_ANSWER_DIGESTS = [
    ("md5", b"abc", "900150983cd24fb0d6963f7d28e17f72"),
    ("sha1", b"abc", "a9993e364706816aba3e25717850c26c9cd0d89d"),
    ("sha224", b"abc", "23097d223405d8228642a477bda255b32aadbce4bda0b3f7e36c9da7"),
    ("sha256", b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    (
        "sha256",
        b"abc",
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    ),
    (
        "sha384",
        b"abc",
        "cb00753f45a35e8bb5a03d699ac65007272c32ab0eded1631a8b605a43ff5bed8086072ba1e7cc2358baeca134c825a7",
    ),
    (
        "sha512",
        b"abc",
        "ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a2192992a274fc1a836ba3c23a3feebbd454d4423643ce80e2a9ac94fa54ca49f",
    ),
    (
        "sha3_256",
        b"abc",
        "3a985da74fe225b2045c172d6bd390bd855f086e3e9d525b46bfe24511431532",
    ),
    (
        "sha3_512",
        b"abc",
        "b751850b1a57168a5693cd924b6b096e08f621827444f70d884f5d0240d2712e10e116e9192af3c91a7ec57647e3934057340b4cf408d5a56592f8274eec53f0",
    ),
    (
        "blake2b",
        b"abc",
        "ba80a53f981c4d0d6a2797b69f12f6e94c212f14685ac4b74b12bb6fdbffa2d17d87c5392aab792dc252d5de4533cc9518d38aa8dbf1925ab92386edd4009923",
    ),
    (
        "blake2s",
        b"abc",
        "508c5e8c327c14e2e1a72ba34eeb452f37458b209ed63a294d999b4c86675982",
    ),
]


@pytest.mark.parametrize("algorithm,contents,expected", KNOWN_ANSWER_DIGESTS)
def test_get_hash_digest_known_answers(algorithm, contents, expected):
    """Verify digests against published known answer values."""
    assert hash_http_content.hasher.get_hash_digest(algorithm, contents) == expected


def test_get_hash_digest_is_deterministic():
    """Verify that hashing the same content twice yields the same digest."""
    first = hash_http_content.hasher.get_hash_digest(HASH_ALGORITHM, b"cisagov")
    second = hash_http_content.hasher.get_hash_digest(HASH_ALGORITHM, b"cisagov")
    assert first == second


def test_get_hash_digest_rejects_unknown_algorithm():
    """Verify that an unsupported algorithm raises a ValueError."""
    with pytest.raises(ValueError):
        hash_http_content.hasher.get_hash_digest("not_a_real_hash", b"abc")


def test_get_hasher_rejects_unknown_algorithm():
    """Verify that requesting an unsupported hashing object raises a ValueError."""
    with pytest.raises(ValueError):
        hash_http_content.hasher.get_hasher("not_a_real_hash")


def test_handle_json_is_independent_of_key_order():
    """Verify that JSON key order does not change the resulting digest."""
    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    one = hasher._handle_json(b'{"b": 1, "a": 2}', None)
    two = hasher._handle_json(b'{"a": 2, "b": 1}', None)
    assert one.hash == two.hash
    assert one.contents == two.contents


def test_handle_json_is_independent_of_insignificant_whitespace():
    """Verify that insignificant JSON whitespace does not change the digest."""
    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    spaced = hasher._handle_json(b'{\n    "a": 2,\n    "b": 1\n}', None)
    compact = hasher._handle_json(b'{"a":2,"b":1}', None)
    assert spaced.hash == compact.hash
    assert spaced.contents == compact.contents


def test_handle_json_canonical_contents():
    """Verify that handled JSON is canonicalized with sorted keys."""
    hasher = hash_http_content.UrlHasher(HASH_ALGORITHM)
    result = hasher._handle_json(b'{"b": 1, "a": 2}', None)
    expected = bytes(
        json.dumps({"a": 2, "b": 1}, separators=(",", ":"), sort_keys=True),
        "utf-8",
    )
    assert result.contents == expected
