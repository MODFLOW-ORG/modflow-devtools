import io
import json
import re
import tomllib
from pathlib import Path

import pytest
import yaml

from modflow_devtools.dfn.schema import Dfn
from modflow_devtools.dfns import fetch_dfns, migrate
from modflow_devtools.dfns import schema as v2
from modflow_devtools.dfns.migrate_to_v2_0_0_dev2 import (
    _fix_model_nam_package_keys,
    _fix_model_name_relations,
    _fix_mvr_relations,
    _fix_scoped_index_keys,
    _fix_spc_relations,
    _fix_ssm_relations,
    to_v2_0_0_dev2,
)
from modflow_devtools.dfns.migrate_to_v2_0_0_dev3 import to_v2_0_0_dev3

FORMATS = ["yaml", "toml", "json"]
MF6_OWNER = "MODFLOW-ORG"
MF6_REPO = "modflow6"
MF6_REF = "4e143b852638eeaa8bf8c3d8b93af58471219fd7"


def _load(path: Path, fmt: str) -> dict:
    if fmt == "toml":
        with path.open("rb") as f:
            return tomllib.load(f)
    elif fmt == "json":
        with path.open() as f:
            return json.load(f)
    else:
        with path.open() as f:
            return yaml.safe_load(f)


@pytest.fixture(scope="module")
def dfn_dir(module_tmpdir):
    pytest.importorskip("boltons")
    path = module_tmpdir / "dfn"
    path.mkdir()
    fetch_dfns(MF6_OWNER, MF6_REPO, MF6_REF, path, verbose=True)
    return path


@pytest.fixture(scope="module", params=FORMATS)
def dev0(request, dfn_dir, module_tmpdir):
    fmt = request.param
    out = module_tmpdir / f"dev0-{fmt}"
    migrate(dfn_dir, out, schema_version="2.0.0.dev0", fmt=fmt)
    return out, fmt


@pytest.fixture(scope="module", params=FORMATS)
def dev1(request, dfn_dir, module_tmpdir):
    fmt = request.param
    out = module_tmpdir / f"dev1-{fmt}"
    migrate(dfn_dir, out, schema_version="2.0.0.dev1", fmt=fmt)
    return out, fmt


@pytest.fixture(scope="module", params=FORMATS)
def dev2(request, dfn_dir, module_tmpdir):
    fmt = request.param
    out = module_tmpdir / f"dev2-{fmt}"
    migrate(dfn_dir, out, schema_version="2.0.0.dev2", fmt=fmt)
    return out, fmt


@pytest.fixture(scope="module", params=FORMATS)
def dev3(request, dfn_dir, module_tmpdir):
    fmt = request.param
    out = module_tmpdir / f"dev3-{fmt}"
    migrate(dfn_dir, out, schema_version="2.0.0.dev3", fmt=fmt)
    return out, fmt


def test_migrate_v2_0_0_dev0(dev0, snapshot):
    out, fmt = dev0
    files = sorted(out.glob(f"*.{fmt}"))
    assert files
    for p in files:
        data = _load(p, fmt)
        assert data["name"] == p.stem
        assert data["schema_version"] == "2.0.0.dev0"
        assert snapshot(name=p.stem) == p.read_text()


def test_migrate_v2_0_0_dev1(dev1, snapshot):
    out, fmt = dev1
    files = sorted(out.glob(f"*.{fmt}"))
    assert files
    for p in files:
        data = _load(p, fmt)
        assert data["name"] == p.stem
        assert data["schema_version"] == "2.0.0.dev1"
        assert snapshot(name=p.stem) == p.read_text()


def test_migrate_v2_0_0_dev2(dev2, snapshot):
    out, fmt = dev2
    files = sorted(out.glob(f"*.{fmt}"))
    assert files
    for p in files:
        data = _load(p, fmt)
        assert data["name"] == p.stem
        assert data["schema_version"] == "2.0.0.dev2"
        assert snapshot(name=p.stem) == p.read_text()


def test_migrate_v2_0_0_dev3(dev3, snapshot):
    out, fmt = dev3
    files = sorted(out.glob(f"*.{fmt}"))
    assert files
    for p in files:
        data = _load(p, fmt)
        assert data["name"] == p.stem
        assert data["schema_version"] == "2.0.0.dev3"
        assert snapshot(name=p.stem) == p.read_text()


# Minimal synthetic DFN (shaped like gwt-ssm's SOURCES block) exercising the
# write_if_empty tag. No real upstream DFN sets this tag directly yet (it
# isn't derivable from other DFN attributes -- see Block.write_if_empty in
# schema.py), so the general per-field mechanism is covered here against a
# neutral component name rather than via the real-corpus snapshot tests
# above. gwt-ssm/gwe-ssm themselves get write_if_empty from a dedicated
# migration-time fixup (_fix_ssm_sources_write_if_empty) instead, pending
# that DFN tag -- see the tests below that exercise those two names directly.
_SOURCES_DFN = """\
block sources
name sources
type recarray pname srctype auxname
reader urword
optional false
write_if_empty true
longname package list
description

block sources
name pname
in_record true
type string
tagged false
reader urword
longname package name
description pname

block sources
name srctype
in_record true
type string
tagged false
optional false
reader urword
longname source type
description srctype

block sources
name auxname
in_record true
type string
tagged false
optional false
reader urword
longname auxiliary variable name
description auxname
"""


def _load_sources_fields(dfn_text: str = _SOURCES_DFN):
    pytest.importorskip("boltons")
    return Dfn.load_dfn(io.StringIO(dfn_text))


# A neutral name (not gwt-ssm/gwe-ssm) so these general-mechanism tests
# aren't also exercising the SSM-specific fixup below.
_NEUTRAL_NAME = "gwt-tst"


def test_migrate_v2_0_0_dev2_write_if_empty():
    fields, meta = _load_sources_fields()
    component = to_v2_0_0_dev2(_NEUTRAL_NAME, fields, meta)
    assert component.blocks["sources"].write_if_empty is True


def test_migrate_v2_0_0_dev3_write_if_empty():
    fields, meta = _load_sources_fields()
    component = to_v2_0_0_dev3(_NEUTRAL_NAME, fields, meta)
    assert component.blocks["sources"].write_if_empty is True


def test_migrate_write_if_empty_absent_defaults_false():
    dfn_without_tag = _SOURCES_DFN.replace("write_if_empty true\n", "")
    fields, meta = _load_sources_fields(dfn_without_tag)
    component = to_v2_0_0_dev2(_NEUTRAL_NAME, fields, meta)
    assert component.blocks["sources"].write_if_empty is False


@pytest.mark.parametrize("name", ["gwt-ssm", "gwe-ssm"])
def test_migrate_ssm_sources_write_if_empty_without_tag(name):
    """
    gwt-ssm/gwe-ssm get write_if_empty from _fix_ssm_sources_write_if_empty
    regardless of whether the DFN sets the tag -- no real DFN does yet.
    """
    dfn_without_tag = _SOURCES_DFN.replace("write_if_empty true\n", "")
    fields, meta = _load_sources_fields(dfn_without_tag)
    component = to_v2_0_0_dev2(name, fields, meta)
    assert component.blocks["sources"].write_if_empty is True


def _migrate_dev3(dfn_dir: Path, name: str):
    from modflow_devtools.dfn import schema as v1

    with (dfn_dir / "common.dfn").open() as f:
        common, _ = v1.Dfn.load_dfn(f)
    with (dfn_dir / f"{name}.dfn").open() as f:
        fields, meta = v1.Dfn.load_dfn(f, common=common)
    return to_v2_0_0_dev3(name, fields, meta)


def _list_shape(component, block: str) -> list[str]:
    return component.blocks[block].fields[block].shape


@pytest.mark.parametrize("name", ["gwf-oc", "gwt-oc", "gwe-oc", "prt-oc"])
def test_migrate_keeps_v1_upper_bound(dfn_dir, name):
    # v1's `shape (<nstp)` means at most nstp, i.e. v2's `<=`
    component = _migrate_dev3(dfn_dir, name)
    shapes = [
        f.shape
        for f in component.get_fields(recurse=True).values(multi=True)
        if isinstance(f, v2.Array) and f.name == "steps"
    ]
    assert shapes and all(shape == ["<=nstp"] for shape in shapes)


def test_migrate_keeps_v1_upper_bound_prp(dfn_dir):
    fields = _migrate_dev3(dfn_dir, "prt-prp").get_fields(recurse=True)
    for name in ("steps", "fraction"):
        shapes = [
            f.shape for f in fields.values(multi=True) if isinstance(f, v2.Array) and f.name == name
        ]
        assert shapes and all(shape == ["<=nstp"] for shape in shapes)


@pytest.mark.parametrize("name", ["gwf-chd", "gwf-wel", "gwt-src", "olf-flw", "utl-spc"])
def test_migrate_maxbound_is_upper_bound(dfn_dir, name):
    component = _migrate_dev3(dfn_dir, name)
    lists = [
        f for b in component.blocks.values() for f in b.fields.values() if isinstance(f, v2.List)
    ]
    assert [f.shape for f in lists if f.shape] == [["<=maxbound"]]


@pytest.mark.parametrize(
    "name,block,shape",
    [
        ("gwf-hfb", "period", ["<=maxhfb"]),
        ("gwf-csub", "period", ["<=maxsig0"]),
        ("utl-ats", "perioddata", ["<=maxats"]),
        ("sim-tdis", "perioddata", ["nper"]),
        ("gwf-mvr", "packages", ["maxpackages"]),
    ],
)
def test_migrate_list_shape_bounds(dfn_dir, name, block, shape):
    component = _migrate_dev3(dfn_dir, name)
    fields = {f.name: f for f in component.blocks[block].fields.values()}
    assert next(f for f in fields.values() if isinstance(f, v2.List)).shape == shape


@pytest.mark.parametrize(
    "name,optional,required",
    [
        (
            "gwf-sfr",
            ["crosssections", "diversions", "initialstages"],
            ["packagedata", "connectiondata"],
        ),
        ("gwf-lak", ["outlets", "connectiondata"], ["packagedata"]),
        ("sln-ims", ["nonlinear", "linear"], []),
    ],
)
def test_migrate_optional_blocks(dfn_dir, name, optional, required):
    # MF6 reads these with blockRequired=.false. though v1 marks fields required
    component = _migrate_dev3(dfn_dir, name)
    assert all(component.blocks[b].optional for b in optional)
    assert not any(component.blocks[b].optional for b in required)


def test_migrate_ts_shapes(dfn_dir):
    component = _migrate_dev3(dfn_dir, "utl-ts")
    attrs = component.blocks["attributes"].fields
    assert component.dims["time_series_names"].value == "len(time_series_names)"
    assert attrs["time_series_namerecord"].fields["time_series_names"].shape == []
    method = attrs["interpolation_methodrecord"].fields["interpolation_method"]
    assert method.shape == ["time_series_names"]
    assert attrs["sfacrecord"].fields["sfacval"].shape == ["time_series_names"]
    assert isinstance(attrs["sfacrecord_single"].fields["sfacval"], v2.Double)
    ts = component.blocks["timeseries"].fields["timeseries"].item.fields["ts_array"]
    assert ts.shape == ["time_series_names"]


@pytest.mark.parametrize("v1_shape", ["(ncon(ifno))", "(:)"])
def test_migrate_sfr_ic_shape(dfn_dir, tmp_path, v1_shape):
    for name in ("common", "gwf-sfr"):
        text = (dfn_dir / f"{name}.dfn").read_text()
        text = text.replace("shape (ncon(ifno))", f"shape {v1_shape}")
        (tmp_path / f"{name}.dfn").write_text(text)
    component = _migrate_dev3(tmp_path, "gwf-sfr")
    conn = component.blocks["connectiondata"].fields["connectiondata"].item
    assert conn.fields["ic"].shape == ["packagedata.ncon(ifno)"]


@pytest.mark.parametrize("v1_shape", ["(sum(nlakeconn))", "(nlakeconn)"])
def test_migrate_lak_connectiondata_shape(dfn_dir, tmp_path, v1_shape):
    for name in ("common", "gwf-lak"):
        text = (dfn_dir / f"{name}.dfn").read_text()
        text = text.replace("shape (sum(nlakeconn))", f"shape {v1_shape}")
        (tmp_path / f"{name}.dfn").write_text(text)
    component = _migrate_dev3(tmp_path, "gwf-lak")
    assert component.blocks["connectiondata"].fields["connectiondata"].shape == ["nlakeconn"]
    assert component.dims["nlakeconn"].value == "sum(packagedata.nlakeconn)"


@pytest.mark.parametrize(
    ("name", "setting"), [("gwf-lak", "laksetting"), ("prt-prp", "releasesetting")]
)
def test_migrate_period_union_element(dfn_dir, name, setting):
    """A period list of only a union is a list of the union: PRP's, and LAK's
    once its lake or outlet number moves into the arms."""
    component = _migrate_dev3(dfn_dir, name)
    item = component.blocks["period"].fields["stress_period_data"].item
    assert isinstance(item, v2.Union) and item.name == setting
    if name == "gwf-lak":
        assert item.arms["stage"].fields["lakeno"].fk.path == "packagedata.ifno"
        assert item.arms["rate"].fields["outletno"].fk.path == "outlets.outletno"


def test_migrate_sim_nam_model_keys(dfn_dir):
    component = _migrate_dev3(dfn_dir, "sim-nam")

    def item(block):
        return component.blocks[block].fields[block].item

    assert item("models").fields["mname"].pk is not None
    exchanges = item("exchanges")
    assert exchanges.fields["exgmnamea"].fk.path == "models.mname"
    assert exchanges.fields["exgmnameb"].fk.path == "models.mname"
    assert item("solutiongroup").fields["slnmnames"].fk.path == "models.mname"
    # unchanged by a second pass
    assert _fix_model_name_relations("sim-nam", component.blocks) == component.blocks


@pytest.mark.parametrize("name", ["gwf-nam", "gwt-nam", "gwe-nam", "prt-nam", "chf-nam", "olf-nam"])
def test_migrate_model_nam_package_keys(dfn_dir, name):
    component = _migrate_dev3(dfn_dir, name)
    item = component.blocks["packages"].fields["packages"].item
    assert item.fields["pname"].pk is not None
    assert item.fields["pname"].optional
    assert [n for n, f in item.fields.items() if getattr(f, "pk", False)] == ["pname"]
    # unchanged by a second pass
    assert _fix_model_nam_package_keys(name, component.blocks) == component.blocks


@pytest.mark.parametrize("name", ["sim-nam", "gwf-mvr"])
def test_migrate_model_nam_package_keys_skips(dfn_dir, name):
    component = _migrate_dev3(dfn_dir, name)
    assert _fix_model_nam_package_keys(name, component.blocks) == component.blocks


def test_migrate_mvr_keys(dfn_dir):
    """A mover's package is unique within its model, and its period rows
    reference those (model, package) rows."""
    component = _migrate_dev3(dfn_dir, "gwf-mvr")
    blocks = component.blocks
    packages = blocks["packages"].fields["packages"].item.fields
    period = blocks["period"].fields["stress_period_data"].item.fields
    # a model, and one of the exchange's two (MF6's xmvr_check_packages)
    model = v2.ForeignKey(path="sim-nam.models.mname", rule="exchange_models")
    assert packages["mname"].fk == model
    assert packages["pname"].pk == v2.PrimaryKey(scope="mname")
    # a package of that model, with its MOVER option set (MF6's check_packages)
    assert packages["pname"].fk == v2.ForeignKey(
        path="gwf-nam.packages.pname", scope="mname", rule="mover_enabled"
    )
    for i in ("1", "2"):
        assert period[f"mname{i}"].fk == model
        assert period[f"pname{i}"].fk == v2.ForeignKey(path="packages.pname", scope=f"mname{i}")
    # a provider's / receiver's feature, as the package pname1 / pname2 names says
    assert period["id1"].fk == v2.ForeignKey(scope="pname1", key="mover_provider")
    assert period["id2"].fk == v2.ForeignKey(scope="pname2", key="mover_receiver")
    # unchanged by a second pass
    assert _fix_mvr_relations("gwf-mvr", blocks) == blocks


# a package plays the mover roles only with MOVER set
_PROVIDER = {"bound": "maxbound", "when": "mover"}
_BOUND = {"bound": "maxbound"}


@pytest.mark.parametrize(
    "name, keys",
    [
        # standard boundary packages with a MOVER option: provide by bound
        ("gwf-wel", {"mover_provider": _PROVIDER, "bound": _BOUND}),
        ("gwf-drn", {"mover_provider": _PROVIDER, "bound": _BOUND}),
        ("gwf-ghb", {"mover_provider": _PROVIDER, "bound": _BOUND}),
        ("gwf-riv", {"mover_provider": _PROVIDER, "bound": _BOUND}),
        ("gwf-welg", {"mover_provider": _PROVIDER, "bound": _BOUND}),
        ("gwf-api", {"mover_provider": _PROVIDER, "bound": _BOUND}),
        # no MOVER option
        ("gwf-chd", {"bound": _BOUND}),
        ("gwt-src", {"bound": _BOUND}),
        ("gwt-api", {"bound": _BOUND}),
        # advanced: provide and receive by feature, LAK by outlet and lake;
        # bounds are features (SFR, UZF) or connections (MAW, LAK)
        *(
            (
                name,
                {
                    "mover_provider": {"path": "packagedata.ifno", "when": "mover"},
                    "mover_receiver": {"path": "packagedata.ifno", "when": "mover"},
                    "bound": bound,
                },
            )
            for name, bound in (
                ("gwf-sfr", {"path": "packagedata.ifno"}),
                ("gwf-maw", {"bound": "ngwfnodes"}),
                ("gwf-uzf", {"path": "packagedata.ifno"}),
            )
        ),
        (
            "gwf-lak",
            {
                "mover_provider": {"path": "outlets.outletno", "when": "mover"},
                "mover_receiver": {"path": "packagedata.ifno", "when": "mover"},
                "bound": {"bound": "nlakeconn"},
            },
        ),
        # SSM names a flow package in sources or fileinput, not both
        *(
            (name, {"source": {"path": ("sources.pname", "fileinput.pname")}})
            for name in ("gwt-ssm", "gwe-ssm")
        ),
        # SPC's maxbound sizes its own list, it isn't a host
        ("utl-spc", None),
        ("gwf-rcha", None),
        ("gwf-npf", None),
    ],
)
def test_migrate_component_keys(dfn_dir, name, keys):
    component = _migrate_dev3(dfn_dir, name)
    got = {k: v.model_dump(exclude_none=True) for k, v in (component.keys or {}).items()}
    assert (got or None) == keys


_SCOPED = v2.PrimaryKey(scope="ifno")


def test_migrate_scoped_index_keys(dfn_dir):
    """A connection or diversion number is unique within its feature, and
    SFR's period diversion names one of its reach's diversions."""

    def item(component, block):
        return component.blocks[block].fields[block].item.fields

    lak = _migrate_dev3(dfn_dir, "gwf-lak")
    assert item(lak, "connectiondata")["iconn"].pk == _SCOPED
    maw = _migrate_dev3(dfn_dir, "gwf-maw")
    assert item(maw, "connectiondata")["icon"].pk == _SCOPED
    assert _list_shape(maw, "connectiondata") == ["ngwfnodes"]
    assert maw.dims["ngwfnodes"].value == "sum(packagedata.ngwfnodes)"
    sfr = _migrate_dev3(dfn_dir, "gwf-sfr")
    assert item(sfr, "diversions")["idv"].pk == _SCOPED
    period = sfr.blocks["period"].fields["stress_period_data"].item
    idv = period.fields["sfrsetting"].arms["diversionrecord"].fields["idv"]
    assert (idv.pk, idv.fk) == (None, v2.ForeignKey(path="diversions.idv", scope="ifno"))
    assert _fix_scoped_index_keys("gwf-sfr", sfr.blocks) == sfr.blocks


def test_migrate_maw_connection_status(dfn_dir, tmp_path):
    """CONNECTION_STATUS names a connection of its well. DFNs without it
    still migrate."""
    period = _migrate_dev3(dfn_dir, "gwf-maw").blocks["period"]
    icon = period.fields["stress_period_data"].item.fields["mawsetting"]
    icon = icon.arms["connection_statusrecord"].fields["icon"]
    assert (icon.pk, icon.fk) == (None, v2.ForeignKey(path="connectiondata.icon", scope="ifno"))

    (tmp_path / "common.dfn").write_text((dfn_dir / "common.dfn").read_text())
    paragraphs = (dfn_dir / "gwf-maw.dfn").read_text().split("\n\n")
    names = ("connection_status", "connection_statusrecord", "icon", "connstatus")
    kept = [
        p.replace(" connection_statusrecord", "")
        for p in paragraphs
        if not ("block period" in p and any(f"name {n}\n" in p for n in names))
    ]
    (tmp_path / "gwf-maw.dfn").write_text("\n\n".join(kept))
    period = _migrate_dev3(tmp_path, "gwf-maw").blocks["period"]
    assert "icon" not in period.get_fields(recurse=True)


def test_migrate_memory_excludes_period_keywords(dev3):
    """A period keyword only selects a setting, with no variable of its own."""
    out, _ = dev3
    for name, component in v2.Dfns.load(out).components.items():
        if (period := (component.blocks or {}).get("period")) is None:
            continue
        period_fields = period.get_fields(recurse=True)
        for var_name, var in (component.memory or {}).items():
            if var.set_in == "rp" and isinstance(var.source, str):
                assert not isinstance(period_fields.get(var.source), v2.Keyword), (name, var_name)


def test_migrate_ims_linear_memory(dfn_dir):
    """The catalog has the linear settings' variables, not their input strings."""
    memory = _migrate_dev3(dfn_dir, "sln-ims").memory
    assert memory["ilinmeth"].source == "linear_acceleration"
    assert memory["iord"].source == "reordering_method"
    assert memory["level"].set_in == "ar"
    assert not {"linear_accel", "reorder_method"} & set(memory)


def test_migrate_maw_angledata(dfn_dir):
    """ANGLEDATA is switched on by NON_VERTICAL_WELLS, which doesn't need it
    (MF6 stops on the block without the option, and runs the option without
    the block), and names a connection of its well, once."""
    maw = _migrate_dev3(dfn_dir, "gwf-maw")
    assert isinstance(maw.blocks["options"].fields["non_vertical_wells"], v2.Keyword)
    angledata = maw.blocks["angledata"].fields["angledata"]
    assert (angledata.when, angledata.optional) == ("non_vertical_wells", True)
    assert angledata.item.when is None
    assert angledata.item.fields["conn_length"].when is None
    icon = angledata.item.fields["icon"]
    assert icon.pk == _SCOPED
    assert icon.fk == v2.ForeignKey(path="connectiondata.icon", scope="ifno")


def test_migrate_maw_without_angledata(dfn_dir, tmp_path):
    """DFNs from before ANGLEDATA (6.7.0's) still migrate."""
    (tmp_path / "common.dfn").write_text((dfn_dir / "common.dfn").read_text())
    paragraphs = (dfn_dir / "gwf-maw.dfn").read_text().split("\n\n")
    kept = [p for p in paragraphs if not p.lstrip().startswith("block angledata")]
    (tmp_path / "gwf-maw.dfn").write_text("\n\n".join(kept))
    assert "angledata" not in _migrate_dev3(tmp_path, "gwf-maw").blocks


def test_migrate_spc_bndno(dfn_dir):
    """SPC's bndno is one row per bound, and names a bound of the flow
    package its SSM row names."""
    blocks = _migrate_dev3(dfn_dir, "utl-spc").blocks
    bndno = blocks["period"].fields["stress_period_data"].item.fields["bndno"]
    assert bndno.pk == v2.PrimaryKey()
    assert bndno.fk == v2.ForeignKey(key="bound", rule="ssm_package")
    assert _fix_spc_relations("utl-spc", blocks) == blocks


def test_migrate_mvr_model_names_when_option(dfn_dir):
    """MVR's model names are read iff MODELNAMES, and then required."""
    blocks = _migrate_dev3(dfn_dir, "gwf-mvr").blocks
    packages = blocks["packages"].fields["packages"].item.fields
    period = blocks["period"].fields["stress_period_data"].item.fields
    for field in (packages["mname"], period["mname1"], period["mname2"]):
        assert (field.when, field.optional) == ("modelnames", False)


def test_migrate_mvr_keys_upgrades_only_unscoped_expected(dfn_dir):
    """An earlier pass's unscoped key with the expected path is upgraded to
    its scoped form; any other key is left alone."""
    blocks = _migrate_dev3(dfn_dir, "gwf-mvr").blocks
    lst = blocks["packages"].fields["packages"]
    other = v2.ForeignKey(path="sim-nam.models.mtype")
    fields = {
        "pname": lst.item.fields["pname"].model_copy(
            update={"pk": v2.PrimaryKey(), "fk": v2.ForeignKey(path="gwf-nam.packages.pname")}
        ),
        "mname": lst.item.fields["mname"].model_copy(update={"fk": other}),
    }
    item = lst.item.model_copy(update={"fields": {**lst.item.fields, **fields}})
    packages = blocks["packages"].model_copy(
        update={"fields": {"packages": lst.model_copy(update={"item": item})}}
    )
    fixed = _fix_mvr_relations("gwf-mvr", {**blocks, "packages": packages})
    fixed_fields = fixed["packages"].fields["packages"].item.fields
    assert fixed_fields["pname"] == blocks["packages"].fields["packages"].item.fields["pname"]
    assert fixed_fields["mname"].fk == other


def test_migrate_hpc_model_names(dfn_dir):
    """HPC's leading model name is a key into sim-nam's models, but data, not
    a dynamic keyword, so its list stays untagged."""
    component = _migrate_dev3(dfn_dir, "utl-hpc")
    partitions = component.blocks["partitions"].fields["partitions"]
    mname = partitions.item.fields["mname"]
    assert mname.fk.path == "sim-nam.models.mname"
    assert mname.pk is None and not mname.dynamic
    assert not partitions.tagged
    assert _fix_model_name_relations("utl-hpc", component.blocks) == component.blocks


@pytest.mark.parametrize("pk", ["idcxs", "ifno"])
def test_migrate_cross_section_keys(dfn_dir, tmp_path, pk):
    """The cross-section fks name `chf-cxs`'s packagedata key, whatever it's
    called: `idcxs` in 6.7, `ifno` after modflow6 #2892."""
    for path in dfn_dir.glob("*.dfn"):
        text = path.read_text()
        if path.stem == "chf-cxs":
            text = re.sub(r"\bifno\b", pk, text)
        (tmp_path / path.name).write_text(text)
    components = v2.Dfns.load(tmp_path).components
    for name in ("chf-cdb", "chf-zdg", "olf-zdg"):
        item = components[name].blocks["period"].fields["stress_period_data"].item
        assert item.fields["idcxs"].fk.path == f"chf-cxs.packagedata.{pk}"
    for name in ("chf-dfw", "olf-dfw"):
        idcxs = components[name].blocks["griddata"].fields["idcxs"]
        assert idcxs.fk.path == f"chf-cxs.packagedata.{pk}"


def test_migrate_auxiliary_stays_self_sizing(dfn_dir):
    component = _migrate_dev3(dfn_dir, "gwf-chd")
    assert component.blocks["options"].fields["auxiliary"].shape == []


def test_migrate_gnc_cellids(dfn_dir):
    component = _migrate_dev3(dfn_dir, "gwf-gnc")
    item = component.blocks["gncdata"].fields["gncdata"].item
    # Under an exchange, `cellidn` and `cellidsj` are in model 1's grid and
    # `cellidm` in model 2's (MF6's GhostNode.f90).
    for name, model in [("cellidn", "1"), ("cellidm", "2")]:
        field = item.fields[name]
        assert isinstance(field, v2.CellID)
        assert (field.model, field.allow_zero) == (model, False)
    # `numalphaj` cellids, each of which may be a dummy cell of zeros.
    cellidsj = item.fields["cellidsj"]
    assert isinstance(cellidsj, v2.Array)
    assert (cellidsj.dtype, cellidsj.shape, cellidsj.model, cellidsj.allow_zero) == (
        "cellid",
        ["numalphaj"],
        "1",
        True,
    )
    assert cellidsj.render(inline=True) == "<cellidsj(ncelldim, numalphaj)>"
    alphasj = item.fields["alphasj"]
    assert isinstance(alphasj, v2.Array) and alphasj.dtype == "double"


def test_migrate_sfr_cellid_allow_zero(dfn_dir):
    # An unconnected reach gives zeros for its cellid (gwf-sfr.f90).
    component = _migrate_dev3(dfn_dir, "gwf-sfr")
    cellid = component.blocks["packagedata"].fields["packagedata"].item.fields["cellid"]
    assert isinstance(cellid, v2.CellID)
    assert (cellid.model, cellid.allow_zero, cellid.optional) == (None, True, False)
    assert cellid.render(inline=True) == "<cellid(ncelldim)>"


def test_migrate_cellid_allow_zero_fails_when_stale(dfn_dir, monkeypatch):
    from modflow_devtools.dfns import migrate_to_v2_0_0_dev2 as dev2

    monkeypatch.setitem(dev2._CELLID_ALLOW_ZERO, "gwf-sfr", ("packagedata", {"nope"}))
    with pytest.raises(ValueError, match="nope"):
        _migrate_dev3(dfn_dir, "gwf-sfr")
    monkeypatch.setitem(dev2._CELLID_ALLOW_ZERO, "gwf-sfr", ("packagedata", {"rlen"}))
    with pytest.raises(ValueError, match="'rlen' is not a cellid"):
        _migrate_dev3(dfn_dir, "gwf-sfr")


@pytest.mark.parametrize(
    "name, block, field",
    [("gwf-lak", "outlets", "lakeout"), ("gwf-uzf", "packagedata", "ivertcon")],
)
def test_migrate_fk_allow_zero(dfn_dir, name, block, field):
    # MF6 takes 0 for no lake / no cell below (gwf-lak.f90, gwf-uzf.f90).
    component = _migrate_dev3(dfn_dir, name)
    col = component.blocks[block].fields[block].item.fields[field]
    assert isinstance(col, v2.Integer)
    assert (col.fk.path, col.index, col.allow_zero) == ("packagedata.ifno", True, True)


def test_migrate_fk_allow_zero_only_where_mf6_allows(dfn_dir):
    component = _migrate_dev3(dfn_dir, "gwf-lak")
    lakein = component.blocks["outlets"].fields["outlets"].item.fields["lakein"]
    assert lakein.fk is not None and not lakein.allow_zero


def test_migrate_fk_allow_zero_fails_when_stale(dfn_dir, monkeypatch):
    from modflow_devtools.dfns import migrate_to_v2_0_0_dev2 as dev2

    monkeypatch.setitem(dev2._FK_ALLOW_ZERO, "gwf-lak", ("outlets", {"nope"}))
    with pytest.raises(ValueError, match="nope"):
        _migrate_dev3(dfn_dir, "gwf-lak")
    monkeypatch.setitem(dev2._FK_ALLOW_ZERO, "gwf-lak", ("outlets", {"couttype"}))
    with pytest.raises(ValueError, match="'couttype' is not an integer fk"):
        _migrate_dev3(dfn_dir, "gwf-lak")


@pytest.mark.parametrize(
    "name", ["exg-chfgwf", "exg-gwegwe", "exg-gwfgwf", "exg-gwtgwt", "exg-olfgwf"]
)
def test_migrate_exchange_cellids(dfn_dir, name):
    component = _migrate_dev3(dfn_dir, name)
    assert component.subtype == "exchange"
    item = component.blocks["exchangedata"].fields["exchangedata"].item
    for col, model in (("cellidm1", "1"), ("cellidm2", "2")):
        field = item.fields[col]
        assert isinstance(field, v2.CellID)
        assert (field.model, field.allow_zero) == (model, False)


def test_migrate_evt_petm0_when_option(dfn_dir):
    # Read only, and then always, with SURF_RATE_SPECIFIED.
    component = _migrate_dev3(dfn_dir, "gwf-evt")
    item = component.blocks["period"].fields["stress_period_data"].item
    petm0 = item.fields["petm0"]
    assert (petm0.when, petm0.optional) == ("surf_rate_specified", False)
    assert petm0.render(inline=True) == "[<@petm0@>]"
    boundname = item.fields["boundname"]
    assert (boundname.when, boundname.optional) == ("boundnames", True)


@pytest.mark.parametrize(
    "name,block,field",
    [
        ("gwf-chd", "period", "stress_period_data"),
        ("gwf-maw", "packagedata", "packagedata"),
        ("gwf-sfr", "packagedata", "packagedata"),
    ],
)
def test_migrate_boundname_when_boundnames(dfn_dir, name, block, field):
    component = _migrate_dev3(dfn_dir, name)
    boundname = component.blocks[block].fields[field].item.fields["boundname"]
    assert (boundname.when, boundname.optional) == ("boundnames", True)


def test_migrate_obs_id_boundname_arm_has_no_when(dfn_dir):
    # A union's arms are what a column holds, not columns an option adds.
    component = _migrate_dev3(dfn_dir, "utl-obs")
    item = component.blocks["continuous"].fields["continuous"].item
    assert item.fields["id"].arms["boundname"].when is None


@pytest.mark.parametrize(
    "name,record",
    [
        ("chf-oc", "qoutflowprintrecord"),
        ("gwe-oc", "temperatureprintrecord"),
        ("gwf-oc", "headprintrecord"),
        ("gwt-ist", "cimprintrecord"),
        ("gwt-oc", "concentrationprintrecord"),
        ("olf-oc", "qoutflowprintrecord"),
    ],
)
def test_migrate_format_record_optional(dfn_dir, name, record):
    # MF6 uses a format only with COLUMNS, WIDTH and DIGITS, and has a default
    # edit descriptor.
    options = _migrate_dev3(dfn_dir, name).blocks["options"]
    fields = options.fields[record].fields["formatrecord"].fields
    assert {n: f.optional for n, f in fields.items()} == {
        "columns": False,
        "width": False,
        "digits": False,
        "format": True,
    }


def test_migrate_option_columns_fails_when_stale(dfn_dir, monkeypatch):
    from modflow_devtools.dfns import migrate_to_v2_0_0_dev2 as dev2

    monkeypatch.setitem(
        dev2._OPTION_COLUMNS, "gwf-evt", [("period", "nope", "surf_rate_specified")]
    )
    with pytest.raises(ValueError, match="nope"):
        _migrate_dev3(dfn_dir, "gwf-evt")


def _number_or_word(field, word: str) -> None:
    assert isinstance(field, v2.Union)
    assert not field.tagged
    assert list(field.arms) == [word, "value"]  # the word is tried first
    assert isinstance(field.arms[word], v2.Keyword)
    assert isinstance(value := field.arms["value"], v2.Double)
    assert not value.tagged


def test_migrate_lak_bedleak_number_or_none(dfn_dir):
    component = _migrate_dev3(dfn_dir, "gwf-lak")
    item = component.blocks["connectiondata"].fields["connectiondata"].item
    assert list(item.fields)[4] == "bedleak"  # still mid-row
    bedleak = item.fields["bedleak"]
    _number_or_word(bedleak, "none")
    assert bedleak.longname == "bed leakance"
    assert "NONE" in bedleak.description


def test_migrate_maw_head_limit_number_or_off(dfn_dir):
    component = _migrate_dev3(dfn_dir, "gwf-maw")
    item = component.blocks["period"].fields["stress_period_data"].item
    arms = item.fields["mawsetting"].arms
    assert "head_limit" not in arms
    record = arms["head_limitrecord"]
    assert isinstance(record, v2.Record)
    assert list(record.fields) == ["head_limit", "head_limit_value"]
    assert isinstance(record.fields["head_limit"], v2.Keyword)
    value = record.fields["head_limit_value"]
    _number_or_word(value, "off")
    assert value.longname == "head limit"
    assert record.render() == "HEAD_LIMIT <head_limit_value>"


def test_migrate_uzf_time_series_are_doubles(dfn_dir):
    component = _migrate_dev3(dfn_dir, "gwf-uzf")
    item = component.blocks["period"].fields["stress_period_data"].item
    for name in ("finf", "pet", "extdp", "extwc", "ha", "hroot", "rootact"):
        field = item.fields[name]
        assert isinstance(field, v2.Double), name
        assert field.time_series, name


def test_migrate_number_or_word_fails_when_stale(dfn_dir, tmp_path, monkeypatch):
    from modflow_devtools.dfns import migrate_to_v2_0_0_dev2 as dev2

    monkeypatch.setitem(dev2._NUMBER_OR_WORD, "gwf-lak", [("connectiondata", "nope", "none")])
    with pytest.raises(ValueError, match="nope"):
        _migrate_dev3(dfn_dir, "gwf-lak")
    monkeypatch.setitem(dev2._NUMBER_OR_WORD, "gwf-lak", [("connectiondata", "belev", "none")])
    with pytest.raises(ValueError, match="expected 'string'"):
        _migrate_dev3(dfn_dir, "gwf-lak")


def test_migrate_number_or_word_round_trip(dev3):
    out, _ = dev3
    components = v2.Dfns.load(out).components
    lak = components["gwf-lak"].blocks["connectiondata"].fields["connectiondata"].item
    _number_or_word(lak.fields["bedleak"], "none")
    maw = components["gwf-maw"].blocks["period"].fields["stress_period_data"].item
    arm = maw.fields["mawsetting"].arms["head_limitrecord"]
    _number_or_word(arm.fields["head_limit_value"], "off")


def test_migrate_round_trip_lossless(dfn_dir, dev3):
    # Writing the current schema and loading it back reproduces the
    # components loaded from the legacy DFNs exactly.
    out, _ = dev3
    a = v2.Dfns.load(dfn_dir).components
    b = v2.Dfns.load(out).components
    assert a.keys() == b.keys()
    assert [k for k in a if a[k] != b[k]] == []


def test_migrate_period_header_is_index(dev3):
    # `iper` is 1-based in the file and 0-based in memory; no other header
    # (e.g. `solutiongroup`'s `group_num`, a label) is an index.
    out, _ = dev3
    components = v2.Dfns.load(out).components
    headers = {
        (c, b): block.header.field
        for c, component in components.items()
        for b, block in (component.blocks or {}).items()
        if block.header is not None
    }
    period = {k: f for k, f in headers.items() if k[1] == "period"}
    assert period
    assert all(isinstance(f, v2.Integer) and f.index is True for f in period.values())
    assert not [k for k, f in headers.items() if k[1] != "period" and getattr(f, "index", False)]


def test_migrate_cellid_models_round_trip(dev3):
    # "1"/"2" stay strings on disk in every format, and load back as such.
    out, fmt = dev3
    raw = _load(out / f"exg-gwfgwf.{fmt}", fmt)
    cols = raw["blocks"]["exchangedata"]["fields"]["exchangedata"]["item"]["fields"]
    assert (cols["cellidm1"]["model"], cols["cellidm2"]["model"]) == ("1", "2")
    dfns = v2.Dfns.load(out)
    gnc = dfns.components["gwf-gnc"].blocks["gncdata"].fields["gncdata"].item.fields
    assert [gnc[c].model for c in ("cellidn", "cellidm", "cellidsj")] == ["1", "2", "1"]
    assert [type(gnc[c]) for c in ("cellidn", "cellidsj")] == [v2.CellID, v2.Array]
    assert gnc["cellidsj"].allow_zero


@pytest.mark.parametrize("name", ["gwf-chd", "gwf-wel", "gwf-hfb", "gwt-cnc"])
def test_migrate_own_grid_cellids_name_no_model(dfn_dir, name):
    # Only the `_CELLID_FIELDS` columns name a model; every other cellid is in
    # the component's own model's grid.
    def _cellids(field):
        if isinstance(field, v2.CellID):
            yield field
        elif isinstance(field, v2.List):
            yield from _cellids(field.item)
        elif isinstance(field, v2.Record):
            for f in field.fields.values():
                yield from _cellids(f)
        elif isinstance(field, v2.Union):
            for f in field.arms.values():
                yield from _cellids(f)

    component = _migrate_dev3(dfn_dir, name)
    cellids = [c for b in component.blocks.values() for f in b.fields.values() for c in _cellids(f)]
    assert cellids
    assert all(c.model is None for c in cellids)


@pytest.mark.parametrize(
    "name, block, cols",
    [
        ("gwf-chd", "period", ["cellid"]),
        ("gwf-hfb", "period", ["cellid1", "cellid2"]),
        ("gwf-csub", "packagedata", ["cellid"]),
    ],
)
def test_migrate_marks_cellids(dfn_dir, name, block, cols):
    component = _migrate_dev3(dfn_dir, name)
    lst = next(f for f in component.blocks[block].fields.values() if isinstance(f, v2.List))
    for col in cols:
        field = lst.item.fields[col]
        assert isinstance(field, v2.CellID)
        assert (field.model, field.allow_zero) == (None, False)
        assert field.render(inline=True) == f"<{col}(ncelldim)>"


@pytest.mark.parametrize("col, optional", [("id", False), ("id2", True)])
def test_migrate_obs_id_union(dfn_dir, col, optional):
    """A v1 string with numeric_index (utl-obs's id/id2) becomes an untagged
    union of a cellid, a 1-based index, and a boundname."""
    component = _migrate_dev3(dfn_dir, "utl-obs")
    item = component.blocks["continuous"].fields["continuous"].item
    field = item.fields[col]
    assert isinstance(field, v2.Union)
    assert (field.tagged, field.optional) == (False, optional)
    cellid, index, boundname = field.arms.values()
    assert isinstance(cellid, v2.CellID)
    assert cellid.model is None
    assert isinstance(index, v2.Integer) and index.index
    assert isinstance(boundname, v2.String)
    assert not any(arm.tagged for arm in field.arms.values())


def _obs_forms(field) -> list[tuple]:
    """The token sequences an observation field reads, each a tuple of
    columns: ("cellid",), ("boundname",), ("double", name) or ("index", fk)."""
    if isinstance(field, v2.Union):
        return [f for arm in field.arms.values() for f in _obs_forms(arm)]
    if isinstance(field, v2.Record):
        forms: list[tuple] = [()]
        for col in field.fields.values():
            forms = [f + g for f in forms for g in _obs_forms(col)]
        return forms
    if isinstance(field, v2.CellID):
        return [(("cellid",),)]
    if isinstance(field, v2.String):
        return [(("boundname",),)]
    if isinstance(field, v2.Double):
        return [(("double", field.name),)]
    assert isinstance(field, v2.Integer) and field.index
    fk = field.fk
    return [(("index", None if fk is None else fk.path or f"<={fk.bound}"),)]


_CELL = ("cellid",)
_NAME = ("boundname",)


@pytest.mark.parametrize(
    "name, obstype, forms",
    [
        # CSUB mixes index- and cellid-keyed obstypes, some without boundnames
        ("gwf-csub", "csub", [(("index", "packagedata.icsubno"),), (_NAME,)]),
        ("gwf-csub", "sk", [(("index", "packagedata.icsubno"),)]),
        ("gwf-csub", "csub-cell", [(_CELL,)]),
        ("gwf-csub", "delay-head", [(("index", "packagedata.icsubno"), ("index", None))]),
        # UZF's water-content depth isn't an id, and follows a boundname too
        (
            "gwf-uzf",
            "water-content",
            [(("index", "packagedata.ifno"), ("double", "depth")), (_NAME, ("double", "depth"))],
        ),
        ("gwf-uzf", "uzet", [(("index", "packagedata.ifno"),), (_NAME,)]),
        # a connection number or a boundname follows a lake/well number,
        # but nothing follows a boundname; MF6 ignores the number before a boundname
        (
            "gwf-lak",
            "lak",
            [
                (("index", "packagedata.ifno"), ("index", "connectiondata.iconn")),
                (("index", None), _NAME),
                (_NAME,),
            ],
        ),
        (
            "gwf-maw",
            "conductance",
            [
                (("index", "packagedata.ifno"), ("index", "connectiondata.icon")),
                (("index", None), _NAME),
                (_NAME,),
            ],
        ),
        # APT packages read id2 as a number only
        ("gwt-lkt", "lkt", [(("index", "packagedata.ifno"), ("index", None)), (_NAME,)]),
        ("gwf-lak", "outlet", [(("index", "outlets.outletno"),), (_NAME,)]),
        (
            "gwt-lkt",
            "flow-ja-face",
            [(("index", "packagedata.ifno"), ("index", "packagedata.ifno")), (_NAME,)],
        ),
        # MF6 reads no id2 for lke, though its docs list one
        ("gwe-lke", "lke", [(("index", "packagedata.lakeno"),), (_NAME,)]),
        ("gwf-wel", "wel", [(_CELL,), (_NAME,)]),
        ("gwf-nam", "flow-ja-face", [(_CELL, _CELL)]),
        # an exchange id is a row number in exchangedata, which has no pk
        ("exg-gwegwe", "flow-ja-face", [(("index", "<=nexg"),), (_NAME,)]),
    ],
)
def test_migrate_observations(dfn_dir, name, obstype, forms):
    component = _migrate_dev3(dfn_dir, name)
    assert component.observations is not None
    field = component.observations[obstype]
    assert field.name == obstype
    assert _obs_forms(field) == forms


def _obs_boundnames(field) -> list:
    return [f for f in v2._iter_subfields(field) if f.name == "boundname"]


@pytest.mark.parametrize(
    "name, obstype, count",
    [
        ("gwf-wel", "wel", 1),
        ("gwf-lak", "stage", 1),
        ("gwf-lak", "outlet", 1),
        # a name in ID2 after a feature number, or in ID alone
        ("gwf-lak", "lak", 2),
        ("gwf-maw", "conductance", 2),
    ],
)
def test_migrate_obs_boundname_needs_boundnames(dfn_dir, name, obstype, count):
    component = _migrate_dev3(dfn_dir, name)
    boundnames = _obs_boundnames(component.observations[obstype])
    assert len(boundnames) == count
    assert all(f.when == "boundnames" for f in boundnames)


def test_migrate_obs_boundnames_all_need_boundnames(dev3):
    out, _ = dev3
    for name, component in v2.Dfns.load(out).components.items():
        for obstype, field in (component.observations or {}).items():
            whens = {f.when for f in _obs_boundnames(field)}
            assert whens <= {"boundnames"}, f"{name} {obstype}"


@pytest.mark.parametrize(
    "grid, listed",
    [
        ("gwf-chdg", "gwf-chd"),
        ("gwf-drng", "gwf-drn"),
        ("gwf-evta", "gwf-evt"),
        ("gwf-ghbg", "gwf-ghb"),
        ("gwf-rcha", "gwf-rch"),
        ("gwf-rivg", "gwf-riv"),
        ("gwf-welg", "gwf-wel"),
    ],
)
def test_migrate_grid_package_obs_are_cells_only(dfn_dir, grid, listed):
    # no BOUNDNAMES option to name a boundary with, unlike the list package
    observations = _migrate_dev3(dfn_dir, grid).observations
    assert observations.keys() == _migrate_dev3(dfn_dir, listed).observations.keys()
    for obstype, field in observations.items():
        assert field.name == obstype
        assert _obs_forms(field) == [(_CELL,)]


def test_dfns_validate_obs_when_names_no_keyword_option():
    boundname = v2.String(name="boundname", tagged=False, when="boundnames")
    cellid = v2.CellID(name="cellid", tagged=False)
    observation = v2.Union(name="wel", arms={"cellid": cellid, "boundname": boundname})
    package = v2.Package(name="gwf-wel", observations={"wel": observation})
    with pytest.raises(ValueError, match="when='boundnames' names no keyword option of gwf-wel"):
        v2.Dfns(components={"gwf-wel": package})


def test_migrate_observations_on_obs_parents(dev3):
    """Every component with an OBS file gets observations, except the
    SWF-GWF exchanges, which MF6 registers no observation types for."""
    out, _ = dev3
    spec = v2.Dfns.load(out)
    obs_parents = {
        name
        for name, c in spec.components.items()
        if isinstance(c, v2.Model)
        or any(
            getattr(f, "component", None) == "utl-obs"
            for f in c.get_fields(recurse=True).values(multi=True)
        )
    }
    with_obs = {name for name, c in spec.components.items() if c.observations}
    assert obs_parents - with_obs == {"exg-chfgwf", "exg-olfgwf", "prt-nam"}
    assert with_obs <= obs_parents


def test_migrate_sfr_ic_is_signed_index(dfn_dir):
    component = _migrate_dev3(dfn_dir, "gwf-sfr")
    item = component.blocks["connectiondata"].fields["connectiondata"].item
    ic = item.fields["ic"]
    assert ic.index == "signed"
    assert ic.fk.path == "packagedata.ifno"
    # nothing else in the corpus supports negative indices
    signed = [
        f.name
        for f in component.get_fields(recurse=True).values(multi=True)
        if getattr(f, "index", False) == "signed"
    ]
    assert signed == ["ic"]


def test_migrate_package_dims_are_component_scoped(dev3):
    out, _ = dev3
    spec = v2.Dfns.load(out)
    inherited = spec.inherited_dims("gwf-wel")
    assert {"nlay", "nrow", "ncol", "ncpl", "nodes", "ncelldim", "nper"} <= inherited
    assert not inherited & {"nseg", "numgnc", "numalphaj", "maxbound", "nexg", "maxats"}
    shared = {
        (name, dim)
        for name, c in spec.components.items()
        for dim, d in (c.dims or {}).items()
        if d.scope != "component"
    }
    assert {name for name, _ in shared} - {"sim-tdis"} == {
        name for name in spec.components if name.split("-")[1].startswith("dis")
    }
    assert ("sim-tdis", "nper") in shared


def test_migrate_keyword_aliases(dfn_dir):
    component = _migrate_dev3(dfn_dir, "utl-ts")
    record = component.blocks["attributes"].fields["time_series_namerecord"]
    assert record.fields["names"].aliases == ["name"]


# --- component links (File.component) and the parents derived from them ---


@pytest.fixture(scope="module")
def linked_spec(dfn_dir):
    return v2.Dfns.load(dfn_dir)


def _linked_files(component, record: str) -> list:
    """The input Files under the field named ``record``, anywhere."""
    found = [
        f
        for f in component.get_fields(recurse=True).values(multi=True)
        if f.name == record or getattr(getattr(f, "item", None), "name", None) == record
    ]
    assert found, f"{component.name} has no {record!r}"
    return [
        file for f in found for file, _ in v2._iter_files({f.name: f}) if file.direction == "in"
    ]


def _components(component, record: str) -> list:
    return [f.component for f in _linked_files(component, record)]


@pytest.mark.parametrize(
    "name", [f"{m}-{d}" for m in ("gwf", "gwt", "gwe", "prt") for d in ("dis", "disv")]
)
def test_migrate_links_ncf(linked_spec, name):
    assert _components(linked_spec.components[name], "ncf_filerecord") == ["utl-ncf"]


def test_migrate_links_ts_and_obs_everywhere(linked_spec):
    for name, c in linked_spec.components.items():
        fields = c.get_fields(recurse=True)
        for record, target in (("ts_filerecord", "utl-ts"), ("obs_filerecord", "utl-obs")):
            if record in fields:
                assert set(_components(c, record)) == {target}, name


@pytest.mark.parametrize(
    "name, record, target",
    [
        ("gwf-npf", "tvk_filerecord", "utl-tvk"),
        ("gwf-sto", "tvs_filerecord", "utl-tvs"),
        ("sim-tdis", "ats_filerecord", "utl-ats"),
        ("sim-nam", "hpc_filerecord", "utl-hpc"),
        ("gwt-ssm", "fileinput", ["utl-spc", "utl-spca"]),
        ("gwe-ssm", "fileinput", ["utl-spc", "utl-spca"]),
        ("gwf-lak", "tables", "utl-laktab"),
    ],
)
def test_migrate_links_subpackage(linked_spec, name, record, target):
    assert _components(linked_spec.components[name], record) == [target]


def test_migrate_links_sfr_tables(linked_spec):
    files = [
        f
        for f in linked_spec.components["gwf-sfr"].get_fields(recurse=True).values(multi=True)
        if isinstance(f, v2.File) and f.name == "tab6_filename"
    ]
    assert len(files) == 2
    assert {f.component for f in files} == {"utl-sfrtab"}


@pytest.mark.parametrize(
    "field, selector, component_ftype",
    [
        ("tdis6", "sim-tdis", None),
        ("mfname", "model", "mtype"),
        ("exgfile", "exchange", "exgtype"),
        ("slnfname", "solution", "slntype"),
    ],
)
def test_migrate_links_sim_nam(linked_spec, field, selector, component_ftype):
    file = linked_spec.components["sim-nam"].get_fields(recurse=True)[field]
    assert isinstance(file, v2.File)
    assert (file.component, file.component_ftype) == (selector, component_ftype)
    assert file.direction == "in" and not file.mode_keyword
    assert not file.optional


def test_migrate_tdis6_renders_without_filein(linked_spec):
    timing = linked_spec.components["sim-nam"].blocks["timing"]
    assert "TDIS6 <tdis6>" in timing.fields["tdis6"].render()


def test_migrate_links_model_packages(linked_spec):
    models = [c for c in linked_spec.components.values() if isinstance(c, v2.Model)]
    assert models
    for model in models:
        file = model.get_fields(recurse=True)["fname"]
        assert (file.component, file.component_ftype) == ("package", "ftype"), model.name


def test_migrate_link_selectors_resolve(linked_spec):
    for name, c in linked_spec.components.items():
        children = linked_spec.children(name)
        for block in (c.blocks or {}).values():
            for file, _ in v2._iter_files(block.fields):
                if file.component is None:
                    continue
                targets = [n for n, t in children.items() if v2.admits(file.component, t)]
                assert targets, (name, file.name)
                if file.component_ftype is None:
                    ftypes = {linked_spec.components[t].ftype for t in targets}
                    assert len(ftypes) == 1, (name, file.name)


def test_migrate_model_packages_exclude_utilities(linked_spec):
    children = linked_spec.children("gwf-nam")
    assert {"gwf-dis", "gwf-gnc", "gwf-mvr"} <= set(children)
    # but a model with observations reads an OBS6 file
    assert [n for n in children if n.startswith("utl-")] == ["utl-obs"]
    assert linked_spec.ftype_family("OBS6", "gwf-nam") == ["utl-obs"]


def test_migrate_unlinked_files(linked_spec):
    """Output files (grb_filerecord, ...) and NetCDF input aren't links."""
    netcdf = {"nc_filerecord", "nc_mesh2d_filerecord", "nc_structured_filerecord"}
    for name, c in linked_spec.components.items():
        for field in c.get_fields(recurse=True).values(multi=True):
            for file, _ in v2._iter_files({field.name: field}):
                if file.direction == "out" or field.name in netcdf:
                    assert file.component is None, (name, file.name)


@pytest.mark.parametrize(
    "name, parent",
    [
        ("utl-ts", "package"),
        ("utl-obs", ["model", "package"]),
        (
            "utl-ncf",
            [f"{m}-{d}" for m in ("gwe", "gwf", "gwt", "prt") for d in ("dis", "disv")],
        ),
        ("utl-spc", ["gwe-ssm", "gwt-ssm"]),
        ("utl-spca", ["gwe-ssm", "gwt-ssm"]),
        ("utl-tas", ["gwf-evta", "gwf-rcha", "utl-spca"]),
        ("utl-tvk", "gwf-npf"),
        ("utl-tvs", "gwf-sto"),
        ("utl-sfrtab", "gwf-sfr"),
        ("utl-laktab", "gwf-lak"),
        ("utl-ats", "sim-tdis"),
        ("utl-hpc", "sim-nam"),
        ("gwf-gnc", ["exg-gwfgwf", "gwf-nam"]),
        ("gwf-mvr", ["exg-gwfgwf", "gwf-nam"]),
        ("gwt-mvt", ["exg-gwtgwt", "gwt-nam"]),
        ("gwe-mve", ["exg-gwegwe", "gwe-nam"]),
        ("sim-tdis", "sim-nam"),
    ],
)
def test_migrate_derives_parents_from_links(linked_spec, name, parent):
    assert linked_spec.components[name].parent == parent


@pytest.mark.parametrize("name, multi", [("utl-obs", False), ("utl-ts", True)])
def test_migrate_multi_overrides(linked_spec, name, multi):
    # flopy3 marks both multi-package, but MF6 reads one OBS6 per parent
    assert linked_spec.components[name].multi is multi


def test_migrate_obs_keeps_any_model_dims(linked_spec):
    # utl-obs's parent gains `model`; it still sees any model's dims
    assert {"nodes", "nlay"} <= linked_spec.inherited_dims("utl-obs")


def test_migrate_subpackage_keeps_model_dims(linked_spec):
    # tvk's parent is now gwf-npf, not `package`; it must still see grid dims
    assert {"nodes", "nlay"} <= linked_spec.inherited_dims("utl-tvk")


@pytest.mark.parametrize(
    "name, ftype",
    [
        ("sim-nam", None),
        ("gwf-nam", "GWF6"),
        ("gwf-dis", "DIS6"),
        ("gwf-rch", "RCH6"),
        ("gwf-rcha", "RCH6"),
        ("gwf-chdg", "CHD6"),
        ("utl-spca", "SPC6"),
        ("exg-gwfgwf", "GWF6-GWF6"),
        ("exg-gwfprt", "GWF6-PRT6"),
        ("sln-ims", "IMS6"),
        ("sim-tdis", "TDIS6"),
        ("utl-ncf", "NCF6"),
    ],
)
def test_migrate_ftype(linked_spec, name, ftype):
    assert linked_spec.components[name].ftype == ftype


def test_migrate_ftypes_unique_among_name_file_children(linked_spec):
    """Within a name file, one ftype names one component, or a base and its
    array-based variants."""
    for name, c in linked_spec.components.items():
        if not name.endswith("-nam"):
            continue
        by_ftype: dict = {}
        for child, cc in linked_spec.children(name).items():
            by_ftype.setdefault(cc.ftype, []).append(child)
        for ftype, children in by_ftype.items():
            base = min(children, key=len)
            assert all(n in (base, f"{base}a", f"{base}g") for n in children), (name, children)


def test_migrate_period_lists_named_stress_period_data(dev3):
    """A fill-forward block's single list is named `stress_period_data`,
    whatever v1 called it (`perioddata`, `lakeperioddata`, OC's synthesized
    `output`, ...). Named arrays in the grid packages' period blocks, and
    lists in blocks that don't fill forward, keep their names."""
    out, _ = dev3
    components = v2.Dfns.load(out).components
    renamed = set()
    for name, component in components.items():
        for bname, block in (component.blocks or {}).items():
            if block.header is None or not block.header.fill_forward:
                continue
            fields = block.fields
            if len(fields) == 1 and isinstance(next(iter(fields.values())), v2.List):
                assert list(fields) == ["stress_period_data"], (name, bname)
                assert fields["stress_period_data"].name == "stress_period_data"
                renamed.add(name)
            for fname in fields:
                assert not fname.endswith("perioddata"), (name, bname, fname)
                assert fname != "output", (name, bname)
    assert {"gwf-chd", "gwf-lak", "gwt-lkt", "gwe-sfe", "gwf-oc", "prt-oc"} <= renamed
    assert "perioddata" in components["sim-tdis"].blocks["perioddata"].fields
    assert "perioddata" in components["utl-ats"].blocks["perioddata"].fields
    assert {"recharge", "irch"} <= set(components["gwf-rcha"].blocks["period"].fields)


# Checked against MF6 source and, for the array packages, by running them.
_PERIOD_MERGE = {
    # keystring lists, addressed by feature
    "gwf-sfr",
    "gwf-lak",
    "gwf-maw",
    "gwt-sft",
    "gwt-lkt",
    "gwt-mwt",
    "gwt-uzt",
    "gwe-sfe",
    "gwe-lke",
    "gwe-mwe",
    "gwe-uze",
    "utl-spc",
    # keystring lists, addressed by node
    "utl-tvk",
    "utl-tvs",
    # a plain list, addressed by feature
    "gwf-uzf",
    # layer arrays
    "gwf-rcha",
    "gwf-evta",
    "utl-spca",
    # grid arrays
    "gwf-chdg",
    "gwf-drng",
    "gwf-ghbg",
    "gwf-rivg",
    "gwf-welg",
    # a scalar
    "chf-sto",
    "gwf-sto",
    "olf-sto",
}


def test_header_update(dev3):
    """Every fill-forward block says what a present block means, and the
    structural rule gives the values MF6 has."""
    out, _ = dev3
    components = v2.Dfns.load(out).components
    merge = set()
    replace = set()
    for name, component in components.items():
        for block in (component.blocks or {}).values():
            header = block.header
            if header is None:
                continue
            if not header.fill_forward:
                assert header.update is None, name
            elif header.update == "merge":
                merge.add(name)
            else:
                assert header.update == "replace", name
                replace.add(name)
    assert merge == _PERIOD_MERGE
    assert {
        "gwf-wel",
        "gwf-chd",
        "gwf-evt",
        "gwt-cnc",
        "gwe-ctp",
        "chf-cdb",
        "olf-zdg",
        "olf-flw",
        "gwf-hfb",
        "gwf-csub",
        "gwf-mvr",
        "gwf-oc",
        "prt-oc",
        "prt-prp",
    } <= replace


@pytest.mark.parametrize("name", ["gwt-ssm", "gwe-ssm"])
def test_migrate_ssm_pname(dfn_dir, name):
    """SSM names each flow package once per list, in the flow model a
    GWF-GWT/GWF-GWE exchange pairs with it."""
    blocks = _migrate_dev3(dfn_dir, name).blocks
    for block in ("sources", "fileinput"):
        pname = blocks[block].fields[block].item.fields["pname"]
        assert pname.pk == v2.PrimaryKey()
        assert pname.fk == v2.ForeignKey(path="gwf-nam.packages.pname", rule="flow_model")
    assert _fix_ssm_relations(name, blocks) == blocks


@pytest.mark.parametrize("convert", [to_v2_0_0_dev2, to_v2_0_0_dev3])
@pytest.mark.parametrize("header, developmode", [("# mf6 developmode\n", True), ("", False)])
def test_migrate_component_developmode(convert, header, developmode):
    dfn = f"# --- chf ic options ---\n{header}\nblock options\nname print_input\ntype keyword\n"
    fields, meta = Dfn.load_dfn(io.StringIO(dfn))
    assert convert("chf-ic", fields, meta).developmode is developmode
