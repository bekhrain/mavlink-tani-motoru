import mavlink_tani


def test_package_importable():
    assert hasattr(mavlink_tani, "__version__")


def test_version_string():
    assert mavlink_tani.__version__ == "0.1.0"
