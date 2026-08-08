---
source: engine_details/engine_api/binding_to_external_libraries.rst
title: Binding to external libraries
---

# Binding to external libraries

## Modules

The Summator example in doc_custom_modules_in_cpp is great for small,
custom modules, but what if you want to use a larger, external library?
Let's look at an example using [Festival](https://www.cstr.ed.ac.uk/projects/festival/),
a speech synthesis (text-to-speech) library written in C++.

To bind to an external library, set up a module directory similar to the Summator example:

```none
godot/modules/tts/
```

Next, you will create a header file with a TTS class:

And then you'll add the cpp file.

Just as before, the new class needs to be registered somehow, so two more files
need to be created:

```none
register_types.h
register_types.cpp
```

> **Important**
>
> These files must be in the top-level folder of your module (next to your
> `SCsub` and `config.py` files) for the module to be registered properly.

These files should contain the following:

Next, you need to create an `SCsub` file so the build system compiles
this module:

You'll need to install the external library on your machine to get the .a library files. See the library's official
documentation for specific instructions on how to do this for your operating system. We've included the
installation commands for Linux below, for reference.

```shell
sudo apt-get install festival festival-dev  # Installs festival and speech_tools libraries
apt-cache search festvox-*  # Displays list of voice packages
sudo apt-get install festvox-don festvox-rablpc16k festvox-kallpc16k festvox-kdlpc16k  # Installs voices
```

> **Important**
>
> The voices that Festival uses (and any other potential external/3rd-party
> resource) all have varying licenses and terms of use; some (if not most) of them may be
> be problematic with Godot, even if the Festival Library itself is MIT License compatible.
> Please be sure to check the licenses and terms of use.

The external library will also need to be installed inside your module to make the source
files accessible to the compiler, while also keeping the module code self-contained. The
festival and speech_tools libraries can be installed from the modules/tts/ directory via
git using the following commands:

```shell
git clone https://github.com/festvox/festival
git clone https://github.com/festvox/speech_tools
```

If you don't want the external repository source files committed to your repository, you
can link to them instead by adding them as submodules (from within the modules/tts/ directory), as seen below:

```shell
git submodule add https://github.com/festvox/festival
git submodule add https://github.com/festvox/speech_tools
```

> **Important**
>
> Please note that Git submodules are not used in the Godot repository. If
> you are developing a module to be merged into the main Godot repository, you should not
> use submodules. If your module doesn't get merged in, you can always try to implement
> the external library as a GDExtension.

To add include directories for the compiler to look at you can append it to the
environment's paths:

If you want to add custom compiler flags when building your module, you need to clone
*env* first, so it won't add those flags to whole Godot build (which can cause errors).
Example *SCsub* with custom flags:

The final module should look like this:

```none
godot/modules/tts/festival/
godot/modules/tts/libpath/libestbase.a
godot/modules/tts/libpath/libestools.a
godot/modules/tts/libpath/libeststring.a
godot/modules/tts/libpath/libFestival.a
godot/modules/tts/speech_tools/
godot/modules/tts/config.py
godot/modules/tts/tts.h
godot/modules/tts/tts.cpp
godot/modules/tts/register_types.h
godot/modules/tts/register_types.cpp
godot/modules/tts/SCsub
```

## Using the module

You can now use your newly created module from any script:

```gdscript
var t = TTS.new()
var script = "Hello world. This is a test!"
var is_spoken = t.say_text(script)
print('is_spoken: ', is_spoken)
```

And the output will be `is_spoken: True` if the text is spoken.
