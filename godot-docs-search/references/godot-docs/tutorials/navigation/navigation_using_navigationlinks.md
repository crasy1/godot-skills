---
source: tutorials/navigation/navigation_using_navigationlinks.rst
title: Using NavigationLinks
---

# Using NavigationLinks

![](img/nav_navmesh_links.png)

NavigationLinks are used to connect navigation mesh polygons from NavigationRegion2D
and NavigationRegion3D over arbitrary distances for pathfinding.

NavigationLinks are also used to consider movement shortcuts in pathfinding available through
interacting with gameplay objects e.g. ladders, jump pads or teleports.

2D and 3D versions of NavigationJumplinks nodes are available as
NavigationLink2D and
NavigationLink3D respectively.

Different NavigationRegions can connect their navigation meshes without the need for a NavigationLink
as long as they have overlapping edges or edges that are within navigation map `edge_connection_margin`.
As soon as the distance becomes too large, building valid connections becomes a problem - a problem that NavigationLinks can solve.

See doc_navigation_using_navigationregions to learn more about the use of navigation regions.
See doc_navigation_connecting_navmesh to learn more about how to connect navigation meshes.

![](img/nav_link_properties.png)

NavigationLinks share many properties with NavigationRegions like `navigation_layers`.
NavigationLinks add a single connection between two positions over an arbitrary distance
compared to NavigationRegions that add a more local traversable area with a navigation mesh resource.

NavigationLinks have a `start_position` and `end_position` and can go in both directions when `bidirectional` is enabled.
When placed a navigationlink connects the navigation mesh polygons closest to its `start_position` and `end_position` within search radius for pathfinding.

The polygon search radius can be configured globally in the ProjectSettings under `navigation/2d_or_3d/default_link_connection_radius`
or set for each navigation **map** individually using the `NavigationServer.map_set_link_connection_radius()` function.

Both `start_position` and `end_position` have debug markers in the Editor.
The arrows indicate which direction the link can be travelled across, and the visible radius of
a position shows the polygon search radius. All navigation mesh polygons inside are compared and
the closest is picked for the edge connection. If no valid polygon is found within the search
radius the navigation link gets disabled.

![](img/nav_link_debug_visuals.webp)

The link debug visuals can be changed in the Editor ProjectSettings under `debug/shapes/navigation`.
The visibility of the debug can also be controlled in the Editor 3D Viewport gizmo menu.

A navigation link does not provide any specialized movement through the link. Instead, when
an agent reaches the position of a link, game code needs to react (e.g. through area triggers)
and provide means for the agent to move through the link to end up at the links other position
(e.g. through teleport or animation). Without that an agent will attempt to move itself along
the path of the link. You could end up with an agent walking over a bottomless pit instead of
waiting for a moving platform, or walking through a teleporter and proceeding through a wall.

## Navigation link script templates

The following script uses the NavigationServer to create a new navigation link.
