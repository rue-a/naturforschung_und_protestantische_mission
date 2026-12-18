> [!NOTE]
> **Translation note** — English translation of `datenmodell_archive.md`, produced with the AI model DeepSeek-V4.1-Flash The German original remains the authoritative version. Identifiers, codes and literal values from the data (e.g. `ja`/`nein`, codelist codes, example strings) are left in German; internal links point to the translated `*_en.md` files.

# Data model – Archives

## Preamble


This table describes the columns of the Archives table.

__In this schema the fields *ID* and *Name* are required, all others are optional. However, the following always applies: the more fields are filled in, the better.__

## Data types

[The data types are defined here](./data_types_en.md)



## Fields (columns)

### ID
*ID*, **required**

Unique identifier. Starts with the letter `A` (Archive) and is followed by seven digits.  
- `A0000100`  
- `A0000300`

### Name
*String*, **required**

Name of the archive. 
- `Unitätsarchiv Herrnhut`
- `Moravian Archives`

### Place
*String*

Rough indication of the place where the archive is located (place, (state)/country). 
- `Bethlehem, PA/USA`
- `Herrnhut, BRD`

### Abbreviations
*List of Strings*

One or more abbreviations of the archive.
- `UA`

### Link
*String*

Link to the archive's website.
- `https://www.unitaetsarchiv.de/`
- `https://moravianarchives.org/`
