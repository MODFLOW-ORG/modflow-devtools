# DFN specification

This document describes the MODFLOW 6 component definition (DFN) system. This system is used to specify MODFLOW 6 components, including input fields and (optionally) API-accessible runtime memory variables.

- [Overview](#overview)
- [Components](#components)
  - [Shared attributes](#shared-attributes)
    - [`type`](#type)
    - [`name`](#name)
    - [`blocks`](#blocks)
    - [`parent`](#parent)
    - [`ftype`](#ftype)
    - [`schema_version`](#schema_version)
    - [`dims`](#dims)
    - [`memory`](#memory)
    - [`observations`](#observations)
    - [`keys`](#keys)
    - [`params`](#params)
  - [Component types](#component-types)
    - [Simulation](#simulation)
    - [Model](#model)
      - [Type-specific attributes](#type-specific-attributes)
        - [`solution`](#solution)
        - [`dependent_variable`](#dependent_variable)
    - [Package](#package)
      - [Type-specific attributes](#type-specific-attributes-1)
        - [`multi`](#multi)
        - [`subtype`](#subtype)
- [Blocks](#blocks-1)
  - [Attributes](#attributes)
    - [`name`](#name-1)
    - [`fields`](#fields)
    - [`header`](#header)
  - [Field ordering](#field-ordering)
- [Fields](#fields-1)
  - [Shared attributes](#shared-attributes-1)
    - [`name`](#name-2)
    - [`type`](#type-1)
    - [`longname`](#longname)
    - [`description`](#description)
    - [`optional`](#optional)
    - [`default`](#default)
    - [`developmode`](#developmode)
    - [`netcdf`](#netcdf)
    - [`tagged`](#tagged)
  - [Scalars](#scalars)
    - [Keyword](#keyword)
    - [String](#string)
      - [Type-specific attributes](#type-specific-attributes-2)
        - [`valid`](#valid)
        - [`case_sensitive`](#case_sensitive)
        - [`time_series`](#time_series)
        - [`pk`](#pk)
        - [`fk`](#fk)
        - [`dynamic`](#dynamic)
    - [Integer](#integer)
      - [Type-specific attributes](#type-specific-attributes-3)
        - [`valid`](#valid-1)
        - [`time_series`](#time_series-1)
        - [`index`](#index)
        - [`pk`](#pk-1)
        - [`fk`](#fk-1)
        - [`allow_zero`](#allow_zero-integer)
    - [Double](#double)
      - [Type-specific attributes](#type-specific-attributes-4)
        - [`time_series`](#time_series-2)
    - [CellID](#cellid)
      - [Type-specific attributes](#type-specific-attributes-5)
        - [`model`](#model)
        - [`allow_zero`](#allow_zero)
    - [File](#file)
      - [Type-specific attributes](#type-specific-attributes-6)
        - [`direction`](#direction)
  - [Composites](#composites)
    - [Array](#array)
      - [Type-specific attributes](#type-specific-attributes-7)
        - [`dtype`](#dtype)
        - [`shape`](#shape)
        - [`time_series`](#time_series-3)
        - [`index`](#index-1)
        - [`fk`](#fk-2)
        - [`model`, `allow_zero`](#model-allow_zero)
    - [Record](#record)
      - [Type-specific attributes](#type-specific-attributes-8)
        - [`fields`](#fields-2)
    - [Union](#union)
      - [Type-specific attributes](#type-specific-attributes-9)
        - [`arms`](#arms)
    - [List](#list)
      - [Type-specific attributes](#type-specific-attributes-10)
        - [`item`](#item)
        - [`shape`](#shape-1)
  - [Dimensions](#dimensions)
    - [Dimension sources](#dimension-sources)
    - [Bounds](#bounds)
    - [Dimension scope](#dimension-scope)
  - [Bindings](#bindings)
    - [Terms](#terms)
    - [What a binding carries](#what-a-binding-carries)
  - [Primary/foreign keys](#primary-and-foreign-keys)
    - [Scoped keys](#scoped-keys)
    - [Key sets](#key-sets)
    - [Rules](#rules)
  - [Parameters](#parameters)
- [Memory catalog](#memory-catalog)
  - [Attributes](#attributes-1)
    - [`type`](#type-2)
    - [`dtype`](#dtype-1)
    - [`shape`](#shape-2)
    - [`readonly`](#readonly)
    - [`set_in`](#set_in)
    - [`source`](#source)
    - [`description`](#description-1)
    - [`output`](#output)
    - [`budget`](#budget)
    - [`obs_type`](#obs_type)

## Overview

A MODFLOW 6 simulation consists of a hierarchy of modules, each one representing some functional element, such as a grid discretization, a hydrologic process (i.e. model), or a boundary condition.

Modules are specified by **component definitions** (DFNs), each of which describes the module's general properties, its input fields, its relationships to other modules, and (optionally) its internal memory variables. A module be represented by more than one component definition. A definition describes one way of representing a module; it may not be the only way. Any number of representational variants may exist, each of which reflects a certain tradeoff between properties like program runtime, memory or disk usage, and convenience.

This document refers to **components** instead of modules to emphasize this distinction.

## Components

Component definitions consist of a number of attributes:

- `type`: the component type (`"simulation"`, `"model"`, or `"package"`)
- `name`: the component's name
- `blocks`: block definitions
- `parent`: parent component(s)
- `ftype`: the token naming the component's file type in name files
- `schema_version`: DFN schema version
- `dims`: named dimensions resolvable from input fields, available for use in array shapes
- `runtime_dims`: named dimensions whose value is only known once MODFLOW runs, available for use in memory variable shapes
- `memory`: API-accessible runtime variable definitions
- `observations`: the observation types the component accepts in its OBS file
- `keys`: named key sets other components' foreign keys can name without knowing this component's type

Components may refer to, i.e. be constrained by, other components. Cross-component constraints include parent-child relations, model-solution compatibility restrictions, and primary/foreign keys.

### Shared attributes

#### `type`

The component's type. Required. One of:

- `"simulation"`: the root of the runtime hierarchy.
- `"model"`: a hydrologic process model.
- `"package"`: a model input package.

#### `name`

`string`. Required. The component's name. By convention the hyphenated `abc-xyz` stem of the DFN file name.

#### `blocks`

`{string: Block} (default: {})`. The component's input blocks. A component may be empty, i.e. have no blocks. See section below.

#### `parent`

Except for the simulation, which is the root of the hierarchy, all MF6 components have a parent. The hierarchy is built by [bindings](#bindings): a `file` field with a [`component`](#component) makes the file it names a child of the file it's in. Parent-child relations may range from fully constrained (e.g., a `gwf-chd` package must be a child of a `gwf-nam` model) to completely unconstrained. Components which may be attached to multiple possible parents are historically called **subpackages**.

Parent relationships are defined bottom-up with attribute `parent`:

- `null` — no parent; only valid for the root, i.e. simulation.
- `"*"` — unconstrained; any parent component type is allowed.
- A string or list of strings (a **selector**) — declares the set of valid parents. Each entry (a **term**) is one of:
  - **Component type names:** `"simulation"`, `"model"`, or `"package"`.
  - **Subtypes:** `"solution"`, `"exchange"`, `"stress"`, `"advanced"`, or `"utility"` (see [`subtype`](#subtype)).
  - **Concrete component names:** e.g. `"gwf-nam"`, `"gwf-npf"`.

A term **admits** a component if it equals the component's name, type, or subtype, and a selector admits a component if any of its terms does. The same selectors appear in a `file` field's [`component`](#component).

**Note:** Terms may be mixed. A type or subtype subsumes any named component of the same type or subtype: e.g., `["gwf-sfr", "package"]` reduces to `["package"]` since `gwf-sfr` is a package.

A component that other components' input files bind (see [Bindings](#bindings)), such as a utility, has its `parent` derived from the components that bind it: the simplest selector that admits all of them. The bindings are the exact relation; such a `parent` covers them but may admit more (e.g. `utl-ts`'s `package` admits `gwf-npf`, which never binds a time series file).

#### `ftype`

`string | null (default: null)`. The token naming the component's file type in name files and file records, e.g. `GWF6` for `gwf-nam`, `DIS6` for `gwf-dis`, `IMS6` for `sln-ims`, `GWF6-GWF6` for `exg-gwfgwf`. Array-based variants share their base's token: `gwf-rcha` is `RCH6`, `gwf-chdg` is `CHD6`, and MODFLOW 6 picks the variant from the file's own `READASARRAYS`/`READARRAYGRID` option. Within a component's children, one token names one component, or a base and its variants (an **ftype family**). `null` only for the simulation name file. See [`component_ftype`](#component_ftype).

#### `schema_version`

`string | null (default: null)`. The version of the DFN schema. When multiple component definitions are loaded together, all non-null `schema_version` values must agree; mixed versions are a validation error.

#### `dims`

`{string: InputDim} (default: {})`. Named dimensions resolvable from input fields at DFN-parse time, available for use in input field and memory variable shape expressions. Each entry has a `value` expression and a `scope` that controls visibility to other components. See [Dimensions](#dimensions).

#### `runtime_dims`

`{string: RuntimeDim} (default: {})`. Named dimensions whose value is only established once MODFLOW runs, never derivable from input fields. Available only in memory variable shape expressions — a sequential parser must know an array's size before reading it, so these can never size an input field. See [Dimensions](#dimensions).

#### `memory`

`{string: MemoryVariable} (default: {})`. The component's memory catalog. See section below.

If a component does not provide a `memory` catalog, all memory-managed variables in the component's runtime context will be readonly by default. To allow MODFLOW API access to runtime variables, they must be defined in the `memory` catalog.

#### `observations`

`{string: Integer | Double | String | Array | Record | Union} (default: {})`. The observation types the component accepts in its OBS file, keyed by lower-case name. Each is an untagged field for the values that follow the observation type: its ID and ID2.

#### `keys`

`{string: string | [string] | {path, when}} (default: {})`. Named key sets: what a foreign key elsewhere can name with `key`, when the instance it references can be one of several component types, or a key spanning several lists. See [Key sets](#key-sets).

#### `params`

`{string: {type, rule}} (default: {})`. What the component's references need from its binding, beyond its parent, such as an exchange's two models. The binding passes them in [`args`](#args). See [Parameters](#parameters).

### Component types

Three component types can be distinguished: simulation, model, and package.

#### Simulation

The simulation is the root of the MODFLOW 6 runtime module hierarchy. A simulation may contain one or more models, organized into one or more solutions. It has no parent (`parent: null`) and no type-specific attributes beyond those shared by all components.

#### Model

A model represents a hydrologic process. Models are managed and solved by the simulation.

##### Type-specific attributes

###### `solution`

`"ims" | "ems" | "sln-ims" | "sln-ems" | null (default: null)`. MF6 supports different solution schemes: implicit solutions (solve systems of coupled equations iteratively) and explicit solutions (used when closed-form solutions are available). A model declares which solution type it requires with the optional `solution` attribute. Solution packages do not redundantly declare which model types they support; compatibility is determined entirely from the model side.

###### `dependent_variable`

`string | null (default: null)`. The dependent variable this model type computes, e.g. `"head"` for GWF. The model's OC package `rtype` string field should also specify this variable's name as a `valid` value.

#### Package

A package is any component that is not a simulation or a model.

##### Type-specific attributes

###### `multi`

`boolean (default: false)`. Indicates that multiple instances of this component may be attached to the same parent component. Components of which multiple instances are allowed are called "multi-packages".

###### `subtype`

Optional discriminator indicating the package's functional role. Several package subtypes may be distinguished: solutions, exchanges, stress packages, advanced packages, and utility packages.

- `"solution"`: provides solving capability for models. Compatibility with a model is determined by the model's `solution` attribute.
- `"exchange"`: connects two models, enabling them to share boundary conditions or state at their interface. Parent is the simulation.
- `"stress"`: imposes boundary conditions on a model. Period data is provided per stress period (see [`header.update`](#header) for what a new period block does). Stress packages always declare a `maxbound` integer dimension (the maximum number of boundary entries per stress period) and their period block list carries `shape: ["<=maxbound"]`, an upper bound (see [Bounds](#bounds)).
- `"advanced"`: an advanced stress package. Differs from `"stress"` in two key ways:
  1. Solves a continuity equation. Each feature (well, reach, lake cell, UZF cell) internally balances inflows, outflows, and change in storage. Traditional stress packages impose static conditions and do not have an internal water budget. **Note:** advanced packages can act as receivers in the Water Mover (MVR/MVE) package because they have an internal continuity equation to receive diverted water into. Traditional stress packages cannot.
  2. Has dynamic state variables. Advanced packages compute a dependent variable (e.g., lake stage, well head, reach stage) that is part of the solution. Traditional stress packages use fixed/user-specified values.

  Advanced packages do **not** declare a `maxbound` dimension. Like any other list, a list whose row count is given by a declared or derived dimension carries it as its shape, and one whose length isn't declared in the DFN carries `shape: []`.
- `"utility"`: an auxiliary package that may be attached to models or packages, such as time series, time-array series, or observations. Utility packages (`utl-*`) are distinguished from primary model input packages by providing configurational or cross-cutting concerns rather than representing a first-class hydrologic process. They may support `multi`.

`subtype: null` (the default) covers packages that don't fall into any named category, such as output control packages.

## Blocks

A block is group of related fields, essentially a product type. Record fields are also product types; the distinction is that a record is a single line in MF6 input files (with one exception; see [Record](#record)), while blocks are multiline constructs delimited by headers, e.g.

```
begin <block name>
   field1 value
   field2 value
end <block name>
```

Blocks are treated differently depending on the structural composition of their top-level fields. The sample above is typical of a block containing configuration options, which is essentially a dictionary mapping field names to values.

### Attributes

#### `name`

`string`. Required. The identifier used in `begin <name>` / `end <name>` delimiters in MF6 input files.

#### `fields`

`{string: InputField} (default: {})`. The block's fields, in definition order.

#### `header`

`BlockHeader | null (default: null)`. Wraps a field (`header.field`) whose token attaches directly to the block's `begin <name>` line instead of appearing as a body row, e.g. `BEGIN PERIOD <iper>`. Its presence means the block may appear multiple times, each occurrence labeled by the header field's value (`Block.repeats` is `True` iff `header is not None`). The canonical repeating block is the period block, whose header field is the stress period number `iper`.

Unlike `fields`, which is a `{string: InputField}` mapping keyed by field name, `header.field` holds a single `InputField` directly since there is at most one per block.

`header.fill_forward` (`bool`, default `False`) says whether a *missing* occurrence means "reuse the prior occurrence's values" — `True` only for the period block. It's a Fortran-level fact verified per block against MF6 source, not inferred from the header field's type — `solutiongroup`'s `group_num` and `period`'s `iper` are both `Integer`, but only the latter fill-forwards.

`header.update` (`"replace" | "merge" | null`, default `null`) says what a *present* occurrence means. It requires `fill_forward`, and `null` means not stated. It doesn't follow from a package's `subtype`: `utl-spc` is a utility package that merges, and `gwf-rcha` is a stress package that merges.

- `"replace"`: the block is the complete new state. Anything it doesn't list is gone, and an empty block clears everything. Stress packages' lists do this, as do `gwf-hfb`, `gwf-csub`, `gwf-mvr`, `prt-prp` and output control.
- `"merge"`: the block updates only what it names, and everything else keeps its last value. What it names depends on the block's form, so a merge block must have a non-list field, or a list whose rows lead with an address: an [`index`](#index) integer or a `cellid`. A union item has an address if every arm does.

| Merge block | Named by | Components |
|---|---|---|
| keystring list | (address, setting): `STATUS` for an SFR reach doesn't reset its `INFLOW` | every advanced package except `gwf-uzf`; `utl-spc`, `utl-tvk`, `utl-tvs` |
| plain list | the row, by address | `gwf-uzf` |
| arrays | the field | `readasarrays` and `readarraygrid` packages |
| scalar | the field; an empty block leaves it as it was | `gwf-sto`, `chf-sto`, `olf-sto`, `swf-sto` |

**Grid arrays are an exception.** In a `readarraygrid` package (`gwf-welg`, e.g.), the first array in a block sets the active cells, by its non-`DNODATA` values. A field the block omits keeps its values *by position* among the active cells, not by cell, so omitting one is only meaningful if the active cells don't change: an AUX-only block that moves a well's cell moves its `q` too. An empty block clears everything (`Mf6FileGridArray.f90:168-178`, `252-268`). In a `readasarrays` package, an omitted field simply keeps its values, and an empty block changes nothing.

A header field may set [`index`](#index) like any integer field. The period block's `iper` does, so a consumer reads `BEGIN PERIOD 1` as period 0. `solutiongroup`'s `group_num` doesn't: it's a label, not a position.

An `Integer` header is inherently a sequential key: `group_num` and `iper` are both documented as monotonically increasing across occurrences, whether or not they fill forward. Only the meaning of a *gap* in that sequence varies — which is what `fill_forward` distinguishes.

When a fill-forward block holds a single field and that field is a list, the list is named `stress_period_data`, in every component. v1 names it per package (`perioddata`, `lakeperioddata`, `reachperioddata`, ...); OC's is synthesized from sibling records. The name never appears in an input file. A fill-forward block with several fields, such as the grid-based packages' named arrays (`recharge`, `irch`, ...), keeps its field names, and so do blocks that don't fill forward (e.g. TDIS's and ATS's `perioddata`).

A block has no explicit `optional` attribute. Its optionality is derived from its fields: a block is optional if and only if all of its fields are optional (vacuously true for an empty block).

### Field ordering

Field order within a block can be significant.

Tagged fields must precede untagged fields. Fields that don't begin with a keyword (i.e., `tagged: false`) must come after all tagged fields. Among tagged fields, relative order is unconstrained. Untagged fields must appear in the same order of appearance as in the definition.

**Note:** a list's `tagged` is derived from its `item`, never declared (see [`tagged`](#tagged) and [List](#list)). An **untagged** list's item type begins with a value, so its items have no keyword delimiter; once a parser reaches an untagged list, it must continue to read lines as list items until the block's end tag. Therefore an untagged list must be the last field in its block and a block may have at most one untagged list. A **tagged** list's item type begins with a keyword, so a parser can recognize its items anywhere in the block, like any other tagged field: it may appear anywhere among the block's tagged fields, and a block may have any number of them. No other field in the block may begin with one of a tagged list's item keywords. For a list whose item begins with a dynamic keyword (see [List](#list)), this can only be checked at runtime: no value of the key's `fk` target may be the keyword of another field in the block.

## Fields

A field is conceptually a [union](https://en.wikipedia.org/wiki/Tagged_union) of concrete data types, discriminated by a `type` attribute. A field consists of a set of attributes, some shared, some type-specific.

Field definitions are not entirely self-contained. Some fields may refer to other fields, in the same component or in another. There are two cases of this:

- array dimensions
- primary/foreign keys

These cases are associated with type-specific attributes described below.

### Shared attributes

There is a core set of attributes shared by all field types:

- `name`
- `type`
- `longname`
- `description`
- `optional`
- `when`
- `default`
- `developmode`
- `netcdf`
- `tagged`

#### `name`

`string`. Required.

#### `type`

Required. One of:

- `keyword`
- `integer`
- `double`
- `cellid`
- `array`
- `string`
- `file`
- `record`
- `union`
- `list`

#### `longname`

`string | null (default: null)`. A longer, more descriptive name. From the [NetCDF conventions](https://docs.unidata.ucar.edu/nug/current/attribute_conventions.html#long_name). May contain spaces.

#### `description`

`string | null (default: null)`. A detailed description of the field.

#### `optional`

`boolean (default: false)`. Indicates that the field is not mandatory and may be omitted. May be applied to both composite and scalar fields. On a field with a `when`, it says whether the field may be omitted when its option is set.

#### `when`

`string | null (default: null)`. The name of a keyword in the component's `options` block that switches the field on. The field is absent from the input unless that keyword is set. With `optional`:

- `optional = false`: the field is present if and only if the option is set. `gwf-evt`'s `petm0` column is read only, and then always, when `SURF_RATE_SPECIFIED` is set.
- `optional = true`: the field is absent unless the option is set, and may still be omitted when it is. A `boundname` column is switched on by `BOUNDNAMES`, but a row may leave it out. `gwf-maw`'s `angledata` list is the same for a whole block: it needs `NON_VERTICAL_WELLS`, which doesn't need it.

```toml
[petm0]
type = "double"
tagged = false
when = "surf_rate_specified"

[boundname]
type = "string"
tagged = false
optional = true
when = "boundnames"
```

A field with a `when` renders in brackets, like an optional one, e.g. `[<petm0>]`.

A [key set](#key-sets) may have a `when` too, which switches the component's part in a role on or off in the same way.

A `when` may instead name one of the component's [parameters](#parameters). The field is then switched on when the parameter is set where the file is bound. `gwf-mvr`'s `MODELNAMES` keyword has `when = "model2"` and isn't optional: MODFLOW 6 rejects a mover whose `MODELNAMES` disagrees with its binding, either way (`gwf-mvr.f90:785-798`), so it's set exactly when an exchange binds the mover. A writer can set it, and a user never needs to.

On an [observation](#observations) field, `when` names an option of the component declaring the observation, which is the observation's target, not of `utl-obs`. An observation can name a boundary only if its target sets `BOUNDNAMES`, so a `boundname` form has `when = "boundnames"`, and a component with no such option, like `gwf-chdg`, doesn't offer one.

This is about whether a field is present at all, not how many values it holds. A column sized by another field, like `aux` (one value per auxiliary variable), uses `shape` instead, and a size of 0 means it's absent.

#### `default`

The field's default value. Only relevant for optional fields. TODO: determine whether to keep. MF6 doesn't read DFN defaults, only flopy does. MF6 implements defaults internally, so care must be taken to keep DFNs in sync, or maybe IDM could read the default from the DFNs.

A list's default value is interpreted as a single element. This allows consumers to broadcast the value to arbitrary shapes.

#### `developmode`

`boolean (default: false)`. Feature flag indicating that the field is not released yet, only allowed in develop mode builds.

#### `netcdf`

`boolean (default: false)`. Marks a field that can appear in NetCDF input files.

#### `tagged`

`boolean (default: true)`. Whether the field begins with a keyword in input files. On a scalar or an array, it says whether the field's own name precedes its value, e.g. `MAXBOUND <maxbound>`. Other types derive it, so it is never declared on them:

- A keyword always begins with itself, so it is always tagged.
- A record is tagged if its first field is, or is a dynamic keyword (see [`dynamic`](#dynamic)).
- A union is tagged if every arm is, so that the keyword picks the arm. This is a tagged union in the type-theory sense. An untagged union has an arm that begins with a value instead.
- A list is tagged if its item is (see [List](#list)).

A composite never begins with its own name. A keyword before a composite is a field of an enclosing record, e.g. `gwf-oc`'s `SAVE <rtype> <ocsetting>`, where `ocsetting` is a union.

### Scalars

Scalar fields define a single value.

#### Keyword

Type `keyword`. Represents a boolean choice. In input files, the presence of a keyword indicates true, its absence false.

##### Type-specific attributes

###### `aliases`

`[string] (default: [])`. Other spellings MF6 accepts for the keyword.

#### String

Type `string`.

##### Type-specific attributes

###### `valid`

`[string] | null`. Permitted values (enumeration constraint). Empty list is treated as absent.

###### `case_sensitive`

`boolean (default: false)`. Indicates that the string's case must be preserved. The MF6 parser uppercases strings by default.

###### `time_series`

`boolean (default: false)`. Marks fields where the parser accepts either a string literal or a time-series name (referencing a `utl-ts` object).

###### `pk`

`boolean | {scope} (default: false)`. Marks this scalar as the primary key of its containing list's item record: no two rows share a value. Valid only on integer or string scalars that are columns in a list item record. At most one column per list item may be marked pk. `true` for an unscoped key; `{ scope = "<column>" }` for a key unique only within another column's value (see [Scoped keys](#scoped-keys)).

###### `fk`

`string | {path, scope} | {path, rule} | {key, scope} | {key, rule} | null (default: null)`. Marks this scalar as a foreign key. Valid only on integer or string scalars that are columns in a list item record. One of:

- a hierarchical path, `"block.field"` or `"component.block.field"`, naming the target `pk` column, or, for a scoped reference, a table `{ path = "<path>", scope = "<column>" }` (see [Scoped keys](#scoped-keys)). A string's path may also name a string array, whose entries are then the valid values (e.g. `"options.auxiliary"`);
- a table `{ key = "<name>", scope = "<column>" }`, naming a key set of the instance the scope picks (see [Key sets](#key-sets)).

In either table, a `rule` may take the place of the `scope` (see [Rules](#rules)).

See "Primary/foreign keys".

###### `dynamic`

`boolean (default: false)`. Marks this string as a **dynamic keyword**: its value is itself a keyword, one of the keys its `fk` names, so a record it begins is keyword-led (see [List](#list)). Requires `tagged: false` and an `fk` that is a plain path (no scope or rule), and is valid only on a record's first field. Its keywords must be known before its line is read, so they can't depend on a scope later on the line, or on a rule. This is a fact about the input grammar, separate from `fk`, which only says what the value references. A leading untagged string with an `fk` is otherwise data: for example, `utl-hpc`'s `partitions` rows begin with a model name, an `fk` to `sim-nam.models.mname`, but are an untagged table.

#### Integer

Type `integer`.

##### Type-specific attributes

###### `valid`

`[integer] | null`. Permitted values (enumeration constraint). Empty list is treated as absent.

###### `time_series`

`boolean (default: false)`. Marks fields where the parser accepts either a numeric literal or a time-series name (referencing a `utl-ts` object). Not inferable from structural type. Also appears on array fields (where it references a `utl-tas` object instead). Note that `utl-tas` currently only works with layered arrays, not full-grid arrays, though generalizing has been considered.

###### `index`

`boolean | "signed" (default: false)`. Marks this scalar's value as a 1-based index requiring MF6's 1-based (file) <-> 0-based (Python) translation on read/write. A pure serialization fact, orthogonal to `pk`/`fk`: it does not claim the value identifies or points at a list row, only that it needs the numeric-base conversion. Not valid on `String` scalars — such fields (e.g. dynamic, name-resolved identifiers) never need this conversion.

`"signed"` marks a signed index: the value's magnitude is the 1-based index, and its sign carries a separate meaning, which only the field's description defines. There is no 0-based signed equivalent (index 0 has no negative), so a consumer must keep the sign apart from the magnitude rather than translate the value as a whole. A `fk` on a signed index applies to the magnitude.

###### `pk`

`boolean | {scope} (default: false)`. Marks this scalar as the primary key of its containing list's item record: no two rows share a value. Valid only on integer or string scalars that are columns in a list item record. At most one column per list item may be marked pk. `true` for an unscoped key; `{ scope = "<column>" }` for a key unique only within another column's value (see [Scoped keys](#scoped-keys)).

###### `fk`

`string | {path, scope} | {path, rule} | {key, scope} | {key, rule} | null (default: null)`. Marks this scalar as a foreign key. Valid only on integer or string scalars that are columns in a list item record. A hierarchical path, `"block.field"` or `"component.block.field"`, naming the target `pk` column, or, for a scoped reference, a table `{ path = "<path>", scope = "<column>" }` (see [Scoped keys](#scoped-keys)), or a table `{ key = "<name>", scope = "<column>" }` naming a key set of the instance the scope picks (see [Key sets](#key-sets)). In either table, a `rule` may take the place of the `scope` (see [Rules](#rules)). See "Primary/foreign keys".

###### `allow_zero` (integer)

`boolean (default: false)`. Whether the `fk` may give 0 to reference no row. Requires an `fk` and `index: true`: no 1-based index is 0, so 0 can't name a row. MF6 allows it on `gwf-lak`'s `outlets.lakeout`, for an outlet discharging out of the model, and `gwf-uzf`'s `packagedata.ivertcon`, for a cell with no UZF cell below it. As for a [cellid](#allow_zero), this is not [`optional`](#optional): the 0 is still written. In memory, where indices are 0-based, a consumer must keep "no row" distinct from the first row.

#### Double

Type `double`.

##### Type-specific attributes

###### `time_series`

`boolean (default: false)`. Marks fields where the parser accepts either a numeric literal or a time-series name (referencing a `utl-ts` object). Not inferable from structural type. Also appears on array fields (where it references a `utl-tas` object instead). Note that `utl-tas` currently only works with layered arrays, not full-grid arrays, though generalizing has been considered.

#### CellID

Type `cellid`. A grid cell reference, resolved against the grid (DIS/DISV/DISU) it refers to: `ncelldim` integers, the cell's components (layer, row, column for DIS; layer, cell2d for DISV; node for DISU). Its width is a property of the type, the `ncelldim` of that grid, so it has no shape; `ncelldim` is never resolved as a dim in the component's own scope. A cellid is always 1-based in the file, so it has no `index` attribute. Several cellids are an [array](#array) with `dtype` `"cellid"`.

A cellid is only valid as a column in a list item, where each row names its cell(s), or in an [observation](#observations) field, which reads like one. It renders as `<name(ncelldim)>`.

##### Type-specific attributes

###### `model`

`string | null (default: null)`. Which model's grid the cellid refers to: `null` for the grid of the component's own model, or the name of one of the component's [parameters](#parameters) whose type is a model, for that model's grid. A parameter that's unset where the file is bound is null, so it means the component's own model too, so a component read in either context (e.g. `gwf-gnc`, under an exchange or a model) gives the value unconditionally. A cellid in an exchange ([`subtype`](#subtype) `"exchange"`) must name one, since an exchange has no grid of its own, and a list item naming a model on one cellid column must name one on every cellid column. For example, in an exchange `cellidm1` is `"model1"` and `cellidm2` is `"model2"`, set from `EXGMNAMEA` and `EXGMNAMEB`; in `gwf-gnc`, `cellidn` and `cellidsj` are `"model1"` and `cellidm` is `"model2"`. The position of a column says nothing about its model: GNC's columns, in order, refer to models 1, 2 and 1.

**Note:** The values are strings, not integers, as `true == 1` in many languages (e.g. Python). A reader rejects an integer or boolean `model`.

###### `allow_zero`

`boolean (default: false)`. Whether the cellid may refer to no cell, given as zero for every component (e.g. `0 0 0` for DIS). MF6 allows this in two places: `gwf-sfr`'s packagedata `cellid`, for a reach not connected to the groundwater model, and `gwf-gnc`'s `cellidsj`, for a dummy contributing cell with a zero factor. This is not [`optional`](#optional): the zeros are still written.

#### File

Type `file`. A path to another file.

If a file option is introduced by one or more leading keywords (e.g. `CROSS_SECTION TAB6` before `FILEIN <tab6_filename>`), those keywords are ordinary `Keyword` fields alongside the `File` field in the enclosing `Record`, in declaration order -- `File` carries no keyword/tag data of its own. A `File` with no enclosing record, such as `sim-nam`'s `TDIS6 <tdis6>`, is `tagged: true` instead, using its own `name` as the tag like any other tagged scalar field.

##### Type-specific attributes

###### `direction`

`"in" | "out"`. Whether the program reads or writes the file. Required.

###### `mode_keyword`

`boolean (default: true)`. Whether a `FILEIN` (or `FILEOUT`, per `direction`) keyword precedes the path. Name-file entries have none: `TDIS6 <tdis6>` in `sim-nam`, or `<ftype> <fname> [<pname>]` rows in a model name file.

###### `component`

`string | [string] | null (default: null)`. The component the file is input for. A `file` field with a `component` is a [binding](#bindings): it makes the file it names a child of the file it's in. Valid for components whose `parent` admits this one. Only valid when `direction` is `"in"`.

###### `component_ftype`

`string | null (default: null)`. Names a sibling `string` field in the same record whose value is the target component's **ftype** (e.g. `GWF6`, `DIS6`, `IMS6`, `GWF6-GWF6`). The token picks one ftype family among `component`'s matches; the target file's own options then pick the variant, as above. For example, a model name file's `packages` rows have `fname` with `component: "package"` and `component_ftype: "ftype"`, and `sim-nam`'s `models` rows have `mfname` with `component: "model"` and `component_ftype: "mtype"`.

Each component declares its token in [`ftype`](#ftype).

###### `args`

`{string: string} (default: {})`. The arguments this [binding](#bindings) passes the target's [parameters](#parameters), by name. Each names a sibling field with an `fk`, i.e. another field of the binding's record, or one of this component's own parameters, passed on. For example, `sim-nam`'s `exchanges` rows have `exgfile` with `args = { model1 = "exgmnamea", model2 = "exgmnameb" }`. Only valid with `component`.

### Composites

Three kinds of composite type are relevant to MF6: [product](https://en.wikipedia.org/wiki/Product_type) (record), [sum](https://en.wikipedia.org/wiki/Tagged_union) (union), and collection (array, list).

Composite fields are explicitly nested so that the composite structure is reflected in the schema. Product and sum types have multiple nested subfields. Lists have a single nested subfield. Arrays have no nested subfields; see below.

#### Array

Type `array`.

Arrays are not proper composites. An array does not have an item subfield as does a list. Instead, it has a `dtype` attribute identifying its scalar element type. An array may not contain composite elements; `dtype` must be a scalar type.

A 1D array may have absent or empty `shape`, indicating no constraint on its size, in which case it is called **self-sizing**. Self-sizing arrays are parsed by MF6 dynamically at runtime. The size of a self-sizing array may serve as a dimension for other arrays (see below).

An array appearing as a subfield of a record is called an **inline array**. Inline arrays with a declared shape are self-explanatory: their elements are written on the record's line, in [shape order](#shape). A row's layout should be fixed by the component's dimensions, except for its last field. So an inline array whose shape names only dimensions may be anywhere in the record, but one whose size varies by row must be the record's right-most subfield. That is a self-sizing array, which makes the record essentially a variadic tuple, or one whose shape names a sibling field or a column of another list's row (see [Dimensions](#dimensions)). The one exception is a [union](#union): a union's arm, and so its width, is chosen by the union's own tokens. For example, `utl-obs`'s `id` (a cellid, an index or a boundname) is followed by `id2`. A reader can then split a row into its fields without evaluating any other field, row or block, so a context-free grammar describes it, the last field taking the rest of the line.

##### Type-specific attributes

###### `dtype`

`string`. The array's data type. Must be one of the scalar types: `"keyword"`, `"integer"`, `"double"`, `"string"` or `"cellid"`. An array of cellids is shaped only by what counts them: `gwf-gnc`'s `cellidsj` has shape `["numalphaj"]`, `numalphaj` cellids written one after another, each `ncelldim` integers.

###### `shape`

`[string] (default: [])`. The array's shape, as a list of shape expressions, one per dimension. An empty list means the array is 1-dimensional and **self-sizing** (see above). Each length is exact unless its expression is prefixed with an inequality operator (e.g. `"<=n"`); see [Bounds](#bounds).

Dimensions are listed fastest-varying first, i.e. in the order elements are read from (or written to) the input file. A 3D grid array is `["ncol", "nrow", "nlay"]`. A cellid's own components vary fastest of all, so an array of cellids renders with `ncelldim` first, e.g. `<cellidsj(ncelldim, numalphaj)>`, though `ncelldim` isn't in its shape (see [CellID](#cellid)).

###### `time_series`

`boolean (default: false)`. Marks fields where the READARRAY invocation may be replaced by a TAS name referencing a `utl-tas` time-array series object. At any model time, the TAS provides an interpolated grid-shaped array. Distinct from the scalar case: references `utl-tas`, not `utl-ts`. Note that `utl-tas` currently only works with layered arrays, not full-grid arrays, though generalizing has been considered.

###### `index`

`boolean | "signed" (default: false)`. Marks the array's elements as 1-based indices requiring MF6's 1-based (file) <-> 0-based (Python) translation (e.g. `icvert`, `ja`, `irch`, `ievt`). `"signed"` marks each element as a signed index, as for a scalar (e.g. SFR's `ic`). Only valid when `dtype` is `"integer"`.

###### `fk`

`string | null (default: null)`. Marks the array's (nonzero) elements as a foreign key, each a reference to a row (by `pk`) in another list. On a grid array that's a per-grid-cell reference, rather than the per-list-row reference a scalar `fk` expresses (e.g. a grid-wide array giving each cell's cross-section id, referencing the cross-section package's `packagedata`). On an array column in a list item record, each row references several rows (e.g. SFR's `ic`, the reaches connected to a reach). On a `"string"` array, each entry is a key: a row's `pk` value, or, as for a string scalar, an entry of a string array the path names. Only valid when `dtype` is `"integer"` or `"string"`. A hierarchical path (`"[component.]block.field"`), as for a scalar, but never scoped, ruled or a key set, since an array has no sibling columns of its own. An array has no `pk` counterpart, since it has no rows of its own to be a key of. See "Primary/foreign keys".

###### `model`, `allow_zero`

As for a [CellID](#cellid), applying to each element. Only valid when `dtype` is `"cellid"`. An array of cellids may not set `index` (cellids are always 1-based), `fk`, `time_series`, `layered` or `netcdf`.

#### Record

Type `record`. Product type. In MF6 input files, records appear on a single line, except for a record that consists of a dynamic keyword (see [List](#list)) followed by an array: it is read like a tagged array whose tag is the key's value, i.e. the key on its own line, then the array in READARRAY format on the following lines. Record subfields may or may not be `tagged`, and the first decides whether the record is. While blocks can be considered product types also, in the DFN specification only records are considered fields; blocks are considered named collections of related fields.

##### Type-specific attributes

###### `fields`

`{string: Scalar | Array | Record | Union}`. Subfields, required.

**Note:** An array appearing as a subfield of a record is read inline on the same line, not in the READARRAY format, except as above. If the array's `shape` uses a row-level column lookup, the record is effectively a variadic tuple: its width varies per row as determined by a column in a FK-linked list. See [Row-level column lookups](#row-level-column-lookups).

**Note:** if a nested record appears inside another record, the inner record's contents should appear inline inside the outer record's contents, on the same line.

#### Union

Type `union`. Sum type.

##### Type-specific attributes

###### `arms`

`{string: Scalar | Array | Record}`. Subfields, required.

A union is usually tagged: each arm begins with its own keyword, which picks the arm. An untagged union has an arm that begins with a value instead, and the value alone may not pick the arm. A union can't be another union's arm: a tagged one's arms could be the outer union's own, and an untagged one has no keyword to pick it. `utl-obs`'s `id` is a cellid, a 1-based index (e.g. a lake number), or a boundname, depending on the parent package and the observation type. The parent's [`observations`](#observations) say which.

A reader tries an untagged union's arms in order. A `keyword` arm is its own name as a literal token, matched case-insensitively, so a keyword arm before a number arm expresses "a number, or this word". For example, `gwf-lak`'s `bedleak` has arms `none` (a keyword) and `value` (a double), and `gwf-maw`'s `HEAD_LIMIT` takes `OFF` or a number. Since unions don't nest, `HEAD_LIMIT`'s arm of `mawsetting` is a tagged record of the `head_limit` keyword and such a union, `head_limit_value`: `HEAD_LIMIT <head_limit_value>`.

#### List

Type `list`. Collection type. Unlimited but for one rule: a list may not contain another list. Lists are distinct from arrays in two ways: a list element may be a composite type and a list admits sparse representations.

A list is **tagged** if and only if its `item` type is keyword-led, i.e. tagged. This is a property of the definition, not of any particular input file. A type is keyword-led if it is a `keyword`, a tagged scalar or array (which begins with its own name), or a record whose first field is keyword-led or is a **dynamic keyword**: a `string` marked [`dynamic`](#dynamic), whose value is one of the keys its `fk` names, e.g. an entry of a string array. A dynamic keyword's possible values are known keywords once its `fk` target has been read, though not when the definition is written. A `union` item type is keyword-led if every arm is, since each arm is a distinct line form the item may take. For example, a record item `TS6 FILEIN <ts6_filename>`, or a union item whose arms are `ALL` and `FREQUENCY <frequency>`. Otherwise it is **untagged**. This is derived from `item` rather than declared (like a block's optionality), and determines where the list may appear in its block (see [Field ordering](#field-ordering)).

Untagged lists are tables: a block body of items, one per line, e.g. a stress package's period data. Tagged lists also express a line that may be repeated among a block's other fields, e.g. `TS6 FILEIN <ts6_filename>`, which MODFLOW 6 accepts any number of times in a package's options block (one per time-series file). A tagged list whose item begins with a dynamic keyword expresses a field whose name is chosen by the user. For example, an array-based stress package (e.g. `gwf-rcha`) reads one grid array per auxiliary variable, each introduced by that variable's name:

```yaml
aux:
  type: list
  optional: true
  shape: ["<=auxiliary"]
  item:
    type: record
    fields:
      auxname:
        type: string
        tagged: false
        fk: options.auxiliary
        dynamic: true
      aux:
        type: array
        dtype: double
        tagged: false
        shape: ["ncpl"]
```

```
BEGIN OPTIONS
  READASARRAYS
  AUXILIARY CONC TEMP
END OPTIONS

BEGIN PERIOD 1
  RECHARGE
    CONSTANT 0.001
  CONC
    CONSTANT 10.0
END PERIOD
```

##### Type-specific attributes

###### `item`

`record | union`. Item type, required.

###### `shape`

`[string] (default: [])`. The list's shape, as a list of at most one shape expression (lists are necessarily 1-dimensional).

An **empty `shape`** means the list length is unconstrained at schema-definition time. This is the correct representation for any list whose length is determined at runtime, or by another component, rather than by a declared dimension.

A **non-empty `shape`** (exactly one element) relates the list's row count to a declared dimension. A bare expression means *exactly* that many rows (`["n"]`). An expression prefixed with an inequality operator is a bound (`["<=n"]`: at most `n` rows); see [Bounds](#bounds). Whether a length is exact or a bound must be declared; it can't be inferred from the dimension's name.

**Note:** `utl-spc`'s period list also carries `shape: ["<=maxbound"]`, but not because `maxbound` counts rows, as a stress package's does. SPC's `maxbound` is the largest `bndno` it may give, and its period blocks [merge](#header). The bound follows from `bndno` being a `pk`: a period has at most one row per `bndno`.

### Dimensions

Dimensions come in two kinds, declared in two separate maps, because the same name can legitimately mean different things in each. `gwf-dis` declares an input dim `nodes` (the full grid cell count a modeler writes, sizing input arrays like `TOP`/`BOTM`/`IDOMAIN`) and *also* a runtime dim of the same name, `nodes` (the active-cell count after IDOMAIN exclusion, what memory variables like `X`/`IBOUND`/`K11` are actually shaped by) — matching MODFLOW 6's own `NODES`/`NODESUSER` memory-manager scalars. Splitting `dims`/`runtime_dims` into separate maps is what makes this safe: the end-user-facing side (`dims`, rendered into MF6IO template text a modeler reads) keeps the plain name `nodes`, while `nodesuser` is reserved for the memory-manager/API side (`runtime_dims`).

#### `dims` (InputDim)

Each entry has a `value` expression and a `scope`:

```yaml
dims:
  nlay:
    value: nlay                  # backed by integer field 'nlay'
    scope: model
  nodes:
    value: "nlay * nrow * ncol"  # derived from other dims
    scope: model
  nper:
    value: nper
    scope: simulation
  auxiliary:
    value: "len(auxiliary)"      # backed by self-sizing array field 'auxiliary'
    scope: component
```

`InputDim` entries may be used in the `shape` expression of `list` and `array` input fields, and in memory variable shapes.

The `value` attribute defines the dimension as a Python expression over the component's input:

- **Bare identifier** `nlay` — an integer field in this component, which must have the dimension's own name. The dimension takes the runtime value of that field.
- **`len(name)`** — the runtime length of a self-sizing array field.
- **`sum(list.column)`** — the sum of an integer column over a list's rows (`sum(packagedata.nlakeconn)`).
- **Arithmetic expression** `nlay * nrow * ncol` — integer literals and other dims, combined with `+`, `-`, `*`, `/` (exact) and `//`. May not use bare field names; all operands must be declared dimensions.

A dimension whose value is its own name is an **input dimension**: it *is* the field, so a consumer may set the field from data the dimension sizes (e.g. `numalphaj` from the number of cellids in `cellidsj`). Every other dimension is **derived**: a function of the input, which a consumer can evaluate and check data against, but not set. More generally, a consumer may set an unset input from data whenever a length determines it uniquely: `nseg` from the width of an array with shape `["nseg-1"]`, or a row's `ncvert` from the length of its `icvert`. `modflow_devtools.dfns` evaluates any dimension or shape expression with `dim_value`, and finds the input a length determines with `dim_input`; see [Evaluating dimensions and shapes](dfns.md#evaluating-dimensions-and-shapes).

#### `runtime_dims` (RuntimeDim)

Each entry has a `set_in` (required):

```yaml
runtime_dims:
  nbound:
    set_in: rp     # runtime-only: reset each stress period
  ncv:
    set_in: ar     # runtime-only: set once at grid allocation
  nodes:
    set_in: ar     # runtime-only: the active-cell count, after IDOMAIN exclusion
  nodesuser:
    set_in: ar     # runtime-only: the full grid cell count, restated under its memory-manager name
```

`RuntimeDim` entries may be used only in memory variable shapes, never in input field shapes — a sequential parser must know an array's size before reading it, so an input array may not be sized by a dim whose value is only known at runtime.

`set_in` indicates when MODFLOW first establishes the value:

- **`"ar"`** — set once during Allocate and Read (grid allocation). The value is constant for the lifetime of the simulation. Examples: `nodes` (active cell count, inherited from a discretization package), `ncv` (advanced package control volume count), `ncolbnd` (number of bound columns, fixed by package structure).
- **`"rp"`** — reset at the start of each stress period from user input. Examples: `nbound` (number of active boundary entries in the current period).

Canonical examples of dimensions:

```yaml
dims:
  # sim-tdis
  nper: {value: nper, scope: simulation}

  # gwf-dis
  nlay: {value: nlay, scope: model}
  nrow: {value: nrow, scope: model}
  ncol: {value: ncol, scope: model}
  ncpl: {value: "nrow * ncol", scope: model}
  nodes: {value: "nlay * nrow * ncol", scope: model}
  ncelldim: {value: "3", scope: model}

  # gwf-disv
  ncpl: {value: ncpl, scope: model}
  nodes: {value: "nlay * ncpl", scope: model}
  ncelldim: {value: "2", scope: model}

  # gwf-disu: NODES is a user-supplied DFN field carrying the full,
  # pre-IDOMAIN-reduction cell count, so it's kept as the input dim nodes
  # (matching what a modeler writes). njas is expressible because nja is
  # also a user-supplied DFN field.
  nodes: {value: nodes}
  njas: {value: "(nja - nodes) / 2"}

  # any package with an auxiliary array
  auxiliary: {value: "len(auxiliary)"}

runtime_dims:
  # stress package runtime dims
  nbound: {set_in: rp}   # active BCs this period, not derivable from input
  ncv: {set_in: ar}      # advanced package control volume count, no InputDim counterpart

  # gwf-dis (and every other discretization package): a memory variable's
  # "nodes" reference always means this RuntimeDim, never the same-named
  # InputDim above.
  nodes: {set_in: ar}
  nodesuser: {set_in: ar}
```

An inline array may have its size determined by an integer subfield in the same record, or if the record it is within is the item type of a list, by a column in another list.

If a record contains an `integer` field followed by an `array` whose shape expression names that field, the record is self-describing: it carries its own sizing information. Inline array dimensions of this kind need not be declared at the component level. For instance:

```yaml
connectiondata:
  type: list
  item:
    type: record
    fields:
      icno:
        type: integer
        fk: "packagedata.icno"
      ncvert:
        type: integer
      icvert:
        type: array
        dtype: integer
        shape: ["ncvert"]
```

If an inline array appears in a record which is the item type of a list, the array's size may be specified by a column in another regular list. This is a form of primary-/foreign-key relation; see [Primary/foreign keys](#primaryforeign-keys). The syntax for this form is `[component.]block.column(fk_field)`. If the list is in the same component, the dimension need not be declared in `dims`.

- `component`: the component name. Only required if in a different component.
- `block`: the name of the block containing the list. In all current cases the list field has the same name as its containing block, so this also serves as the list name.
- `column`: an integer subfield in the list's record item type.
- `fk_field`: an integer subfield in the referring array's record whose `fk` attribute resolves to a `pk` subfield in the dimension-providing record.

The parenthetical `(fk_field)` serves as the row selector, distinguishing this form from a derived dimension expression over the same path, e.g. `[component.]block.column`

The canonical example of this is `gwf-sfr.connectiondata.ic`, an array field whose length varies per reach according to the `ncon` column in `packagedata`:

```yaml
packagedata:
  type: list
  item:
    type: record
    fields:
      ifno:
        type: integer
        pk: true
      ncon:
        type: integer
      # ...

connectiondata:
  type: list
  item:
    type: record
    fields:
      ifno:
        type: integer
        fk: "packagedata.ifno"
      ic:
        type: array
        dtype: integer
        shape: ["packagedata.ncon(ifno)"]
```

`packagedata.ncon(ifno)` means: follow `ifno`'s FK to identify the `packagedata` row, then read `ncon` from it. Each `connectiondata` row has a different number of `ic` values; each record is a variadic tuple, making the list jagged.

#### Bounds

A shape expression gives an exact length. Prefixed with one of the inequality operators `<`, `<=`, `>` or `>=`, it gives a bound on the length instead: `"<=n"` means at most `n`. Any shape expression may be bounded, including a derived dimension, arithmetic offset, or row-level column lookup (`"<=block.column(fk_field)"`), with at most one operator per length. Bounds apply to `list` and `array` shapes. Memory variable shapes can't be bounded; MF6 allocates memory arrays at a definite size.

An unprefixed length is exact, so a DFN must mark every bound. A consumer may reject input that doesn't satisfy the relation: too many or too few rows for an exact length, too many for an upper bound, too few for a lower bound.

`modflow_devtools.dfns` evaluates shape expressions with `dim_value`; see [Evaluating dimensions and shapes](dfns.md#evaluating-dimensions-and-shapes).

#### Dimension scope

Dimensions may specify a `scope` attribute controlling which other components can inherit the dimension, i.e. whose [scope](#terms) it's in:

- **`"component"`**: only visible within this component (or to subpackages that list this component as their explicit parent). The default scope.
- **`"model"`**: visible to any component that can share the same model instance, as determined by component `parent` attributes. A dimension defined in component A with `scope: "model"` is visible to component B if:
  - A's `parent` contains a concrete model-name entry (e.g. `"gwf-nam"`, `"chf-nam"`), and
  - B's `parent` contains either that same model-name entry (meaning B can belong to the same model type), a generic type (`"model"` or `"package"`, meaning B can be attached to any such type), or a wildcard pattern (`"*"`, meaning B can be attached to any component). A concrete package entry in B's `parent` counts as that package's own parents: `utl-tvk`, with `parent: "gwf-npf"`, is in whatever model `gwf-npf` is.
- **`"simulation"`**: always visible to all components.

Examples:
- `gwf-dis.dims.nrow`, `ncol`, `nlay` have `scope: "model"`: accessible to `gwf-chd`, `gwf-wel`, and any other component whose parent is `gwf-nam`, but also to e.g. `utl-spca` (which has `parent: "package"`).
- `sim-tdis.dims.nper` has `scope: "simulation"`: accessible from all components.

Only a dimension that every component in the model (or simulation) shares should be widened beyond `"component"`: in practice, the discretization's grid dims and TDIS's `nper`. Other package dimensions (`maxbound`, `nseg`, `numgnc`, `nexg`, ...) describe a single instance of their component, since two EVT packages in a model can have different `nseg`, so they keep the default `"component"` scope even when the component's parent is a model or the simulation.

### Bindings

A MODFLOW 6 simulation is a tree of input files. `mfsim.nam` names the model name files, the exchanges and the solutions; a model name file names its packages; a package's options name its utility files, such as time series and observations. This section says how the DFNs describe that tree, and what a file can know about where it sits in it. It comes before [keys](#primary-and-foreign-keys) and [parameters](#parameters) because they resolve in the tree that bindings build.

#### Terms

- A **binding** is a field in a component's input that names a subcomponent's input file: a `file` field with a [`component`](#component), which says what the subcomponent is. `GWF6 model.nam gwf_1` in `mfsim.nam` binds `model.nam` as a `gwf-nam`.
- The subcomponent's **parent** is the component whose input holds the binding. Bindings build the simulation's tree, and the [`parent`](#parent) attribute says which component types may be the parent of which.
- A binding is one field of a record, and its **siblings** are the record's other fields: on the `GWF6 model.nam gwf_1` line, `GWF6` and `gwf_1`. Siblings may be keys, references or plain data, and may say something about the child, such as its name.
- A **reference** is a value that names something introduced elsewhere in the simulation, and resolves by looking it up in the tree: a row (an [`fk`](#primary-and-foreign-keys)), a key in a [key set](#key-sets), a grid cell (a [cellid](#cellid)) or a time series.
- A component's **parameters** declare what its references need from the component that binds it, and **arguments** are what the parent passes to them, at the binding. See [Parameters](#parameters).
- A reference resolves in its component's **scope**: what it can see by name. That's the component itself, its ancestors, `sim-tdis`, and the component's [parameters](#parameters), which its binding passes it. `sim-tdis` is a child of the simulation, not an ancestor, but there's only one, so every component can see it: its `nper` is a [dimension](#dimension-scope) of every component. The spec's other uses of scope are the same idea. A [dimension's scope](#dimension-scope) says which components' scopes include it, and a [scoped key](#scoped-keys) names the scope its key is unique in, or resolves in.

A binding and a reference are different things. A binding introduces what it names: the subcomponent is in the simulation because its parent binds it. A reference names something that exists without it, and resolves by looking it up in the tree, once bindings have built it. One row can hold both. `sim-nam`'s `exchanges` row binds the exchange file with `exgfile`, and refers to the exchange's two models with `exgmnamea` and `exgmnameb`, which are `fk`s to `sim-nam`'s `models`.

So a component's file says what it says, and the binding's siblings may say more about it. The question in each case is whether the file's references need any of that.

#### What a binding carries

Every binding in MODFLOW 6 is one of these cases.

| | Case | Example | The child needs | Said with |
|---|---|---|---|---|
| 1 | A file, and nothing else | `OBS6 FILEIN chd.obs` | nothing | [`component`](#component) |
| 2 | A sibling names the child | `CHD6 model.chd CHD-1` | nothing | a `pk` |
| 3 | A sibling says more, which the child doesn't use | `1 TAB6 FILEIN lake1.tab` | nothing | nothing |
| 4 | A sibling says what the child's references need | `GWF6-GWF6 model.gwfgwf gwf_1 gwf_2` | the exchange's models | `params`, `args` |
| 5 | The parent passes on what it was passed | `GNC6 FILEIN model.gnc` in an exchange | the exchange's models | `args` naming a parameter |
| 6 | One component, bound under different parents | `GNC6 model.gnc` in a model name file | nothing | no `args`: unset |
| 7 | A sibling names it by reference | `WEL-1 SPC6 FILEIN wel.spc` in SSM | the flow package `WEL-1` | `args` naming a column with an `fk` |
| 8 | Another row in the parent says it | `WEL-1 AUX CONCENTRATION` in a transport SSM's `sources` | the flow model | a [rule](#rules) |

**1. A file, and nothing else.** Most bindings name a file and its component, and that's all the child needs. Its references resolve against its parent:

```
# a CHD package's options
TS6 FILEIN chd.ts
OBS6 FILEIN chd.obs

# chd.obs
BEGIN continuous FILEOUT chd.obs.csv
  q-west  chd  west
END continuous
```

`west` names a CHD boundary, as CHD's [`[observations]`](#observations) declares, and an observation by cellid is in the CHD's model's grid. `utl-obs` is bound by 52 components and needs nothing from any of them: whatever binds it is what it observes. References can also point down the tree: a CHD head given as a time series name names a series in the TS file it binds.

**2. A sibling names the child.** A name file's row gives the child its name:

```
# a GWF model name file's packages
CHD6 model.chd CHD-1
```

`pname` is a key of the row (`pk`), and other files refer to the package by it, within its model: a mover's `packages`, a transport model's SSM. The name is the parent's data, though, and the CHD file never refers to itself, so the child needs nothing. `mfsim.nam`'s `models` rows name models the same way, and its `solutiongroup` rows name the models each solution solves, which the solution's file never mentions.

**3. A sibling says more, which the child doesn't use.**

```
# a LAK package's tables
1 TAB6 FILEIN lake1.tab
```

`ifno` says which lake the table is for. The table holds stage, volume and area, and nothing in it depends on the lake, so nothing is passed. SFR's cross-section tables are the same. A binding passes only what the child's references need.

**4. A sibling says what the child's references need.**

```
# mfsim.nam exchanges
GWF6-GWF6 model.gwfgwf gwf_1 gwf_2

# model.gwfgwf exchangedata: cellidm1, cellidm2, ihc, cl1, cl2, hwva
1 5 10   1 5 1   1 50.0 50.0 100.0
```

The first cellid is in `gwf_1`'s grid and the second in `gwf_2`'s, but nothing in the exchange file says which models those are. The binding's siblings do: `exgmnamea` and `exgmnameb`, which are references to `sim-nam`'s `models`. So every exchange declares two [parameters](#parameters), typed by the models it connects, and the binding passes them:

```toml
# exg-gwfgwf
[params.model1]
type = "gwf-nam"

[params.model2]
type = "gwf-nam"

# sim-nam exchanges row
[blocks.exchanges.fields.exchanges.item.fields.exgfile]
args = { model1 = "exgmnamea", model2 = "exgmnameb" }
```

The cellids then say which parameter they're in: `cellidm1` has [`model`](#model) `"model1"`, and `cellidm2` has `"model2"`.

**5. The parent passes on what it was passed.**

```
# model.gwfgwf options
GNC6 FILEIN model.gnc
MVR6 FILEIN model.mvr

# model.mvr period: mname1, pname1, id1, mname2, pname2, id2, mvrtype, value
gwf_1 WEL-1 1   gwf_2 LAK-1 1   FACTOR 1.0
```

GNC's cellids and the mover's model names are in the exchange's models, which only the exchange's row in `mfsim.nam` says. The exchange passes its own parameters on:

```toml
# exg-gwfgwf
[blocks.options.fields.mvr_filerecord.fields.mvr6_filename]
args = { model1 = "model1", model2 = "model2" }
```

MVT and MVE, bound the same way in transport exchanges, refer to no model, so they're passed nothing.

**6. One component, bound under different parents.** GNC and MVR can also be a model's packages:

```
# a GWF model name file's packages
GNC6 model.gnc
MVR6 model.mvr
```

A model name file passes them nothing, so their parameters are unset, which means null. Whatever names a parameter says what null means: a GNC whose cellids' models are null reads them all in its own model, and a mover whose `model2` is null has no `MODELNAMES` and no model columns.

**7. A sibling names it by reference.**

```
# a GWT model's SSM fileinput
WEL-1 SPC6 FILEIN wel.spc

# wel.spc period: bndno, spcsetting
1 CONCENTRATION 10.0
```

SPC's `bndno` numbers the bounds of `WEL-1`. The argument is the binding's sibling `pname`, and the parameter is what it references, the package, not the string:

```toml
# utl-spc
[params.target]
type = "package"
rule = "no_advanced_transport"

# gwt-ssm, gwe-ssm fileinput row
[blocks.fileinput.fields.fileinput.item.fields.spc6_filename]
args = { target = "pname" }
```

`WEL-1` is a package of the flow model, not of the transport model that SSM is in, so `pname`'s `fk` has the rule `flow_model`, which case 8 explains.

**8. Another row in the parent says it.**

```
# a GWT model's SSM sources
WEL-1 AUX CONCENTRATION
```

`WEL-1` is a package of the flow model that a `GWF6-GWT6` exchange pairs with this transport model. `mfsim.nam` says so, and `mfsim.nam` binds the transport model, but not in that binding's siblings. The pairing is in an `exchanges` row, which refers back to the transport model by `exgmnameb`. An argument names only a sibling or one of the parent's parameters, so no argument can pass it. A [rule](#rules) does: `flow_model`. With flows read from a budget file there is no exchange, and no check.

### Primary and foreign keys

A reference names something in the tree that [bindings](#bindings) build, and resolves in its component's [scope](#terms). This section covers references to rows and keys; [cellids](#cellid) and [time series](#time_series) are covered with their types.

Sometimes a column in one list identifies a row in another list. This can be conceptualized as a primary key (PK) / foreign key (FK) relation. Integers and strings may encode PK/FK semantics with attributes `pk` and `fk`. A column referencing a grid cell instead of another list's row is a distinct concern, handled by the [`cellid`](#cellid) type rather than `pk`/`fk` — grid cells are resolved against the grid (DIS/DISV/DISU) the column refers to at runtime, not looked up via a `pk` column.

**Note**: `pk` is only valid on integer and string fields appearing as columns in a tabular (i.e. regular) list's record item type. `fk` is valid there too, and additionally on integer- and string-`dtype` `Array` fields (see [Array](#array)) — there each element references another list's row, per grid cell for a grid array, or several per row for an array column in a list item; a string array's entries are keys.

A `pk` column may be optional when MODFLOW assigns a default key to a row that omits it, e.g. a model name file's `packages.pname`, where an unnamed stress package is named `<TYPE>-<N>`. The keys are then unique only after defaults are assigned, so a consumer resolving references must assign them the same way.

A `pk` means unique: a file in which two rows of a list share a key is invalid, and a reader or writer that validates input should reject it.

An `fk` names an existing row: a file in which one names no row is invalid. An integer `fk` may give 0 for no row only if it says so with [`allow_zero`](#allow_zero-integer).

An `fk` is a hierarchical path of the form `"[component.]block.field"`, naming the `pk` field it references. The `component` segment is necessary for cross-component references; it may be omitted for within-component references. On a `string` field, the path may instead name a string array (e.g. `"options.auxiliary"`), whose entries then act as the key set: the array is in effect a one-column list whose entries are its keys. A dynamic keyword (see [`dynamic`](#dynamic)) needs this form when its keywords are a string array's entries.

A cross-component `fk` resolves in the file's [scope](#terms): against an ancestor of the instance the file is input for (e.g. `sim-nam`, or a model's name file for a reference from one of its packages), or through a [parameter](#parameters).

#### Scoped keys

MODFLOW names things hierarchically: a package name is unique within a model, and a model name within the simulation. A scoped key is a qualified name, like `mname1::pname1` in C++, whose `::` is called the scope resolution operator: `pname1` is resolved in the [scope](#terms) of model `mname1`. A key can carry a **scope**, the name of another column in the same record that qualifies it, or of a record enclosing it within the same list item (a union arm's column may be scoped by the list item's). The scope belongs to the key, so it's written inside `pk` or `fk`:

```toml
pk = { scope = "mname" }
fk = { path = "packages.pname", scope = "mname1" }
```

- A `pk` with scope `s` is unique within `s`: rows are unique by (`s`, the key).
- An `fk` with scope `s` takes the target key's qualifier from `s`.
  - Within a component (`"block.field"`), the target `pk` must be scoped too, and `s` matches the target row's scope column. If both scope columns have an `fk`, it must be the same.
  - Across components (`"component.block.field"`), `s` picks the target component's *instance*. `s` must name that instance: it must be an `fk` to the key of the row that binds that component in its parent, i.e. a list whose item has a `file` naming the component (see [`component`](#component)), either directly or through other `fk`s. For example, `gwf-mvr`'s `pname1` names a `packages` row, whose `pname` names a row of a model name file's `packages`.
- An absent scope value means the current scope, as a relative path resolves against the current directory. For example, `gwf-mvr`'s `packages` rows name a package within a model, `mname`, which is given only in an exchange's mover; in a model's own mover it's absent and means that model. Like an optional `pk` given a default, the key is complete once the default is applied.
- A scope column's own key may be scoped, forming a chain, but not a cycle.
- If a column's `pk` and `fk` are both scoped, the scope is the same column.
- A scope names the nearest column of that name: in the key's own record, then in each enclosing record of the same list item.

For example, MODFLOW 6 rejects a mover whose `packages` block lists the same model and package twice, and looks each period row's provider and receiver up among those rows:

```toml
[blocks.packages.fields.packages.item.fields.pname]
pk = { scope = "mname" }
fk = { path = "gwf-nam.packages.pname", scope = "mname" }

[blocks.period.fields.perioddata.item.fields.pname1]
fk = { path = "packages.pname", scope = "mname1" }
```

A scoped key is a composite key whose columns form a hierarchy. In database terms:

| DFN | SQL |
|---|---|
| `pname.pk = {scope = "mname"}` | `PRIMARY KEY (mname, pname)` |
| `pname1.fk = {path = "packages.pname", scope = "mname1"}` | `FOREIGN KEY (mname1, pname1) REFERENCES packages (mname, pname)` |
| "if both scope columns have an `fk`, it must be the same" | a composite foreign key's column correspondence |
| an absent scope value means the current one | no equivalent: with SQL's default `MATCH SIMPLE`, a NULL skips the check |

Every composite key in MODFLOW 6 is hierarchical, so there is no separate tuple form. Features' connections and diversions are numbered within the feature:

```toml
# gwf-sfr diversions: (ifno, idv) is unique ("specified more than once")
[blocks.diversions.fields.diversions.item.fields.idv]
pk = { scope = "ifno" }

# gwf-sfr period: the diversion arm's idv is one of the row's reach's diversions
[blocks.period.fields.stress_period_data.item.fields.sfrsetting.arms.diversionrecord.fields.idv]
fk = { path = "diversions.idv", scope = "ifno" }
```

Likewise `gwf-lak`'s `connectiondata.iconn` and `gwf-maw`'s `connectiondata.icon` are scoped by `ifno`. MAW's `angledata.icon` and the LAK and MAW observations' connection numbers reference them, with the same scope.

#### Key sets

A normal `fk` is written as a path because the referrer knows the target's type: `gwf-mvr`'s `pname1` always names a row of its own `packages`. When the referenced instance is picked at runtime and may be one of several component types, the referrer can't write a path. Instead, it names a **role**, and each component type that can play it says what it means, like an interface or protocol. A component declares its roles in [`keys`](#keys):

```toml
# gwf-lak
[keys]
mover_provider = { path = "outlets.outletno", when = "mover" }
mover_receiver = { path = "packagedata.ifno", when = "mover" }

# gwf-wel, and other standard boundary packages with a MOVER option
[keys]
mover_provider = { path = "<=maxbound", when = "mover" }
bound = "<=maxbound"
```

In relational terms, a role is a supertype table: each declaring component adds its keys to it, keyed by (instance, key), and an `fk` with `key` is an ordinary foreign key to it.

An `fk` names a role with `key`, and picks the instance with a scope, as for a scoped key across components, or with a [parameter](#parameters):

```toml
# gwf-mvr period id1 / id2
fk = { scope = "pname1", key = "mover_provider" }
fk = { scope = "pname2", key = "mover_receiver" }
```

A key set is written as its path, which is either:

- `"block.field"`: a list's unscoped `pk`, or a string array, as for an `fk`'s path within a component;
- a bound `"<=dim"`, using the [Bounds](#bounds) syntax: any 1-based index from 1 to `dim`, a dimension the component can see. MODFLOW 6 checks a mover's ids against the package's size, not its rows (`Mover.f90:152-158`, `174-180`). A period block's list may differ by period, and its largest size is `maxbound`.

Or it's written as several `"block.field"` paths, columns of one type. The key set is then their union, and since it's a supertype table, its key spans them: a value appears at most once across all of them. That's how a key spans two lists. SSM names a flow package in `sources` or `fileinput`, not both. MODFLOW 6 records each package's source type in one array, `isrctype`, and rejects a second (`tsp-ssm.f90:814-821`, `912-919`):

```toml
# gwt-ssm, gwe-ssm
[keys]
source = ["sources.pname", "fileinput.pname"]
```

A key set needn't be named by any `fk`; this one is there for its key. A bound can't be one of several paths.

A key set may be switched on by an option, written `{ path = "<path>", when = "<keyword>" }`. As for a field's [`when`](#when), the keyword is one in the component's `options` block. Without it set, the component has no keys in the set, so it doesn't play the role and an `fk` naming it fails. MODFLOW 6 rejects a mover row naming a package without its `MOVER` option set (`gwf-mvr.f90:942-971`), so every mover role has `when = "mover"`. The same check also covers `gwf-mvr`'s `packages` block, whose rows needn't be named by any period row: the [rule](#rules) `mover_enabled` says a listed package must play a mover role.

A component that doesn't declare a role can't be named by an `fk` with that `key`. A validator checks that:

- each `key` an `fk` uses is declared by at least one component its scope or parameter can name;
- each declared `path` is valid in its component;
- a `<=dim` path is referenced only by an integer column with `index: true`, and a `"block.field"` path by a column of the same type.

The roles in MODFLOW 6:

| role | declared by | referenced by |
|---|---|---|
| `mover_provider` | packages with a MOVER option, when it's set: `<=maxbound` for standard boundary packages (`BoundaryPackage.f90:282-285`); `packagedata.ifno` for SFR, MAW and UZF; `outlets.outletno` for LAK | `gwf-mvr`'s `id1` |
| `mover_receiver` | when MOVER is set, `packagedata.ifno` for SFR, MAW, UZF and LAK (its lakes) | `gwf-mvr`'s `id2` |
| `bound` | `<=maxbound` for every non-utility package with a `maxbound` dimension; `packagedata.ifno` for SFR and UZF; `<=nlakeconn` for LAK; `<=ngwfnodes` for MAW | `utl-spc`'s `bndno` |
| `source` | `["sources.pname", "fileinput.pname"]` for `gwt-ssm` and `gwe-ssm` | nothing: its key is the point |

These follow each package's `pakmvrobj%ar(nproviders, nreceivers)` call: `(maxbound, 0)` for a standard boundary package, `(maxbound, maxbound)` for SFR (`gwf-sfr.f90:1775`, `maxbound` being NREACHES) and UZF (`gwf-uzf.f90:260`, NUZFCELLS), `(nmawwells, nmawwells)` for MAW (`gwf-maw.f90:2100`), and `(noutlets, nlakes)` for LAK (`gwf-lak.f90:3276`).

```toml
# utl-spc period bndno: a bound of the flow package its SSM row names
pk = true
fk = { key = "bound", param = "target" }
```

MODFLOW 6 checks `bndno` only against SPC's own `maxbound`, which must be at least the flow package's bound count (`TspSpc.f90:326-349`).

An advanced package's bounds are its features or its connections. SFR and UZF have one per reach or UZF cell. LAK and MAW have one per connection, numbered through every feature's connections in feature order, NLAKECONN or `sum(ngwfnodes)` in all (`gwf-maw.f90:935`). SSM applies SPC to an advanced package only when no advanced transport package is paired with it (`tsp-ssm.f90:195`). Array-based packages (`gwf-rcha`, `gwf-evta`) declare no `bound`: MODFLOW 6 pairs them only with array-based SPC (`utl-spca`), which has no `bndno` (`TspSpc.f90:351-383`).

[Observations](#observations) use the same idea, keyed by observation type: each component says what an observation's ID names, on the target side.

#### Rules

Some constraints can't be said with a path, a scope or a [parameter](#parameters). A transport model's SSM names packages of whichever flow model an exchange pairs it with. `mfsim.nam` says which, in an `exchanges` row and not among the siblings of the binding that names the transport model, so no argument can pass it (case 8 in [What a binding carries](#what-a-binding-carries)). With flows from a budget file, nothing says it. A mover's packages must have `MOVER` set. Instead, the `fk` or parameter names a **rule**: the spec states what the rule means, below, and consumers implement it in code, like JSON Schema's `format`.

A rule names a subset of the target, and the value must be in it. In relational terms, the `fk` references a named view rather than the target table. A rule may stand in for a scope, or narrow a scoped target further:

```toml
# gwt-ssm / gwe-ssm sources.pname and fileinput.pname
pk = true
fk = { path = "gwf-nam.packages.pname", rule = "flow_model" }

# gwf-mvr packages.pname: the scope picks the model, the rule narrows its packages to movers
pk = { scope = "mname" }
fk = { path = "gwf-nam.packages.pname", scope = "mname", rule = "mover_enabled" }
```

The rest of the `fk` is checked as usual, by its scope or as if unscoped: its path must name a `pk` (or string array), and its `key` must be declared by some component. A consumer that doesn't implement a rule skips the check; the rest of the `fk` still says what kind of thing the value names.

| rule | meaning | MODFLOW 6 |
|---|---|---|
| `flow_model` | in the flow model that a GWF-GWT or GWF-GWE exchange pairs with this transport model (its `exgmnamea`, where the transport model is `exgmnameb`). With flows read from a budget file there is no such exchange, and the reference isn't checked. | `exg-gwfgwt.f90:124-129`, `exg-gwfgwe.f90:121-126`, `tsp-ssm.f90:800-811` |
| `no_advanced_transport` | a flow package with no advanced transport package paired with it. SSM doesn't apply an SPC file bound to one that has, so the file isn't checked. On `utl-spc`'s and `utl-spca`'s `target` | `tsp-ssm.f90:195` |
| `mover_enabled` | a package that plays `mover_provider` or `mover_receiver`: one whose mover key sets are switched on by `MOVER` (see [Key sets](#key-sets)) | `gwf-mvr.f90:942-971` |

The names are fixed by the schema, so a misspelled rule is an error. A new rule is added to the schema and this table together.

### Parameters

A component's **parameters** declare what its references need from the component that binds it: cases 4 to 7 under [What a binding carries](#what-a-binding-carries). Binding works like a function call:

| Binding | Function call |
|---|---|
| the component | the function |
| `params` | its signature |
| the binding field | a call site |
| `args` | the arguments |
| the parent | `self` |
| an unset parameter | an argument left at its default, `None` |

In Python terms, for GNC:

```python
class Gnc:
    def __init__(self, model1=None, model2=None): ...

Gnc(model1=self.model1, model2=self.model2)  # in an exchange: passes on its own
Gnc()                                        # in a model name file
```

A component declares its parameters in [`params`](#params):

- `type` is what the parameter names, a selector as in [`parent`](#parent).
- `rule` is optional, and means what it means on an `fk`: a named subset of the target (see [Rules](#rules)).

A binding passes them in its `file` field's [`args`](#args). An argument names one of two things, in the parent's scope:

- a sibling of the binding with an `fk`, and the argument is what the `fk` references (cases 4 and 7);
- one of the parent's own parameters (case 5).

It must name exactly one, so nothing is searched. Scope is lexical, as in most programming languages: a parent can pass only what's in its own scope, so an exchange's models reach its mover by being passed twice, from `sim-nam` to the exchange and from the exchange to the mover, and no component looks up the tree for a name.

Following an argument's `fk` applies all of it, [rule](#rules) included, and the parameter's own `rule` applies after that. SSM's `pname` has `rule = "flow_model"`, so the `target` it passes is a package of the paired flow model, and `utl-spc`'s `rule = "no_advanced_transport"` then narrows it to one with no advanced transport package.

A binding that passes no argument leaves the parameter unset, which is null, as for a field. Nothing fills it in from elsewhere. What null means is said by whatever names the parameter, which is one of:

- an `fk`'s `param`. Alone, the value names the instance a parameter is set to, one of several if it's a list: `gwf-mvr`'s `mname1` is `fk = { param = ["model1", "model2"] }`, one of the exchange's two models. With a `key`, the parameter picks the instance whose key set is meant: `utl-spc`'s `bndno` is `fk = { key = "bound", param = "target" }`.
- a cellid's [`model`](#model): `"model1"` or `"model2"`. Null means the component's own model.
- a field's [`when`](#when): `gwf-mvr`'s `MODELNAMES` has `when = "model2"`. Null means off.

A parameter's `type` can say what a key can't. MODFLOW 6 applies list-based SPC only to a list-based package, and array-based SPC (`utl-spca`) only to `gwf-rcha` and `gwf-evta` (`TspSpc.f90:353-375`). `utl-spca` says so with `type = ["gwf-rcha", "gwf-evta"]`, and `utl-spc` says so through `key = "bound"`, which RCHA and EVTA don't declare.

Two things aren't parameters. The parent is already in scope, as `self` is, so `utl-obs` declares none. And what's in another row of the parent, not a sibling of the binding (case 8), can't be passed, so it's a rule.

In relational terms, an argument is a foreign key in the binding's record, and the parameter is that column carried onto the child's row:

| DFN | SQL |
|---|---|
| `args = { target = "pname" }` on SSM's `fileinput`, `[params.target]` on `utl-spc` | columns `flow_mname`, `flow_pname` on `spc`, from the `fileinput` row |
| `fk = { param = ["model1", "model2"] }` | a composite key to `exchange_models (exchange, mname)` |
| `fk = { param = "target", key = "bound" }` | a foreign key to the `bound` supertype table |
| `when = "model2"`, `optional = false` | `CHECK (modelnames = (model2 IS NOT NULL))` |

A validator checks that:

- each parameter's `type` admits some component;
- each argument is a parameter of every component its `file` can bind;
- each argument names exactly one of a sibling, with an `fk`, and a parent's parameter, and can name something of the parameter's type;
- each `fk`, cellid `model` and `when` naming a parameter names one the component declares, and a cellid's is of a model.

So an exchange's cellid always resolves, and so does a mover's model name.

## Memory catalog

Each component may declare a `memory` catalog describing runtime variables accessible via the MODFLOW API. Memory variables correspond to values in the MODFLOW 6 memory manager that can be read or written at runtime using hierarchical `/`-delimited memory addresses.

The `memory` section complements the `blocks` section: `blocks` specifies user-facing input, while `memory` specifies the runtime representation. The two sections may overlap when a memory variable is loaded directly from an input field, and may diverge when a variable is derived or computed internally.

The `memory` section documents:

- What API-accessible variables exists for each component
- If a variable may be written with the API, or only read
- When each variable is (re)computed or overwritten by MF6
- How a derived variable relates to contributing variables
- If a variable is an output, budget term, or observation

The `memory` section is optional, but highly recommended. If a component definition lacks a `memory` section, all memory-managed variables are readonly by default.

### Attributes

#### `type`

`"integer" | "double" | "string" | "logical" | "array"`. Required. The memory variable's data type.

#### `dtype`

`string`. An array's data type. Must be one of the scalar types: `"integer" | "double" | "string" | "logical"`. Only meaningful/required for array variables.

#### `shape`

`[string] (default: [])`. The variable's shape, as a list of dimension names. An empty list means the shape is determined at runtime and is not specified in the DFN. Shape expressions follow the same syntax as array and list `shape` attributes in `blocks`, but may only reference named dimensions; expressions are not permitted.

#### `readonly`

`boolean (default: false)`. Indicates that this variable may only be read by API consumers, not written. When `false`, the variable may be both read and written. Structural variables, such as grid geometry, are typically `readonly = true`. Variables that influence the solution, e.g. initial or boundary conditions, are typically writable.

#### `set_in`

`string | [string] | null (default: null)`. Identifies the simulation framework hook(s) in which MODFLOW overwrites the variable. Answers the questions: *When I set a value with the API, will it have an effect on the simulation? If so, for how long?* While this information is not programmatically verifiable/actionable, it is critical for the user to understand how to interact with the simulation.

A single string names the routine. A list indicates the variable may be written at more than one hook, as can occur if modification is conditional on input configuration (i.e., a variable is recomputed only when some input option is enabled).

Allowed values:

- `"ar"`: Allocate and Read. The variable is set once during initialisation. A value written via the API persists for the remainder of the simulation.
- `"mc"`: Map Connections. Called once during solution initialisation to map local matrix positions to the global sparse system matrix. Variables set here are structural integer arrays (e.g. `idxglo`) that are constant for the lifetime of the simulation.
- `"rp"`: Read and Prepare. The variable is overwritten at the start of each stress period. A value written via the API persists for one stress period.
- `"ad"`: Advance. The variable is overwritten at the start of each time step. A value written via the API persists for one time step.
- `"fc"`: Formulate. The variable is assembled from scratch each solver iteration (e.g. `hcof`, `rhs`). Any API write is overwritten before it can affect the solution. **Note:** a variable with `set_in = "fc"` must have `readonly = true`.
- `"ca"`: Calculate. The variable (e.g. head, `x`) is updated by the solver in each solver iteration. Writing a value between time steps provides an initial guess for the next solve; any write within the solve loop is overwritten by the next linear solve and has no effect.
- `"cq"`: Calculate Flows. The variable is computed after solution convergence. Writing to it has no effect on the solution. **Note:** a variable with `set_in = "cq"` must have `readonly = true`.

The order of presentation above is the same as that in which the framework hooks are invoked at runtime: `"ar"` → `"mc"` → `"rp"` → `"ad"` → `"fc"` → `"ca"` → `"cq"`.

#### `source`

`string | [string] | null (default: null)`. Identifies the source(s) of a derived variable's.

Allowed values:

- A single string names an input field from which the variable is loaded directly.
- A list of strings names multiple contributing memory variables from which this variable is derived.
- Absent means the variable has no direct input or memory-variable counterpart; it is computed internally.

#### `description`

`string | null (default: null)`. A detailed description of the variable, including relevant usage notes for API consumers.

#### `output`

`boolean | null (default: null)`. Indicates that this is a model output variable. Registers the variable as an output to be returned by [BMI's `get_output_var_names()`](https://bmi.csdms.io/en/stable/bmi.info_funcs.html#get-output-var-names).

#### `budget`

`string | null (default: null)`. The budget file term name for variables that contribute to budget (e.g., `"WEL"` for `simvals` in a WEL package, `"FLOW-JA-FACE"` for `flowja`). Absent means the variable is not a budget term. Registers the variable as an output to be returned by [BMI's `get_output_var_names()`](https://bmi.csdms.io/en/stable/bmi.info_funcs.html#get-output-var-names).

#### `obs_type`

`string | null (default: null)`. The OBS package observation type name for variables observable through the `utl-obs` utility package (e.g., `"HEAD"` on `x`, `"WEL"` on `simvals` in the WEL package). Absent means the variable is not directly observable via OBS. Registers the variable as an output to be returned by [BMI's `get_output_var_names()`](https://bmi.csdms.io/en/stable/bmi.info_funcs.html#get-output-var-names).
