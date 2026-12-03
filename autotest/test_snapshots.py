import inspect
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
from _pytest.config import ExitCode

from modflow_devtools.snapshots import ApproxArrayExtension

proj_root = Path(__file__).parents[1]
_module_name = inspect.getmodulename(__file__)
assert _module_name is not None
module_path = Path(_module_name)
snapshot_array = np.array([1.1, 2.2, 3.3])
snapshots_path = proj_root / "autotest" / "__snapshots__"


def test_binary_array_snapshot(array_snapshot):
    assert array_snapshot == snapshot_array
    snapshot_path = (
        snapshots_path / module_path.stem / f"{inspect.currentframe().f_code.co_name}.npy"
    )
    assert snapshot_path.is_file()
    assert np.allclose(np.load(snapshot_path), snapshot_array)


# todo: reinstate if/when we support multiple arrays
# def test_binary_array_snapshot_multi(array_snapshot):
#     arrays = {"ascending": snapshot_array, "descending": np.flip(snapshot_array)}
#     assert array_snapshot == arrays
#     snapshot_path = (
#         snapshots_path
#         / module_path.stem
#         / f"{inspect.currentframe().f_code.co_name}.npy"
#     )
#     assert snapshot_path.is_file()
#     assert np.allclose(np.load(snapshot_path)["ascending"], snapshot_array)
#     assert np.allclose(np.load(snapshot_path)["descending"], np.flip(snapshot_array))


def test_approx_array_snapshot(approx_array_snapshot):
    assert approx_array_snapshot(atol=0.01) == snapshot_array + 0.005
    snapshot_path = (
        snapshots_path / module_path.stem / f"{inspect.currentframe().f_code.co_name}.npy"
    )
    assert snapshot_path.is_file()
    assert np.allclose(np.load(snapshot_path), snapshot_array)


def _npy(data) -> bytes:
    buffer = BytesIO()
    np.save(buffer, data)
    return buffer.getvalue()


def _records(x, name="a"):
    return np.rec.fromarrays(
        [np.array([x, 2.0]), np.array([1, 2]), np.array([name, "b"], dtype=object)],
        names=["x", "i", "name"],
    )


@pytest.mark.parametrize(
    "received, expected, atol, rtol, match",
    [
        pytest.param(np.array([1.0, 2.0]), np.array([1.0, 2.0]), 0.0, 0.0, True, id="exact"),
        pytest.param(np.array([1.0, 2.0]), np.array([1.0, 2.1]), 0.0, 0.0, False, id="no-tol"),
        pytest.param(np.array([1.0, 2.0]), np.array([1.0, 2.05]), 0.1, 0.0, True, id="in-atol"),
        pytest.param(np.array([1.0, 2.0]), np.array([1.0, 2.2]), 0.1, 0.0, False, id="out-atol"),
        pytest.param(np.array([100.0]), np.array([101.0]), 0.0, 0.02, True, id="in-rtol"),
        pytest.param(np.array([100.0]), np.array([103.0]), 0.0, 0.02, False, id="out-rtol"),
        pytest.param(np.array([np.nan]), np.array([np.nan]), 0.0, 0.0, True, id="nan"),
        pytest.param(np.array([1.0, 2.0]), np.array([1.0, 2.0, 3.0]), 1.0, 0.0, False, id="shape"),
        pytest.param(np.array([1, 2]), np.array([1.0, 2.0]), 1.0, 0.0, False, id="dtype"),
        pytest.param(_records(1.0), _records(1.05), 0.1, 0.0, True, id="records"),
        pytest.param(_records(1.0), _records(1.0, "z"), 0.1, 0.0, False, id="records-str"),
    ],
)
def test_approx_array_extension_matches(received, expected, atol, rtol, match):
    extension = type("Approx", (ApproxArrayExtension,), {"atol": atol, "rtol": rtol})()
    assert extension.matches(serialized_data=_npy(received), snapshot_data=_npy(expected)) is match


def test_approx_array_extension_no_snapshot():
    extension = ApproxArrayExtension()
    assert not extension.matches(serialized_data=_npy(snapshot_array), snapshot_data=None)


def test_text_array_snapshot(text_array_snapshot):
    assert text_array_snapshot == snapshot_array
    snapshot_path = (
        snapshots_path / module_path.stem / f"{inspect.currentframe().f_code.co_name}.txt"
    )
    assert snapshot_path.is_file()
    assert np.allclose(np.loadtxt(snapshot_path), snapshot_array)


def test_readable_text_array_snapshot(readable_array_snapshot):
    assert readable_array_snapshot == snapshot_array
    snapshot_path = (
        snapshots_path / module_path.stem / f"{inspect.currentframe().f_code.co_name}.txt"
    )
    assert snapshot_path.is_file()
    assert np.allclose(
        np.fromstring(snapshot_path.read_text().strip("[]\r\n"), sep=" "),
        snapshot_array,
    )


@pytest.mark.meta("test_snapshot_disable")
def test_snapshot_disable_inner(snapshot):
    assert snapshot == "match this!"


@pytest.mark.parametrize("disable", [True, False])
def test_snapshot_disable(disable):
    inner_fn = test_snapshot_disable_inner.__name__
    args = [
        __file__,
        "-v",
        "-s",
        "-k",
        inner_fn,
        "-M",
        "test_snapshot_disable",
    ]
    if disable:
        args.append("--snapshot-disable")
    assert pytest.main(args) == (ExitCode.OK if disable else ExitCode.TESTS_FAILED)


@pytest.mark.meta("test_array_snapshot_disable")
def test_array_snapshot_disable_inner(array_snapshot):
    assert array_snapshot == "can you match that?"


@pytest.mark.parametrize("disable", [True, False])
def test_array_snapshot_disable(disable):
    inner_fn = test_array_snapshot_disable_inner.__name__
    args = [
        __file__,
        "-v",
        "-s",
        "-k",
        inner_fn,
        "-M",
        "test_array_snapshot_disable",
    ]
    if disable:
        args.append("--snapshot-disable")
    assert pytest.main(args) == (ExitCode.OK if disable else ExitCode.TESTS_FAILED)


@pytest.mark.meta("test_approx_array_snapshot_disable")
def test_approx_array_snapshot_disable_inner(approx_array_snapshot):
    assert approx_array_snapshot(atol=1.0) == "can you match that?"


@pytest.mark.parametrize("disable", [True, False])
def test_approx_array_snapshot_disable(disable):
    inner_fn = test_approx_array_snapshot_disable_inner.__name__
    args = [
        __file__,
        "-v",
        "-s",
        "-k",
        inner_fn,
        "-M",
        "test_approx_array_snapshot_disable",
    ]
    if disable:
        args.append("--snapshot-disable")
    assert pytest.main(args) == (ExitCode.OK if disable else ExitCode.TESTS_FAILED)


@pytest.mark.meta("test_approx_array_snapshot_update")
def test_approx_array_snapshot_update_inner(approx_array_snapshot):
    assert approx_array_snapshot(atol=0.1) == snapshot_array + 0.01


def test_approx_array_snapshot_update(tmp_path):
    inner_fn = test_approx_array_snapshot_update_inner.__name__
    snapshot_path = snapshots_path / module_path.stem / f"{inner_fn}.npy"
    np.save(snapshot_path, snapshot_array)
    try:
        args = [
            __file__,
            "-v",
            "-s",
            "-k",
            inner_fn,
            "-M",
            "test_approx_array_snapshot_update",
            "--snapshot-update",
            f"--rootdir={tmp_path}",
        ]
        assert pytest.main(args) == ExitCode.OK
        assert np.array_equal(np.load(snapshot_path), snapshot_array + 0.01)
    finally:
        snapshot_path.unlink(missing_ok=True)
