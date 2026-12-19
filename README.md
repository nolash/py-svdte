# SVDTE python module

This project is an attempt at making an abstracted but accessible library for producing JSON DTE (Documentos Tributarios Electrónicos) assets used for tax submissions in El Salvador.

It does not include a signer, nor is it opinionated on what kind of signer to use.

It is `DTE 2.0` compliant.


## Goals of the project

It is not intended to provide exhaustive access to all possible facets of invoice production. Instead it will focus on maximal usefulness for DTE emitters with simple requirements, like small businesses, street vendors, B&Bs and the like.

It should also serve as a foundation for producing digital solutions for integrating informal economy in a open, sustainable and non-extractive manner.

The module is written for english-speakers as primary audience. Class names, functions and inline documentation strings are all in english. All enumerations and dictionary strings should be available for use in english and spanish.

The aim is to integrate svdte with the immutable accounting project [usawa](https://holbrook.no/src/usawa/log.html), which would enable adding the invoice matter as signed entries in the usawa ledger chain. Refer to the project itself for more information.


### Current state of things

This project is in alpha state.

That being said, the author is dog-fooding the tool to create, parse, validate and import DTE assets currently.

This means that while it's volatile and buggy, it's far from useless.


#### A note on validation

The primary target of `svdte` has been `DTE 2.0`. Currently, older document versions may still be parsed. However, because some necessary data vocabulary is still missing, validation has been relaxed for JSON imports through the `maildir.py` tool. The goal is to be able to validate also legacy documents once the necessasry historical data for schemas is available.


## Content overview

The module packages the official data vocabulary (Catálogo Facturación Electrónica v1.1) from the el salvadorean authorities, and assigns them constant identifiers for use with python enums. Where applicable (for example country codes) it uses external authoritative data sources.

Information about emitters and recipients can be defined in and read from INI configuration files.

It provides a number of library classes intended for end-user consumption, described in the "Concepts" section below.


## Concepts

Two roles are defined, *emitter* and *recipient*. The former is the one sending the document, the latter is the one receiving the DTE. Note that there are DTE asset types that *reverse* the flow of value, such as *FSEE* (Factura Sujeto Excluido Electronico).


### Classes

* `svdte.dte.DTE`: The highest-level construct. Takes a DTE asset type, an *emitter* and, if required, a *recipient*. Automatically generates a UUID (Código Electrónico) for the DTE. Also keeps running totals of all lines, and calculates tax splits.
* `svdte.dte.DTELine`: A single line item for DTE invoices.
* `svdte.ident.Ident`: Represents a verified identity (e.g. with a passport, identity card), associated with an entity.
* `svdte.loc.Location`: Classes to represent foreign and domestic locations.
* `svdte.act.Activity`: Defines an economic activity, according to the vocuablary of the tax authority. Each entity may have up to 3 economic activities registered at any time.
* `svdte.ctrl.Ctrl`: Handles generation of the `Número de Contról`, based on the `DTE`, the issuing entity and a serial number. The last part of this number is the serial part, and apparently resets every year.
* `svdte.registry.DTEValue`: Enumeration of the official data vocabulary (Catálogo Facturación Electrónica v1.1).
* `svdte.registry.DTEValueReverse`: Reverse index for `DTEValue`, used to parse back to enumeration values from codes used in DTE JSON files.
* `svdte.registry.DTECat`: Enumeration of each category of `DTEValue`, meaning the string constant before the first `_` in the DTEValue. The associated value corresponds to the value in the *Catálogo Facturación Electrónica*.
* `svdte.entity.InformalEntity`: A *recipient* not domiciled in El Salvador and/or not registered with the fiscal authority. Can be generated from INI configuration.
* `svdte.entity.TaxEntity`: A *recipient* registered with the fiscal authority. Inherits `Entity`. Can be generated from INI configuration.
* `svdte.entity.SelfEntity`: A special `TaxEntity` for the user when emitting DTEs.
* `svdte.context.Context`: Object containing details about the *emitter*. Can be generated from INI configuration.
* `svdte.tax.Tax`: Used to calculate and accumulate tax splits for a single tax type when adding lines to an invoice.
* `svdte.tax.TaxHeap`: Used to calculate and accumulate tax splits across all tax types when adding lines to an invoice.
* `svdte.sign.SVFEApiSigner`: Provides signatures on DTE using the `svfe-api-signer`.
* `svdte.submit.Submitter`: Provides submission of DTE to the Tax authority API. Also handles emailing of receipts.
* `svdte.queue.ProcessingQueue`: Tracks the lifecycle of a DTE asset, through creation, signing submission and receipt sending. No tool implements the whole lifecycle yet.
* `svdte.receipt.ReceiptBase`: Interface providing abstraction of communications services that can send notifications and messages about "completed" DTEs to interested parties.
* `svdte.receipt.ReceiptRender`: A content renderer to pair with a `ReceiptBase` to generate suitable content for notification.
* `svdte.store.Store`: Multi-backend store for application states (e.g. Número de Contról serial), created DTEs and imported content, indices, and anything else worth keeping track of.
 

Refer to inline documentation for further details.


### Configuration

The configuration schema can be found in `svdte/data/config/config.ini`, which can also be used as a template. See `README.config` for explanation of the sections and fields, and which values are expected.


### Working without configuration

Configuration files are not mandatory, in which case manual handling of some additional classes is needed to define an entity:

* `svdte.loc.Location`: A geographic location anywhere.
* `svdte.loc.DomesticLocation`: An administrative location in El Salvador.
* `svdte.act.Activity`: Economic activity of the *emitter* and *recipient* (if applicable) withe regards to the DTE asset at hand.
* `svdte.ident.Ident`: Information about the identity of the entity or its represenative.

All of the above expect values from the `DTEValue` enumeration. For further details, see the inline documentation.


## Workflow

Create a `Context` with an `SelfEntity` representing the *emitter*, along with `Location`, `Activity` and `Ident` as needed.

Similarly, create a `TaxEntity` or `InformalEntity`representing the *receipient*.

Create a `DTE` using the *emitter* and *recipient* with the applicable `DTEType`.

Create and invoice lines of type `svdte.dte.DTELine` using `svdte.dte.DTE.add_line()`. Apply relevant tax objects to each line using `svdte.dte.DTELine.add_tax()`.  

Add payment using `svdte.dte.DTE.add_payment()`.

Export to JSON using `svdte.dte.export()`.

This produces a JSON that is:

* *validated* by the official json schema for the DTE type.
* *ready to be signed*.


### Tools

There are a number of rudimentary scripts already that get bundled as "executables" with the package. All of them can be found under `svdte/runnable`, and they are:

* `create.py` - Create a new DTE asset. So far can successfully create `CCFE` and `FE` types.
* `recipient.py` - Create a recipient record in a configuration folder, that can in turn be used for DTE asset creation.
* `import.py` - Parse and validate json. For POC only.
* `submit.py` - Sign and submit a valid DTE. Signing implemented for the `svfe-api-signer`. Submission to the Ministerio de Hacienda, API Facturación Electronica. 
* `maildir.py` - Extract valid DTE assets from a (UNIX) Maildir to a folder. Currently it forces relaxed validation, as validation of files pre-DTE-2.0 still requires some additional information to implement.
* `iva.py` - Create `.csv` files for upload for the `F07` reporting form. Currently only makes the files needed to report "compras."

Additionally, the script in `tools/template.py` allows creating JSON templates from the respective schemas, using the `DTECat.DOC` identifiers.


#### Code examples

See the `tests/` folder.


## Issues

It's early days, so there are many. An issue board will be announced when it is ready. Until then, contact the author directly with quetsions.


## Privacy

The module will aim at identifying the baseline of minimal disclosure.

In other words; if the emitter wants to share as little information as possible, this module should respect its wishes.


## Authors

Louis Holbrook.

* www: https://holbrook.no
* XMPP: lash@playalastunas.org 
* PGP: 162EE97A9C6008DF10694667BF76834CAFFE47E6


## Legal

The code of this project is licensed under GNU Lesser General Public License 3.0 or later (`LGPL-3.0-or-later`). Its documentation and all other written assets under Creative Commons Attribution-Sharealike 4.0 (`CC-BY-SA-4.0`). Any exceptions will be explicitly noted. Licence texts are packaged with this project.

The licenses of the project dependencies are:

* `python`: Python Software Foundation License Version 2 (`PSF-2.0`)
* `confini`, `whee` and `shep`: Do What the F\*\*k You Want To Public License (`WTFPL`)
* `pycountry`: GNU Lesser General Public License 2.0+ `LGPL-2.0-or-later`
* `num2words`: GNU Lesser General Public License 2.1 `LGPL-2.1`
* `fastjsonschema`: Modified BSD `BSD-3-Clause`
* `whoosh`: FreeBSD License `BSD-2-Clause`
* `fm-index`: MIT License `MIT`
* `faker` (and community providers): MIT License `MIT`
* `usawa`: GNU General Public License 3.0+ (GPL-3.0-or-later) (see below)

Any parts using code from the `usawa` dependency are related to code specific to integration with that environment, and its licensing terms does not affect the remainder of the artifacts produced. However, please take care that if you use any code from this repository that brings in `usawa` dependencies, then that derived work will have to be `GPL-3.0-or-later`.

The official vocabulary lists and schemas bundled with this project are assumed to be in **Public Domain**. Historical json schemas no longer listed on the official websites were obtained from the [Herson Cruz Github repository](https://github.com/herson/dte-json-schemas).

The json data file (`svdte/data/catalogo_geo_dte_v2.json`) disambiguating administrative districts in El Salvador, written by Kevin Garcia (chivichi3143@github), is released under Public Domain Dedication and License (PDDL).

Copyright of all original material in this project is held by Nodominium S.A.S. de C.V. (NRC 359042-9) in El Salvador, all rights reserved.

