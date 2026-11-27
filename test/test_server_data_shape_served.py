"""The served application's tests of test_server_data_shape.py.

Split from test_server_data_shape.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_server_data_shape.py.
"""
import pytest  # noqa: F401

import test_server_data_shape as _src
from split_helpers import helpers_of
from test_server_data_shape import (  # noqa: F401
    ServerAppBuilder, _flat_payload, _server_frame, _standalone_frame,
    _wrapped_payload, exec_app, json, make_spec, os, pd, tmpdir_path)


class TestStringVariablesSurvive:
    """The live defect: real Stata data, strings turned to NaN."""

    def test_a_string_column_is_not_coerced_to_nan(self, tmpdir_path):
        df = _server_frame(_flat_payload(), tmpdir_path)
        assert "make" in df.columns
        assert df["make"].notna().all(), (
            "every value of a string variable became NaN; the loader asks "
            "for `variableTypeIsString' and real jsonio emits "
            "`variableIsString'"
        )
        assert str(df["make"].iloc[0]) == "car0", df["make"].iloc[0]

    def test_a_numeric_column_is_still_numeric(self, tmpdir_path):
        df = _server_frame(_flat_payload(), tmpdir_path)
        assert pd.api.types.is_numeric_dtype(df["mpg"])
        assert float(df["mpg"].iloc[0]) == 12.0

    def test_the_legacy_key_still_works(self, tmpdir_path):
        """Some payloads carry the other spelling; accept both."""
        payload = _flat_payload()
        payload["variableTypeIsString"] = payload.pop("variableIsString")
        df = _server_frame(payload, tmpdir_path)
        assert str(df["make"].iloc[0]) == "car0"

    def test_both_loaders_agree(self, tmpdir_path):
        srv = _server_frame(_flat_payload(), tmpdir_path)
        std = _standalone_frame(_flat_payload(), tmpdir_path)
        assert list(srv.columns) == list(std.columns)
        assert len(srv) == len(std)
        assert [str(v) for v in srv["make"]] == [str(v) for v in std["make"]]


class TestAWrappedPayloadIsUnwrapped(helpers_of(_src.TestAWrappedPayloadIsUnwrapped)):
    def test_a_wrapped_payload_yields_rows(self, tmpdir_path):
        df = _server_frame(_wrapped_payload(), tmpdir_path)
        assert len(df) == 6, (
            "a StataJSON-wrapped payload gave the app zero rows, so its "
            "ColumnDataSource is empty and every glyph refers to a column "
            "that does not exist"
        )

    def test_a_wrapped_payload_has_the_columns(self, tmpdir_path):
        df = _server_frame(_wrapped_payload(), tmpdir_path)
        assert {"mpg", "make"} <= set(df.columns)

    def test_both_shapes_give_the_same_frame(self, tmpdir_path):
        flat = _server_frame(_flat_payload(), tmpdir_path)
        wrapped = _server_frame(_wrapped_payload(), tmpdir_path)
        assert list(flat.columns) == list(wrapped.columns)
        assert len(flat) == len(wrapped)


class TestVariableLabelsSurviveToo(helpers_of(_src.TestVariableLabelsSurviveToo)):
    def test_the_label_reaches_the_app(self, tmpdir_path):
        spec = make_spec([{"type": "scatter", "yvar": "mpg", "xvar": "mpg",
                           "options": {}}])
        sp = os.path.join(tmpdir_path, "s.json")
        dp = os.path.join(tmpdir_path, "d.json")
        op = os.path.join(tmpdir_path, "app.py")
        with open(sp, "w") as f:
            json.dump(spec, f)
        with open(dp, "w") as f:
            json.dump(_wrapped_payload(), f)
        ServerAppBuilder(sp, dp).build(op)
        with open(op, encoding="utf-8") as fh:
            src = fh.read()
        ns: dict = {}
        exec_app(src.split("if __name__ !=")[0], op, ns)
        _spec, _df, meta = ns["_load_spec_and_data"]()
        assert meta["var_labels"].get("mpg") == "Mileage (mpg)"
