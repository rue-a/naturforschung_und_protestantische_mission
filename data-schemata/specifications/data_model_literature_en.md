> [!NOTE]
> **Translation note** — English translation of `datenmodell_literatur.md`, produced with the AI model DeepSeek-V4.1-Flash The German original remains the authoritative version. Identifiers, codes and literal values from the data (e.g. `ja`/`nein`, codelist codes, example strings) are left in German; internal links point to the translated `*_en.md` files.

# Data model – Literature

## Preamble

> Text parts highlighted in this way are comments.

This table describes the columns of the *Literatur* spreadsheet, which serves to record printed works that are connected with the persons recorded in the persons table.

**In this schema only the fields *ID* and *Titel* are required, all others are optional. However, the following always applies: the more fields are filled in, the better.**

## Data types

[The data types are defined here](./data_types_en.md)

## Fields (columns)

### ID

*ID*, **required**

Unique identifier of the work. Starts with the letter `R` (Literature Reference) and is followed by seven digits.

* `R0010000`
* `R0020000`
* `R0030000`

### Title

*String*, **required**

Title of the work in a form suitable for citation. A citation style common in the historical disciplines should be used here (e.g. Chicago Manual of Style), which enables unambiguous identification.

* `Carl von Linné: Species Plantarum. Stockholm: Laurentius Salvius, 1753.`
* `John Smith: A History of Botany. London: Academic Press, 1890.`

### Permalink

*URL*

Stable URL to a digitised copy or bibliographic record of the work.

### Description

*String*

Free text field for additional notes or contextual information.
