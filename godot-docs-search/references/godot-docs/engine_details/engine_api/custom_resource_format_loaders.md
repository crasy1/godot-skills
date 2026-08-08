---
source: engine_details/engine_api/custom_resource_format_loaders.rst
title: Custom resource format loaders
---

# Custom resource format loaders

## Introduction

ResourceFormatLoader is a factory interface for loading file assets.
Resources are primary containers. When load is called on the same file
path again, the previous loaded Resource will be referenced. Naturally,
loaded resources must be stateless.

This guide assumes the reader knows how to create C++ modules and Godot
data types. If not, refer to this guide: doc_custom_modules_in_cpp

### References

- ResourceLoader
- [core/io/resource_loader.cpp](https://github.com/godotengine/godot/blob/master/core/io/resource_loader.cpp)

## What for?

- Adding new support for many file formats
- Audio formats
- Video formats
- Machine learning models

## What not?

- Raster images

ImageFormatLoader should be used to load images.

### References

- [core/io/image_loader.h](https://github.com/godotengine/godot/blob/master/core/io/image_loader.h)

## Creating a ResourceFormatLoader

Each file format consist of a data container and a `ResourceFormatLoader`.

ResourceFormatLoaders are classes which return all the
necessary metadata for supporting new extensions in Godot. The
class must return the format name and the extension string.

In addition, ResourceFormatLoaders must convert file paths into
resources with the `load` function. To load a resource, `load` must
read and handle data serialization.

## Creating a ResourceFormatSaver

If you'd like to be able to edit and save a resource, you can implement a
`ResourceFormatSaver`:

## Creating custom data types

Godot may not have a proper substitute within its doc_core_types
or managed resources. Godot needs a new registered data type to
understand additional binary formats such as machine learning models.

Here is an example of creating a custom datatype:

### Considerations

Some libraries may not define certain common routines such as IO handling.
Therefore, Godot call translations are required.

For example, here is the code for translating `FileAccess`
calls into `std::istream`.

```cpp
#include "core/io/file_access.h"

#include <istream>
#include <streambuf>

class GodotFileInStreamBuf : public std::streambuf {

public:
    GodotFileInStreamBuf(FileAccess *fa) {
        _file = fa;
    }
    int underflow() {
        if (_file->eof_reached()) {
            return EOF;
        } else {
            size_t pos = _file->get_position();
            uint8_t ret = _file->get_8();
            _file->seek(pos); // Required since get_8() advances the read head.
            return ret;
        }
    }
    int uflow() {
        return _file->eof_reached() ? EOF : _file->get_8();
    }

private:
    FileAccess *_file;
};
```

### References

- [istream](https://cplusplus.com/reference/istream/istream/)
- [streambuf](https://cplusplus.com/reference/streambuf/streambuf/?kw=streambuf)
- [core/io/file_access.h](https://github.com/godotengine/godot/blob/master/core/io/file_access.h)

## Registering the new file format

Godot registers `ResourcesFormatLoader` with a `ResourceLoader`
handler. The handler selects the proper loader automatically
when `load` is called.

### References

- [core/io/resource_loader.cpp](https://github.com/godotengine/godot/blob/master/core/io/resource_loader.cpp)

## Loading it on GDScript

Save a file called `demo.json` with the following contents and place it in the
project's root folder:

```json
{
  "savefilename": "demo.json",
  "demo": [
    "welcome",
    "to",
    "godot",
    "resource",
    "loaders"
  ]
}
```

Then attach the following script to any node:

```gdscript
extends Node

@onready var json_resource = load("res://demo.json")

func _ready():
    print(json_resource.get_dict())
```
