---
source: classes/class_canvasmodulate.rst
title: CanvasModulate
---

# CanvasModulate

**Inherits:** Node2D **<** CanvasItem **<** Node **<** Object

A node that applies a color tint to a canvas.

## Description

**CanvasModulate** applies a color tint to all nodes on a canvas. Only one can be used to tint a canvas, but CanvasLayers can be used to render things independently.

## Tutorials

- [2D lights and shadows](tutorials/2d/2d_lights_and_shadows.md)

## Properties

| Color | color | `Color(1, 1, 1, 1)` |
| --- | --- | --- |

## Property Descriptions

Color **color** = `Color(1, 1, 1, 1)` 🔗

- void **set_color**(value: Color)
- Color **get_color**()

The tint color to apply.
